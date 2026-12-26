"""Mask integration from original RGBA pixels through the shared conversion session."""
import io
import math
import sys
import unittest
import zipfile
from pathlib import Path
from collections import Counter
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from conversion import ConversionSession
from footprint import footprint
from messages import UserError
from palette import png_bytes, settings_checked
from project import open_project

PALETTE = ["#FF0000", "#008000", "#0000FF", "#FFFF00"]
RED, GREEN, BLUE, YELLOW = PALETTE


def picture():
    # Physical pixel units are 1 mm in these fixtures. Transparent RGB is deliberately blue.
    image = Image.new("RGBA",(100,100),(0,0,255,0))
    draw = ImageDraw.Draw(image)
    draw.rectangle((10,10,89,89), fill="red")
    draw.rectangle((35,35,64,64), fill=(0,0,0,0))
    draw.rectangle((0,0,4,4), fill="green")
    return image


def settings(**overrides):
    options=dict(width=100,height=100,outlineType="alpha",thickness=1.5,depth=.9,
                 backColor=RED,offsetColor=BLUE,frameColor=YELLOW)
    options.update(overrides)
    return options


class MaskTests(unittest.TestCase):
    def setUp(self):
        self.session = ConversionSession()
        self.image = picture()
        self.source = self.session.upload(png_bytes(self.image),"alpha.png")

    def preview(self, crop=None, **options):
        return self.session.request("preview", {
            "sourceId":self.source["id"], "sourcePalette":PALETTE, "targetPalette":PALETTE,
            "settings":settings(**options), "crop":crop, "includeOriginal":bool(crop)
        })

    def detect(self, crop=None, **options):
        return self.session.request("palette", {
            "sourceId":self.source["id"], "shape":settings(**options), "crop":crop
        })["palette"]

    def export(self, view, **options):
        return self.session.request("export",dict(previewId=view["id"],format="3mf",**options)).data

    def test_backing_seams_with_smoothing_are_manifold(self):
        image=Image.new("RGBA",(260,260),(0,0,255,0))
        draw=ImageDraw.Draw(image)
        draw.ellipse((17,15,243,243),fill=RED)
        draw.ellipse((30,18,140,231),fill=GREEN)
        draw.rectangle((31,20,167,128),fill=BLUE)
        draw.ellipse((85,85,172,184),fill=(255,255,255,0))
        draw.rectangle((100,125,124,145),fill=RED)
        draw.rectangle((200,145,250,176),fill=GREEN)
        self.source=self.session.upload(png_bytes(image),"seams.png")
        for smooth in (False,True):
            for depth in (.7,1.5):
                p=self.preview(width=110.35,height=155.21,outlineOffset=2.1,outlineSmooth=0,
                               backColor=RED,offsetColor=BLUE,frameColor=GREEN,
                               smooth=smooth,preserveHoles=False,largestOnly=True,depth=depth)
                self.export(p)

    def test_mask_preserves_active_pixels_and_manual_assignments(self):
        image=self.image.copy()
        source=self.source["id"]
        colors=[RED,GREEN,BLUE,YELLOW]
        rows=[BLUE,RED,GREEN,YELLOW]
        view=self.session.request("preview",dict(sourceId=source,
            sourcePalette=colors,targetPalette=rows,settings=settings(offsetColor=GREEN,
            width=100,height=100,outlineOffset=2.5)))
        self.assertIn(BLUE,[m["color"] for m in view["stats"]["materials"]])
        self.assertIn(GREEN,[m["color"] for m in view["stats"]["materials"]])
        self.assertEqual(self.image.tobytes(),image.tobytes())
        self.export(view)
        original=self.detect()
        self.assertEqual(set(original),{RED,GREEN})
        unmasked=self.preview(outlineType="rectangle")
        self.assertEqual(unmasked["stats"]["totalVolume"],15000)
        self.assertEqual(self.preview()["stats"]["outline"]["objects"],2)
        self.export(unmasked)

    def test_irregular_silhouette_and_partial_alpha(self):
        image = Image.new("RGBA",(10,10),(0,0,255,0))
        draw = ImageDraw.Draw(image)
        draw.rectangle((1,1,2,8),fill=(255,0,0,255))
        draw.rectangle((3,7,8,8),fill=(0,128,0,127))
        self.source=self.session.upload(png_bytes(image),"semi.png")
        for threshold,area in [(0,28),(1,28),(127,28),(128,16),(255,16)]:
            p=self.preview(alphaThreshold=threshold)
            self.assertAlmostEqual(p["stats"]["totalVolume"],area*100*1.5)
            self.export(p)
        self.assertEqual(self.detect(alphaThreshold=0),[RED,GREEN])
        self.assertEqual(self.detect(alphaThreshold=128),[RED])
        self.assertNotIn(BLUE,self.detect(alphaThreshold=0))

    def test_internal_holes_and_full_depth(self):
        for keep in [False, True]:
            for depth in [.3,1.5]:
                p=self.preview(preserveHoles=keep,depth=depth,backColor=YELLOW)
                area=80*80+25-(900 if keep else 0)
                self.assertAlmostEqual(p["stats"]["totalVolume"],area*1.5)
                archive=self.export(p)
                with zipfile.ZipFile(io.BytesIO(archive)) as z:
                    with Image.open(io.BytesIO(z.read("Metadata/thumbnail.png"))) as image:
                        centre=image.getpixel((int(image.width*.55),int(image.height*.55)))
                if keep:
                    self.assertEqual(centre[3],0)
                else:
                    self.assertEqual(centre,(255,255,0,255))

    def test_multiple_objects_and_minimum_area(self):
        for options,count,area in [({},2,5525),({"largestOnly":True},1,5500),
                ({"objectArea":25},2,5525),({"objectArea":25.1},1,5500)]:
            with self.subTest(**options):
                p=self.preview(**options)
                self.assertEqual(p["stats"]["outline"]["objects"],count)
                self.assertAlmostEqual(p["stats"]["totalVolume"],area*1.5)
                self.export(p)
        self.assertEqual(set(self.detect()),{RED,GREEN})
        self.assertEqual(self.detect(largestOnly=True),[RED])

    def test_project_round_trip_crop_and_original(self):
        crop={"x":5,"y":5,"width":90,"height":90,"aspect":"1:1"}
        view=self.preview(crop,outlineOffset=2.5,alphaThreshold=111,outlineSmooth=45,
                          largestOnly=True,preserveHoles=False,objectArea=.8)
        manifest=dict(crop=crop,settings=view["settings"],palette=[
            dict(source=c,target=c,name=c) for c in PALETTE],edits=[],view={})
        saved=self.session.request("save-project",dict(sourceId=self.source["id"],project=manifest))
        restored=ConversionSession().open_project(saved.data)
        self.assertEqual(restored["preview"]["settings"],view["settings"])
        self.assertEqual(restored["preview"]["image"],view["image"])
        self.assertEqual(open_project(saved.data)[1],png_bytes(self.image))
        self.assertTrue(restored["source"]["hasAlpha"])
        self.assertEqual(self.detect(crop),[RED])
        self.assertEqual(self.preview(crop)["stats"]["outline"]["objects"],1)
        self.assertEqual(self.preview()["stats"]["outline"]["objects"],2)
        self.assertEqual(self.preview(crop,outlineType="rectangle")["stats"]["totalVolume"],15000)

    def test_irregular_offsets_and_final_dimensions(self):
        p=self.preview(outlineOffset=2.5,largestOnly=True)
        self.assertEqual(p["stats"]["outline"]["size"],[85,85])
        self.assertAlmostEqual(p["stats"]["totalVolume"],(80**2+4*80*2.5+math.pi*2.5**2-25**2)*1.5,delta=.2)
        p=self.preview(outlineOffset=-2.5,largestOnly=True)
        self.assertEqual(p["stats"]["outline"]["size"],[75,75])
        self.export(p)
        palette=self.detect(outlineOffset=2.5,largestOnly=True)
        self.assertEqual(palette,[RED])
        with self.assertRaises(UserError):
            self.preview(outlineOffset=-500)
        with self.assertRaises(UserError):
            self.preview(outlineOffset=1500)

    def test_opaque_transparent_and_invalid_masks(self):
        for mode, value in [("RGB","red"),("RGBA",(255,255,255,0)),("RGBA","red")]:
            self.source=self.session.upload(png_bytes(Image.new(mode,(10,10),value)),"test.png")
            self.assertFalse(self.source["hasAlpha"])
            with self.assertRaises(UserError):
                self.preview()
            self.assertNotIn("outline",self.preview(outlineType="rectangle")["stats"])
        for config in [dict(alphaThreshold=-1),dict(alphaThreshold=256),dict(alphaThreshold=.5),
                       dict(outlineOffset=math.inf),dict(preserveHoles=1),dict(outlineSmooth=111),
                       dict(outlineType="invalid")]:
            with self.assertRaises(UserError):
                settings_checked(settings(**config))

    def test_mask_smoothing_and_solid_intersections(self):
        image=picture()
        d=ImageDraw.Draw(image)
        d.ellipse((6,12,81,91),fill=(0,0,0,0))
        d.ellipse((20,20,89,89),fill="green")
        self.source=self.session.upload(png_bytes(image),"irregular.png")
        original=footprint(settings_checked(settings()),image)
        smoothed=footprint(settings_checked(settings(outlineSmooth=80)),image)
        self.assertNotEqual(original.area(),smoothed.area())
        self.assertTrue(smoothed.outer.is_valid)
        for smooth in (False,True):
            for orientation in ("up","down"):
                preview=self.preview(smooth=smooth,outlineOffset=2.5,orientation=orientation,
                                    frameWidth=1.3,outlineSmooth=75)
                self.export(preview,forSlicer=True)

    def test_mesh_volume_backing_mm_and_manifold(self):
        p=self.preview(outlineOffset=2.5,largestOnly=True,backColor=YELLOW,frameWidth=1.33)
        for slicer in (False, True):
            with zipfile.ZipFile(io.BytesIO(self.export(p,forSlicer=slicer))) as z:
                model=ET.fromstring(z.read("3D/3dmodel.model"))
                self.assertEqual(z.read("Metadata/thumbnail.png"),self.session.request(
                    "export",dict(previewId=p["id"],format="png")).data)
            volume=0
            coords=[]
            for mesh in model.findall(".//{*}mesh"):
                vertices=np.array([[float(v.get(k)) for k in "xyz"] for v in mesh.findall(".//{*}vertex")])
                indices=np.array([[int(t.get(k)) for k in ("v1","v2","v3")] for t in mesh.findall(".//{*}triangle")])
                coords.extend(vertices)
                a,b,c=vertices[indices].transpose(1,0,2)
                edges=Counter(tuple(sorted((u,v))) for t in indices for u,v in zip(t,np.roll(t,-1)))
                self.assertEqual(set(edges.values()),{2})
                self.assertTrue((np.linalg.norm(np.cross(b-a,c-a),axis=1)>0).all())
                volume+=np.einsum("ij,ij->",a,np.cross(b,c))/6
            self.assertTrue(np.allclose(np.ptp(coords,axis=0),[85,85,1.5]))
            self.assertAlmostEqual(volume,p["stats"]["totalVolume"],delta=.02)


if __name__=="__main__":
    unittest.main()
