"""Orientation, material-only palette rows and project recovery through the shared API."""
import io
import json
from collections import Counter
import sys
import unittest
import zipfile
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from conversion import ConversionSession
from messages import UserError
from palette import png_bytes
from project import FORMAT, MANIFEST, IMAGE, open_project

PALETTE = ["#FF0000", "#008000", "#0000FF", "#FFFF00"]
RED, GREEN, BLUE, YELLOW = PALETTE
EXTRA = "#FF00FF"

def decode_image(data):
    import base64
    with Image.open(io.BytesIO(base64.b64decode(data))) as image:
        return np.asarray(image.convert('RGBA'))


class FlipAndPaletteTests(unittest.TestCase):
    def setUp(self):
        self.session = ConversionSession()
        self.image=Image.new("RGBA",(17,13),(0,0,0,0))
        draw=ImageDraw.Draw(self.image)
        # Asymmetric crop (2,1) of size 12x10. The deliberately off-centre
        # details cover diagonal junctions, a hole and a detached island.
        draw.rectangle((2,1,13,10),fill=RED)
        draw.rectangle((2,1,4,4),fill=GREEN)
        draw.rectangle((10,7,13,10),fill=BLUE)
        draw.rectangle((6,3,7,4),fill=YELLOW)
        draw.rectangle((8,5,9,6),fill=YELLOW)
        draw.rectangle((2,7,5,10),fill=(255,255,255,0))
        draw.rectangle((3,8,3,8),fill=GREEN)
        draw.rectangle((11,2,11,3),fill=(0,0,0,0))
        self.raw=png_bytes(self.image)
        self.src=self.session.upload(self.raw,"test.png")["id"]
        self.crop=dict(x=2,y=1,width=12,height=10)
        self.opts=dict(width=12,height=10,thickness=1.4,depth=.6,backColor=RED,
                       pitch=1,minArea=0,autoPitch=False)
        self.names={col:col for col in PALETTE}
        self.names[EXTRA]="Pink PLA"
        self.rows=[dict(source=c,target=c,name=c) for c in PALETTE]
        self.extra=dict(source=EXTRA,target=EXTRA,name="Pink PLA",manual=True)

    def convert(self, rows=None, edits=None, paint=None, **options):
        rows=self.rows if rows is None else rows
        return self.session.request("preview",dict(sourceId=self.src,crop=self.crop,
            sourcePalette=[None if row.get("manual") else row["source"] for row in rows],
            targetPalette=[row["target"] for row in rows],settings=dict(self.opts,**options),
            regionEdits=edits or [],paint=paint,names=self.names))

    def export(self, view, shared=False, session=None):
        data=(session or self.session).request("export",dict(previewId=view["id"],format="3mf",forSlicer=shared)).data
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            xml=ET.fromstring(archive.read("3D/3dmodel.model"))
            self.assertEqual(archive.read("Metadata/thumbnail.png"),
                             (session or self.session).request("export",dict(previewId=view["id"],format="png")).data)
            if shared:
                volumes=ET.fromstring(archive.read("Metadata/Slic3r_PE_model.config")).findall(".//volume")
                self.assertEqual(len(volumes),len(xml.findall(".//{*}base")))
                for i,v in enumerate(volumes):
                    self.assertEqual(v.find("metadata[@key='extruder']").get("value"),str(i+1))
        return xml

    def test_flip_each_way_and_combined_after_crop_with_alpha(self):
        for style in ("original","geometric","detailed"):
            for mode in ("rectangle","alpha"):
                options=dict(style=style,outlineType=mode,smooth=True)
                first=self.convert(**options)
                for x,y in [(True,False),(False,True),(True,True)]:
                    with self.subTest(style=style,mode=mode,x=x,y=y):
                        view=self.convert(**options,flipX=x,flipY=y)
                        for kind in ("image","editMask"):
                            if kind in first:
                                np.testing.assert_array_equal(decode_image(view[kind]),
                                    decode_image(first[kind])[::-1 if y else 1,::-1 if x else 1])
                        self.assertEqual(view["stats"]["materials"],first["stats"]["materials"])
                        self.assertEqual(view["stats"]["grid"],first["stats"]["grid"])
                self.assertEqual(first["image"],self.convert(**options,flipX=False,flipY=False)["image"])

    def test_rounded_corners_stay_in_model_space(self):
        radii=[6,1,2,3]
        p=self.convert(flipX=True,flipY=True,outlineType="rounded",cornerRadii=radii,cornersLinked=False)
        self.assertEqual(p["settings"]["cornerRadii"],radii)
        thumb=decode_image(p["image"])
        self.assertEqual(thumb[40,40,3],0)
        self.assertEqual(thumb[-41,-41,3],255)
        self.export(p)

    def test_manual_fifth_colour_does_not_change_source_labels(self):
        for options in [{},dict(style="geometric",width=8,height=7),dict(frameWidth=1,frameColor=GREEN),
                        dict(outlineType="alpha",outlineOffset=.5,offsetColor=RED,outlineSmooth=55),
                        dict(flipX=True,flipY=True,smooth=True)]:
            first=self.convert(**options)
            original=self.session.previews[first["id"]].labels
            for color in ("#FFFFFF","#090909",EXTRA):
                rows=self.rows+[dict(self.extra,target=color)]
                p=self.convert(rows,**options)
                np.testing.assert_array_equal(self.session.previews[p["id"]].labels,
                                              original)
                self.assertEqual(p["image"],first["image"])
                self.assertEqual(p["stats"]["materials"],first["stats"]["materials"])
                self.assertEqual(p["stats"]["sourceUsage"][-1],0)
                self.assertNotIn(color,p["stats"]["imageColors"])
        for grouped in (False,True):
            self.assertEqual(len(self.export(p,grouped).findall(".//{*}base")),4)

    def test_paint_flip_merge_and_round_trip(self):
        rows=self.rows+[self.extra]
        rows[1].update(locked=True,filament=dict(id="g",brand="Custom",name="Olive",material="PLA",
                     line="local",finish="matte",source="user",hex=GREEN))
        view=self.convert(rows,paint=dict(x=.1,y=.1,mode="region",to=EXTRA))
        edits=view["stats"]["recolor"]["edits"]
        upright=self.convert(rows,edits)
        flipped=self.convert(rows,edits,flipX=True,flipY=True)
        np.testing.assert_array_equal(decode_image(flipped["image"]),decode_image(upright["image"])[::-1,::-1])
        selection=[]
        for x,y in [(.15,.15),(.8,.85)]:
            result=self.session.request("select-regions",dict(previewId=flipped["id"],
                                      point=dict(x=x,y=y),selection=selection))
            selection=result["selection"]
        self.assertEqual(len(selection),2)
        p=self.convert(rows,edits,dict(mode="merge",regions=selection,to=YELLOW),flipX=True,flipY=True)
        edits=p["stats"]["recolor"]["edits"]
        self.assertEqual(len(edits),2)
        p=self.convert(rows,edits,dict(x=.04,y=.04,mode="pixel",to=EXTRA),flipX=True,flipY=True)
        edits=p["stats"]["recolor"]["edits"]
        self.assertEqual(len(edits),3)
        self.assertEqual(edits[-1]["mode"],"pixel")
        self.assertGreater(edits[-1]["x"],.9)
        self.assertGreater(edits[-1]["y"],.9)
        normal=self.convert(rows,edits)
        self.assertEqual(normal["stats"]["recolor"]["skipped"],0)
        np.testing.assert_array_equal(decode_image(p["image"]),decode_image(normal["image"])[::-1,::-1])
        self.assertEqual(p["image"],self.convert(rows+[dict(self.extra,target="#654321")],edits,flipX=True,flipY=True)["image"])
        rows.append(dict(self.extra,target="#654321"))
        project=dict(settings=p["settings"],palette=rows,crop=self.crop,edits=edits,
                     view=dict(count="5",appliedCount="4",autoPalette=False))
        data=self.session.request("save-project",dict(sourceId=self.src,project=project)).data
        new=ConversionSession()
        opened=new.open_project(data)
        self.assertEqual(open_project(data)[1],self.raw)
        self.assertEqual(opened["project"]["palette"],rows)
        self.assertEqual(opened["project"]["edits"],edits)
        self.assertEqual(opened["project"]["view"]["appliedCount"],"4")
        self.assertEqual(opened["preview"]["image"],p["image"])
        for shared in (False,True):
            xml=self.export(opened["preview"],shared,new)
            names=[b.get("name") for b in xml.findall(".//{*}base")]
            self.assertTrue(any("Pink PLA" in name for name in names))
            self.assertFalse(any("#654321" in name for name in names))

    def test_manual_material_for_geometry_only(self):
        for options in [dict(backColor=EXTRA),dict(frameColor=EXTRA,frameWidth=1),
                        dict(outlineType="alpha",outlineOffset=.5,offsetColor=EXTRA),
                        dict(outlineType="alpha",preserveHoles=False,backColor=EXTRA,depth=1.4)]:
            p=self.convert(self.rows+[self.extra],flipX=True,**options)
            self.assertNotIn(EXTRA,p["stats"]["imageColors"])
            self.assertIn(EXTRA,[m["color"] for m in p["stats"]["materials"]])
            for shared in (False,True):
                xml=self.export(p,shared)
                self.assertTrue(any("Pink PLA" in b.get("name") for b in xml.findall(".//{*}base")))

    def test_mesh_matches_reflected_raster(self):
        for outline in ("rectangle","alpha"):
            settings=dict(outlineType=outline,orientation="down",backColor=EXTRA)
            normal=self.convert(self.rows+[self.extra],**settings)
            flipped=self.convert(self.rows+[self.extra],**settings,flipX=True,flipY=True)
            a=self.session.previews[normal["id"]]
            b=self.session.previews[flipped["id"]]
            np.testing.assert_array_equal(a.labels[::-1,::-1],b.labels)
            self.assertEqual(a.colors,b.colors)
            for share in (False,True):
                centres=[]
                for p in (normal,flipped):
                    model=self.export(p,share)
                    total=0
                    coords=[]
                    for mesh in model.findall(".//{*}mesh"):
                        vertices=np.array([[float(v.get(k)) for k in "xyz"] for v in mesh.findall(".//{*}vertex")])
                        indices=np.array([[int(t.get(k)) for k in ("v1","v2","v3")] for t in mesh.findall(".//{*}triangle")])
                        coords.extend(vertices)
                        u,v,w=vertices[indices].transpose(1,0,2)
                        self.assertTrue((np.linalg.norm(np.cross(v-u,w-u),axis=1)>0).all())
                        edges=Counter((i,j) for tri in indices for i,j in zip(tri,np.roll(tri,-1)))
                        self.assertTrue(all(n==1 and edges[j,i]==1 for (i,j),n in edges.items()))
                        volumes=np.einsum("ij,ij->i",u,np.cross(v,w))/6
                        self.assertGreater(volumes.sum(),0)
                        total+=volumes.sum()
                        if not share:
                            centres.append(np.average(u+v+w,axis=0,weights=volumes)[:2]/4)
                    self.assertAlmostEqual(total,p["stats"]["totalVolume"],delta=.02)
                    np.testing.assert_allclose(np.ptp(coords,axis=0),[12,10,1.4],atol=.001)
                if not share:
                    before,after=np.split(np.array(centres),2)
                    np.testing.assert_allclose(before+after,np.broadcast_to(before[0]+after[0],before.shape),atol=.001)

    def test_legacy_palette_and_unflipped_points(self):
        manifest=dict(format=FORMAT,version=7,imageName="old.png",crop=self.crop,
                      settings=self.opts,palette=self.rows,edits=[],view=dict(count="4"))
        archive=io.BytesIO()
        with zipfile.ZipFile(archive,"w") as package:
            package.writestr(MANIFEST,json.dumps(manifest))
            package.writestr(IMAGE,self.raw)
        result=self.session.open_project(archive.getvalue())
        self.assertEqual(result["project"]["palette"],self.rows)
        self.assertFalse(result["preview"]["settings"].get("flipX",False))
        self.assertFalse(result["preview"]["settings"].get("flipY",False))
        self.assertEqual(result["preview"]["image"],self.convert()["image"])
        p=self.convert(self.rows+[self.extra],flipX=True,flipY=True,
                       paint=dict(mode="region",x=0,y=0,to=EXTRA))
        self.assertEqual(p["stats"]["recolor"]["edits"][0]["from"],BLUE)

    def test_unused_row_between_sources_and_duplicate_material(self):
        initial=self.convert()
        rows=self.rows[:2]+[dict(self.extra,target=GREEN)]+self.rows[2:]
        p=self.convert(rows)
        self.assertEqual(p["image"],initial["image"])
        self.assertEqual(p["stats"]["sourceUsage"][2],0)
        self.assertEqual(len(self.export(p,True).findall(".//{*}base")),4)
        rows.pop(2)
        self.assertEqual(self.convert(rows)["image"],initial["image"])

    def test_explicit_reduction_and_material_limit(self):
        self.assertEqual(self.convert(self.rows+[self.extra])["image"],self.convert()["image"])
        # Explicit inclusion changes only the classification source, not the reduction algorithm.
        self.image.putpixel((8,8),(255,0,255,255))
        self.src=self.session.upload(png_bytes(self.image),"explicit.png")["id"]
        extra=dict(self.extra,manual=False)
        self.assertNotEqual(self.convert(self.rows+[extra])["image"],self.convert()["image"])
        self.convert(self.rows+[self.extra]*5)
        with self.assertRaises(UserError):
            self.convert(self.rows+[self.extra]*6)
        with self.assertRaises(UserError):
            self.convert([self.extra])
        with self.assertRaises(UserError):
            self.convert(flipX=1)
