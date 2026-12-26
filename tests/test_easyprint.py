"""Printables hand-off. Exercise the public conversion path without uploading anything."""
import io
import sys
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from conversion import ConversionSession
from palette import png_bytes

COLOURS = ['#FFFFFF','#CB1212','#2752AF','#55AE33']
NAMES = dict(zip(COLOURS,['Cotton','Červená & "PLA"','Ocean','Apple']))


def fixture():
    """94 floating coloured spots and one backing. All use only four materials."""
    image = Image.new("RGB",(101,101),"white")
    draw = ImageDraw.Draw(image)
    for i in range(94):
        x,y = 3+i%10*10,3+i//10*10
        draw.rectangle((x,y,x+4,y+4),fill=COLOURS[1+i%3])
    return image


def unpack(download):
    with zipfile.ZipFile(io.BytesIO(download.data)) as archive:
        return {key:archive.read(key) for key in archive.namelist()}


def shells(mesh):
    roots = list(range(len(mesh.find("{*}vertices"))))

    def root(i):
        while i != roots[i]:
            roots[i] = roots[roots[i]]
            i = roots[i]
        return i

    for face in mesh.find("{*}triangles"):
        a,b,c = (int(face.get(v)) for v in ("v1","v2","v3"))
        for j in (b,c):
            roots[root(j)] = root(a)
    return len(set(map(root,range(len(roots)))))


class EasyPrintTests(unittest.TestCase):
    def compare(self, image, colours, **overrides):
        session = ConversionSession()
        source = session.upload(png_bytes(image),"Private_name.png")
        settings = dict(width=101,height=101,thickness=1,depth=.6,backColor=colours[0],minArea=0)
        settings.update(overrides)
        view = session.request("preview",dict(sourceId=source["id"],sourcePalette=colours,
            targetPalette=colours,settings=settings))
        request = dict(previewId=view["id"],format="3mf",names=NAMES)
        local = session.request("export",request)
        transfer = session.request("export",dict(request,forSlicer=True))
        self.assertEqual(local.headers,transfer.headers)
        standard,grouped = unpack(local),unpack(transfer)
        self.assertEqual(standard["Metadata/thumbnail.png"],grouped["Metadata/thumbnail.png"])
        for entry in ("Metadata/Slic3r_PE_model.config","Metadata/Slic3r_PE.config"):
            self.assertNotIn(entry,standard)
            self.assertIn(entry,grouped)
        for data in grouped.values():
            self.assertNotIn(b"Private_name",data)
        old = ET.fromstring(standard["3D/3dmodel.model"])
        new = ET.fromstring(grouped["3D/3dmodel.model"])
        old_parts = old.findall(".//{*}object[{*}mesh]")
        self.assertEqual(len(old.findall(".//{*}component")),len(old_parts))
        self.assertEqual(len(new.findall(".//{*}object")),1)
        self.assertEqual(len(new.findall(".//{*}item")),1)
        obj = new.find(".//{*}object")
        self.assertEqual(obj.get("id"),new.find(".//{*}item").get("objectid"))
        self.assertEqual(new.get("unit"),"millimeter")
        model = ET.fromstring(grouped["Metadata/Slic3r_PE_model.config"])
        self.assertEqual(model.find("object").get("id"),obj.get("id"))
        parts = model.findall("./object/volume")
        self.assertEqual(len(parts),len(old_parts))
        colours = [base.get("displaycolor")[:7] for base in new.findall(".//{*}base")]
        self.assertEqual(len(set(colours)),len(parts))
        config = grouped["Metadata/Slic3r_PE.config"].decode()
        for key in ("filament_colour","extruder_colour"):
            self.assertIn("; "+key+" = "+";".join(colours)+"\n",config)
        mesh = obj.find("{*}mesh")
        vertices,faces = mesh.find("{*}vertices"),mesh.find("{*}triangles")
        vertex_offset = face_offset = 0
        for slot,(part,volume,colour) in enumerate(zip(old_parts,parts,colours)):
            meta = {el.get("key"):el.get("value") for el in volume.findall("metadata")}
            self.assertEqual(meta["name"],part.get("name"))
            self.assertIn(colour,meta["name"])
            self.assertIn(NAMES[colour],meta["name"])
            self.assertEqual(meta["extruder"],str(slot+1))
            self.assertEqual(meta["volume_type"],"ModelPart")
            self.assertEqual(int(volume.get("firstid")),face_offset)
            original = part.find("{*}mesh")
            for vertex in original.find("{*}vertices"):
                self.assertEqual(vertex.attrib,vertices[vertex_offset].attrib)
                vertex_offset+=1
            base_vertex = vertex_offset-len(original.find("{*}vertices"))
            for face in original.find("{*}triangles"):
                actual=faces[face_offset]
                self.assertEqual(actual.get("pid"),obj.get("pid"))
                self.assertEqual(int(actual.get("p1")),slot)
                for key in ("v1","v2","v3"):
                    self.assertEqual(int(actual.get(key)),base_vertex+int(face.get(key)))
                face_offset+=1
            self.assertEqual(int(volume.get("lastid")),face_offset-1)
        self.assertEqual(vertex_offset,len(vertices))
        self.assertEqual(face_offset,len(faces))
        return mesh,parts

    def test_95_shells_remain_four_material_parts(self):
        mesh,parts=self.compare(fixture(),COLOURS)
        self.assertEqual(shells(mesh),95)
        self.assertEqual(len(parts),4)

    def test_rounded_alpha_and_full_depth(self):
        image=fixture()
        self.compare(image,COLOURS,outlineType="rounded",cornerRadii=[12,8,7.5,20],
                     cornersLinked=False,orientation="up",smooth=True,depth=1)
        image=image.convert("RGBA")
        draw=ImageDraw.Draw(image)
        draw.ellipse((35,35,65,65),fill=(0,0,0,0))
        self.compare(image,COLOURS,outlineType="alpha",outlineOffset=1,
                     offsetColor=COLOURS[1],frameWidth=.5,frameColor=COLOURS[2])

    def test_single_colour(self):
        self.compare(Image.new("RGB",(30,40),"white"),COLOURS[:1])


if __name__=="__main__":
    unittest.main()
