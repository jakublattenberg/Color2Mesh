"""Constrained automatic palettes: slots, anchors, masking and API validation."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import palette as p
from footprint import footprint
from conversion import ConversionSession
from messages import UserError

def row(source,target=None):
    return {'source':source,'target':target or source}

def subject():
    im=Image.new('RGB',(90,70),'#143DCC')
    draw=ImageDraw.Draw(im)
    for i in range(10):
        draw.rectangle((0,i*7,44,i*7+6),fill=(30+i,50+i*3,170+i*5))
        draw.rectangle((45,i*7,89,i*7+6),fill=(25+i,165+i*4,55+i))
    draw.rectangle((40,31,43,35),fill='#E02538')
    return im

class PriorityTests(unittest.TestCase):
    def test_without_priority_preserves_original_path(self):
        im=subject()
        for mode in p.DETECTION_MODES:
            for n in (None,2,5,9):
                with patch.object(p,'_constrained_palette',side_effect=AssertionError('unexpected constraint')):
                    self.assertEqual(p.detect(im,n,mode),p.detect(im,n,mode,fixed_rows=[]))

    def test_anchors_and_remaining_shades_are_optimized_and_deterministic(self):
        im=subject();fixed=[row('#e02538','#DB0020')]
        actual_source={p.hex_color(c) for _,c in im.getcolors(1000)}
        for mode in p.DETECTION_MODES:
            got=p.detect(im,3,mode,fixed_rows=fixed)
            self.assertEqual(got,p.detect(im,3,mode,fixed_rows=fixed))
            self.assertEqual(got[0],'#E02538')
            self.assertEqual(len(got),3);self.assertEqual(len(set(got)),3)
            self.assertTrue(set(got[1:])<=actual_source);self.assertNotIn('#DB0020',got[1:])
            rgb=[p.rgb_tuple(c) for c in got[1:]]
            self.assertTrue(any(g>b for _,g,b in rgb));self.assertTrue(any(b>g for _,g,b in rgb))

    def test_exact_shortcut_fixed_slots_and_reserved_targets(self):
        im=Image.new('RGB',(20,20),'white')
        ImageDraw.Draw(im).rectangle((4,4,8,8),fill='red')
        for mode in p.DETECTION_MODES:
            got=p.detect(im,5,mode,fixed_rows=[row('#FF0000','#112233')])
            self.assertEqual(got,['#FF0000','#FFFFFF'])
            self.assertEqual(p.detect(im,3,mode,fixed_rows=[row('#0000FF')]),['#0000FF','#FFFFFF','#FF0000'])
            self.assertEqual(p.detect(im,3,mode,fixed_rows=[row('#0000FF','#FFFFFF')]),['#0000FF','#FF0000'])
            self.assertEqual(p.detect(im,2,mode,fixed_rows=[row('#0000FF')]),['#0000FF','#FFFFFF'])
            self.assertEqual(p.detect(im,2,mode,fixed_rows=[row('#010203'),row('#040506')]),['#010203','#040506'])

    def test_duplicate_locks_count_rows_and_manual_reservations_not_anchors(self):
        im=subject()
        fixed=[row('#E02538','#AA0011'),row('#E02538','#BB0011'),row(None,'#000000')]
        got=p.detect(im,5,'photo',fixed_rows=fixed)
        self.assertEqual(got[:3],['#E02538','#E02538','#000000'])
        self.assertEqual(len(got),5)
        self.assertTrue(set(got[3:]).isdisjoint({'#E02538','#AA0011','#BB0011','#000000'}))
        with patch.object(p,'_constrained_palette',wraps=p._constrained_palette) as solver:
            p.detect(im,5,'photo',fixed_rows=fixed)
        self.assertEqual(solver.call_args.args[4],['#E02538'])
        with self.assertRaises(UserError):p.detect(im,2,'photo',fixed_rows=fixed)
        with self.assertRaises(UserError):p.detect(im,2,'photo',fixed_rows=[row(None,'#010203'),row(None,'#040506')])

    def test_auto_count_preserves_original_decision_and_locked_rows(self):
        im=subject();fixed=[row('#E02538')]
        for mode in p.DETECTION_MODES:
            original=len(p._legacy_palette(p._Histogram(im,spatial=True),None,mode))
            got=p.detect(im,None,mode,fixed_rows=fixed)
            self.assertEqual(got,p.detect(im,max(original,2),mode,fixed_rows=fixed) if original>=2 else got)
        many=[row(c) for c in ['#000000','#111111','#222222','#333333','#444444','#555555','#666666','#777777','#888888']]
        self.assertEqual(p.detect(im,None,fixed_rows=many),[r['source'] for r in many])

    def test_hidden_rgb_never_enters_new_shades(self):
        im=subject().convert('RGBA')
        draw=ImageDraw.Draw(im);draw.rectangle((0,0,10,69),fill=(250,0,255,0))
        settings=p.settings_checked(dict(width=90,height=70,outlineType='alpha',outlineOffset=2,frameWidth=1))
        shape=footprint(settings,im)
        fixed=[row('#E02538')]
        allowed={p.hex_color(c) for c in np.unique(np.asarray(shape.artwork(im))[shape.coverage(im.size)>0],axis=0)}
        for mode in p.DETECTION_MODES:
            got=p.detect(im,5,mode,outline=shape,inset=1,fixed_rows=fixed)
            self.assertEqual(got[0],'#E02538');self.assertTrue(set(got[1:])<=allowed)
            self.assertNotIn('#FA00FF',got)

    def test_objective_guard_never_worse_than_prepend_truncate(self):
        im=subject();anchor='#E02538';fixed=[row(anchor)]
        h=p._Histogram(im,spatial=True)
        guard,rare=h.spatial_weights()
        for mode in ('balanced','photo','vivid'):
            weights=h.weights*guard
            if mode=='vivid':
                chroma=np.linalg.norm(h.centres[:,1:],axis=1)
                weights=weights*(1+np.minimum(chroma/40,2)**2)*(1+8*rare)
            def loss(colors):
                shades=p.lab([p.rgb_tuple(c) for c in colors])
                ds=p._distances(h.centres,shades)
                error=p.ciede2000(h.centres,shades[ds.argmin(axis=1)]) if mode=='photo' else ds.min(axis=1)
                return float(np.sum(weights*error))
            for n in (3,5,8):
                previous=[anchor]+[c for c in p.detect(im,n,mode) if c!=anchor][:n-1]
                actual=p.detect(im,n,mode,fixed_rows=fixed)
                if len(actual)==len(previous):
                    self.assertLessEqual(loss(actual),loss(previous)+1e-8)

    def test_api_crops_options_validation_and_count(self):
        im=subject();session=ConversionSession()
        source=session.upload(p.png_bytes(im),'priority.png')
        base=dict(sourceId=source['id'],count=4,mode='vivid',crop=dict(x=4,y=5,width=80,height=61),
                  detectionOptions=dict(rareStrength=12,noiseGuard=False))
        fixed=[row('#E02538','#CC2233')]
        self.assertEqual(session.request('palette',dict(base,fixedRows=fixed))['palette'],
                         p.detect(im.crop((4,5,84,66)),4,'vivid',detection_options=base['detectionOptions'],fixed_rows=fixed))
        for bad in (None,{},'red',[None],[{}],[row('bad')],[{'source':'#FFFFFF','target':'#EEEEEE','extra':1}],fixed*10):
            with self.subTest(bad=bad),self.assertRaises(UserError) as err:
                session.request('palette',dict(base,fixedRows=bad))
            self.assertEqual(err.exception.key,'invalidPriorityRows')
        with self.assertRaises(UserError) as err:
            session.request('palette',dict(base,count=2,fixedRows=fixed*3))
        self.assertEqual(err.exception.key,'filamentLocks')
