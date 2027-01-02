"""Automatic C3 detail protection: coherent accents, fidelity and compatibility."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import palette as p
from footprint import footprint
from conversion import ConversionSession

def calibration():
    size=192
    rng=np.random.default_rng(0)
    y,x=np.mgrid[:size,:size]
    a=np.zeros((size,size,3),np.uint8)
    colors=np.array([[45,95,160],[175,150,90],[20,25,30],[160,160,160]])
    for i in range(4):
        mask=((x>=size//2)==(i%2==1))&((y>=size//2)==(i//2==1))
        a[mask]=np.clip(colors[i]+(x[mask]/size+y[mask]/size-1)[:,None]*rng.integers(30,130),0,255)
    a[42:46,53:57]=[160,16,42]
    a[8,8]=[255,0,255] # isolated noise
    return Image.fromarray(a)

class DetailTests(unittest.TestCase):
    def test_missing_coherent_hue_recovered_without_lock(self):
        im=calibration();h=p._Histogram(im,spatial=True)
        options=p.checked_detection_options(dict(rareStrength=12))
        base=p._k10(h,5,'vivid',options)
        got=p.detect(im,5,'vivid',detection_options=options)
        self.assertNotIn('#A0102A',base)
        self.assertIn('#A0102A',got)
        self.assertNotIn('#FF00FF',got)
        self.assertEqual(len(got),5)
        self.assertEqual(got,p.detect(im,5,'vivid',detection_options=options))
        self.assertTrue(set(got)<={p.hex_color(a) for a in h.rgb})
        # Verify the actual C3 quality gates, not just the presence of red.
        def err(pal):
            shades=p.lab([p.rgb_tuple(c) for c in pal])
            return p.ciede2000(h.centres,shades[p._distances(h.centres,shades).argmin(axis=1)])
        old,new=err(base),err(got)
        detail,_,tiles,protection=p._detail_weights(h,'vivid',p.lab([p.rgb_tuple(c) for c in base]))
        self.assertLessEqual(np.average(new,weights=h.weights),np.average(old,weights=h.weights)+.7+1e-8)
        self.assertLessEqual((tiles@(new-old)).max(),4.+1e-8)
        self.assertLess(detail@new,detail@old)
        protected=protection&(old<=10)
        self.assertTrue((new[protected]<=old[protected]+8+1e-8).all())

    def test_unchanged_modes_and_low_counts(self):
        h=p._Histogram(calibration(),spatial=True);im=calibration()
        for mode,ns in [('balanced',(5,8)),('graphic',(5,8)),('photo',(2,4)),('vivid',(2,4))]:
            opts=p.checked_detection_options(dict(rareStrength=12))
            for n in ns:self.assertEqual(p.detect(im,n,mode,detection_options=opts),p._k10(h,n,mode,opts))
        for guard in (True,False):
            opts=dict(rareStrength=0,noiseGuard=guard)
            for n in (5,8):
                self.assertEqual(p.detect(im,n,'vivid',detection_options=opts),p._k10(h,n,'vivid',opts))

    def test_explicit_locks_and_exact_shortcut(self):
        im=calibration()
        with patch.object(p,'_detail_weights',side_effect=AssertionError('unexpected C3 scoring')):
            for mode in ('photo','vivid'):
                got=p.detect(im,5,mode,fixed_rows=[dict(source='#A0102A',target='#F10012')])
                self.assertEqual(got[0],'#A0102A')
                flat=Image.new('RGB',(32,32),'white')
                flat.putpixel((3,4),(255,0,255))
                self.assertEqual(p.detect(flat,5,mode),['#FFFFFF','#FF00FF'])

    def test_transparent_exterior_is_not_a_detail(self):
        a=np.array(calibration().convert('RGBA'));a[:12,:,3]=0;a[:12,:,:3]=[242,0,242]
        im=Image.fromarray(a)
        shape=footprint(p.settings_checked(dict(width=100,height=100,outlineType='alpha')),im)
        opts=dict(rareStrength=12)
        expected=p.detect(im,5,'vivid',outline=shape,detection_options=opts)
        a[:12,:,:3]=[0,255,255]
        other=Image.fromarray(a)
        shape2=footprint(p.settings_checked(dict(width=100,height=100,outlineType='alpha')),other)
        self.assertEqual(expected,p.detect(other,5,'vivid',outline=shape2,detection_options=opts))
        self.assertNotIn('#F200F2',expected);self.assertNotIn('#00FFFF',expected)

    def test_tonal_protection_does_not_remove_existing_saturated_accent(self):
        size=320
        y,x=np.mgrid[:size,:size]
        a=np.zeros((size,size,3),np.uint8)
        for k in range(3):
            a[:,:,k]=np.clip([55,94,160][k]+(x/(size-1))*110-(y/(size-1))*25,0,255)
        a[:,size//2:]=np.clip(np.array([185,155,96])+((x[:,size//2:]/size+y[:,size//2:]/size-1)*80)[...,None],0,255)
        a[size//3:size//3+6,size//3:size//3+10]=[181,20,45]
        a[3*size//4:3*size//4+8,size//3:size//3+11]=[238,225,209]
        a[8,8]=[255,0,255]
        im=Image.fromarray(a)
        h=p._Histogram(im,spatial=True)
        old=p._k10(h,9,'photo',p.checked_detection_options({}))
        self.assertIn('#B5142D',old)
        self.assertIn('#B5142D',p.detect(im,9,'photo'))

    def test_api_auto_count_and_deterministic_crop(self):
        im=calibration();session=ConversionSession()
        source=session.upload(p.png_bytes(im),'details.png')
        crop=dict(x=4,y=4,width=180,height=180)
        for mode in ('photo','vivid'):
            params=dict(sourceId=source['id'],mode=mode,crop=crop,detectionOptions=dict(rareStrength=12))
            result=session.request('palette',params)['palette']
            self.assertEqual(result,p.detect(im.crop((4,4,184,184)),mode=mode,detection_options=params['detectionOptions']))
            self.assertEqual(result,session.request('palette',dict(params,count=len(result)))['palette'])
