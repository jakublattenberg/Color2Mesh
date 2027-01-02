"""Standard-library unittest suite, no test runner dependency."""
import io,sys,unittest,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from PIL import Image
from geometry import resolve_corners,bad_corners,build_meshes,export_3mf
from palette import RegionSelection,process,detect,load_image,settings_checked,png_bytes,closest,rgb_tuple

PALETTE=['#FFFFFF','#000000','#880203','#FABB8B','#888686','#3478C0','#EBAA22','#20743E','#9D4F8B']
class Color2MeshTests(unittest.TestCase):
    def test_pixel_edit_changes_one_cell_after_cleanup(self):
        image = Image.new("RGB", (8, 6), "white")
        options = dict(width=8, height=6, pitch=1, minArea=50, depth=1, thickness=1)
        paint = dict(x=.38, y=.42, to=PALETTE[1], mode="pixel")
        labels, colors, settings, png, stats = process(image, PALETTE[:2], PALETTE[:2], options, paint=paint)
        self.assertEqual(labels[2, 3], 1)
        self.assertEqual(np.count_nonzero(labels), 1)
        self.assertEqual(stats["recolor"]["edits"][0]["grid"], [8, 6])
        _, exported = export_3mf(labels, colors, settings, png)
        self.assertEqual(exported[1]["volume"], 1.)
        edits = stats["recolor"]["edits"]
        replay = process(image, PALETTE[:2], PALETTE[:2], options, region_edits=edits)
        self.assertEqual(replay[3], png)
        resized = process(image, PALETTE[:2], PALETTE[:2], dict(options, pitch=2), region_edits=edits)
        self.assertEqual(resized[1], PALETTE[:1])
        self.assertEqual(resized[4]["recolor"]["skipped"], 1)

    def test_style_options_change_the_raster_without_changing_the_grid(self):
        gray = np.random.default_rng(42).integers(90, 150, (16, 18), dtype=np.uint8)
        image = Image.fromarray(gray).convert("RGB")
        options = dict(width=18, height=16, minArea=0)
        original = process(image, PALETTE[:2], PALETTE[:2], options)
        for style in ("geometric", "detailed"):
            result = process(image, PALETTE[:2], PALETTE[:2], dict(options, style=style))
            self.assertEqual(result[4]["grid"], original[4]["grid"])
            self.assertNotEqual(result[3], original[3])
        with self.assertRaises(ValueError):
            settings_checked({"style": "unknown"})

    def test_automatic_pitch_follows_nozzle_and_manual_pitch_is_preserved(self):
        for nozzle in (.2, .3, .4, .6, .8):
            self.assertEqual(settings_checked(dict(nozzle=nozzle, autoPitch=True, pitch=.15))["pitch"], nozzle)
        self.assertEqual(settings_checked(dict(nozzle=.3, autoPitch=False, pitch=.15))["pitch"], .15)

    def test_selection_overlay_follows_corrected_and_smoothed_edges(self):
        labels = np.array([[0, 1], [1, 0]], dtype=np.uint8)
        regions = RegionSelection(labels, PALETTE[:2], False)
        selected, overlay = regions.toggle([], {"x": .55, "y": .45})
        self.assertEqual(selected[0]["from"], PALETTE[0])
        self.assertEqual(overlay.size, (6, 6))
        self.assertGreater(overlay.getpixel((3, 2))[3], 0)
        self.assertEqual(overlay.getpixel((4, 4))[3], 0)

        labels = np.zeros((3, 3), dtype=np.uint8)
        labels[1, 1] = 1
        regions = RegionSelection(labels, PALETTE[:2], True)
        selected, overlay = regions.toggle([], {"x": .5, "y": .5})
        self.assertEqual(selected[0]["from"], PALETTE[1])
        self.assertEqual(overlay.size, (12, 12))
        self.assertEqual(overlay.getpixel((4, 4))[3], 0)
        self.assertGreater(overlay.getpixel((5, 5))[3], 0)

    def test_corner_resolution_random(self):
        for count in range(2,10):
            for seed in range(12):
                a=np.random.default_rng(seed).integers(count,size=(20,28),dtype=np.uint8)
                b,n=resolve_corners(a)
                self.assertFalse(bad_corners(b).any())
                if n:self.assertTrue(np.array_equal(a,b[1::3,1::3]))
    def test_mesh_variants(self):
        for count in (2,5,9):
            a=np.random.default_rng(count).integers(count,size=(15,20),dtype=np.uint8)
            b,_=resolve_corners(a)
            for depth in (0.6,2):
                for back in (PALETTE[0],"#123456"):
                    for smooth in (False, True):
                        with self.subTest(count=count, depth=depth, back=back, smooth=smooth):
                            ms,_=build_meshes(b,PALETTE[:count],80,60,2,depth,back,smooth=smooth)
                            self.assertAlmostEqual(sum(x[2] for x in ms),9600,places=5)
                            self.assertEqual(len(ms),count+int(depth<2 and back not in PALETTE[:count]))
    def test_nested_rings_and_islands(self):
        a=np.zeros((30,40),np.uint8);a[2:22,3:35]=1;a[6:18,8:30]=0;a[10:15,12:22]=1;a[11:13,14:18]=2
        ms,_=build_meshes(a,PALETTE[:3],123,87,1.8,.6,PALETTE[1])
        self.assertEqual(len(ms),3);self.assertAlmostEqual(sum(x[2] for x in ms),123*87*1.8)
    def test_palette_source_vs_target_and_merge(self):
        a=np.array([[[255,255,255],[0,0,0]],[[136,2,3],[250,187,139]]],np.uint8)
        im=Image.fromarray(a)
        src=[PALETTE[0],PALETTE[1],PALETTE[2],PALETTE[3]]
        target=[PALETTE[0],PALETTE[0],PALETTE[2],PALETTE[2]]
        result=process(im,src,target,dict(width=20,height=20,minArea=0))
        labels,colors,s,png,stats=result
        self.assertEqual(len(colors),2);self.assertEqual(labels.tolist(),[[0,0],[1,1]])
        self.assertEqual(len(detect(im)),4)
    def test_jpeg_example_retains_seven_distinct_regions(self):
        image = load_image((Path(__file__).resolve().parents[1] / "web" / "sample-mountains.jpeg").read_bytes())
        colors = detect(image)
        self.assertEqual(len(colors), 7)
        self.assertEqual(detect(image, 7), colors)
        # K10 can use the two additional slots and artwork selects modal RGBs.
        expanded = detect(image, 9)
        artwork = detect(image, mode="graphic")
        self.assertEqual(len(expanded), 9)
        self.assertEqual(len(artwork), 7)
        self.assertLessEqual(len(detect(image, 4)), 4)
        options = dict(width=128, height=128, pitch=1, minArea=0)
        for shades in (colors, expanded, artwork):
            with self.subTest(palette=shades):
                _, _, _, png, _ = process(image, shades, shades, options)
                preview = Image.open(io.BytesIO(png))
                regions = set()
                for x, y in [(350, 50), (550, 200), (220, 445), (112, 470),
                             (620, 815), (405, 671), (780, 556)]:
                    original = image.getpixel((x, y))
                    detected = preview.getpixel((x * preview.width // image.width,
                                                 y * preview.height // image.height))
                    regions.add(detected)
                    self.assertLessEqual(max(abs(a - b) for a, b in zip(original, detected)), 8)
                self.assertEqual(len(regions), 7)

    def test_photo_palette_keeps_small_yellow_and_orange_areas(self):
        y, x = np.indices((240, 320))
        tone = (x + 2 * y) % 144
        pixels = np.dstack((tone + 18, tone + 13, tone + 8)).astype(np.uint8)
        pixels[75:, :170] = np.dstack((tone + 86, tone + 63, tone + 47))[75:, :170]
        texture = ((x + y) % 17 - 8)[..., None]
        pixels[115:155, 167:202] = (222, 169, 7) + texture[115:155, 167:202]
        pixels[160:198, 242:287] = (205, 93, 15) + texture[160:198, 242:287]
        accents = pixels[[135, 180], [181, 261]][None]
        image = Image.fromarray(pixels)
        for count in (None, 9):
            with self.subTest(count=count):
                palette = detect(image, count)
                self.assertEqual(len(palette), 9)
                yellow, orange = closest(accents, palette)[0]
                self.assertNotEqual(yellow, orange)
                for source, index in zip(accents[0], (yellow, orange)):
                    target = rgb_tuple(palette[index])
                    self.assertLessEqual(max(abs(int(a) - b) for a, b in zip(source, target)), 16)
        photo = detect(image, 4, "photo")
        vivid = detect(image, 4, "vivid")
        self.assertEqual(len(photo), 4)
        self.assertEqual(len(vivid), 4)
        self.assertNotEqual(set(photo), set(vivid))
        yellow, orange = closest(accents, vivid)[0]
        self.assertNotEqual(yellow, orange)
        with self.assertRaises(ValueError):
            detect(image, mode="unsupported")

    def test_transparency(self):
        im=Image.new("RGBA",(1,1),(255,0,0,0))
        self.assertEqual(load_image(png_bytes(im)).getpixel((0,0)),(255,255,255))
        gif=io.BytesIO()
        im.save(gif,format="GIF")
        with self.assertRaises(OSError):
            load_image(gif.getvalue())

    def test_export_uses_valid_xml_for_titles_and_filament_names(self):
        image=Image.new("RGB",(4,3),"white")
        labels,colors,settings,png,_=process(image,PALETTE[:1],PALETTE[:1],dict(width=4,height=3,minArea=0))
        data,_=export_3mf(labels,colors,settings,png,{colors[0]:"Color\x07 & name"},"Title\x0b & name")
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            model=ET.fromstring(archive.read("3D/3dmodel.model"))
        self.assertEqual(model.find(".//{*}metadata").text,"Title & name")
        self.assertIn("Color & name",model.find(".//{*}base").get("name"))
        self.assertIn(colors[0],model.find(".//{*}base").get("name"))

    def test_frame_uses_model_dimensions_and_a_palette_color(self):
        image=Image.new("RGB",(30,24),"white")
        settings=dict(width=30,height=24,pitch=.5,depth=1,thickness=2,minArea=0,
                      backColor="#FFFFFF",frameWidth=3,frameColor="#FFA000")
        palette=["#FFFFFF","#FFA000"]
        labels,colors,checked,png,stats=process(image,palette,palette,settings)
        self.assertEqual(stats["frame"],{"width":[3,3],"color":"#FFA000"})
        self.assertEqual(colors,["#FFFFFF","#FFA000"])
        self.assertEqual(Image.open(io.BytesIO(png)).getpixel((0,0)),(255,160,0))
        data,_=export_3mf(labels,colors,checked,png)
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            model=ET.fromstring(archive.read("3D/3dmodel.model"))
        self.assertTrue(any("Orange #FFA000" in obj.get("name","") for obj in model.findall(".//{*}object")))
        for axis,span in (("x",30),("y",24),("z",2)):
            positions=[float(v.get(axis)) for v in model.findall(".//{*}vertex")]
            self.assertAlmostEqual(max(positions)-min(positions),span)
        with self.assertRaises(ValueError):
            process(image,["#FFFFFF"],["#FFFFFF"],dict(settings,frameWidth=13))
        _,colors,checked,_,stats=process(image,palette,palette,dict(settings,frameColor="#FF9900"))
        self.assertEqual(colors,palette)
        self.assertEqual(checked["frameColor"],"#FFA000")
        self.assertEqual(stats["frame"]["color"],"#FFA000")
    def test_invalid_settings(self):
        with self.assertRaises(ValueError):settings_checked(dict(thickness=1,depth=2))
        with self.assertRaises(ValueError):settings_checked(dict(smooth="false"))
    def test_recolor_region_history_and_color_mode(self):
        im = Image.new("RGB", (7, 5), "white")
        for x, y in ((1, 1), (1, 2), (5, 1)):
            im.putpixel((x, y), (0, 0, 0))
        colors = PALETTE[:3]
        options = dict(width=7, height=5, minArea=0)
        paint = dict(x=1.5/7, y=1.5/5, to=colors[2], mode="region")
        _, _, _, png, stats = process(im, colors, colors, options, paint=paint)
        preview = Image.open(io.BytesIO(png))
        self.assertEqual(preview.getpixel((1, 2)), (136, 2, 3))
        self.assertEqual(preview.getpixel((5, 1)), (0, 0, 0))
        edits = stats["recolor"]["edits"]
        replay = process(im, colors, colors, dict(options, orientation="up"), region_edits=edits)
        self.assertEqual(replay[3], png)
        self.assertEqual(replay[4]["recolor"]["skipped"], 0)
        no_match = process(im, colors, [colors[0], colors[0], colors[2]], options, region_edits=edits)
        self.assertEqual(no_match[1], colors[:1])
        self.assertEqual(no_match[4]["recolor"]["skipped"], 1)

        labels, active, settings, png, stats = process(im, colors, colors, options,
                                                        paint=dict(paint, mode="color"))
        self.assertEqual(active, [colors[0], colors[2]])
        self.assertEqual(Image.open(io.BytesIO(png)).getpixel((5, 1)), (136, 2, 3))
        data, _ = export_3mf(labels, active, settings, png)
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            root = ET.fromstring(archive.read("3D/3dmodel.model"))
            self.assertIn(colors[2] + "FF", [base.get("displaycolor") for base in root.findall(".//{*}base")])
            self.assertEqual(archive.read("Metadata/thumbnail.png"), png)

    def test_recolor_uses_visible_corrected_and_smoothed_area(self):
        colors = PALETTE[:3]
        im = Image.fromarray(np.array([[255, 0], [0, 255]], np.uint8)).convert("RGB")
        options = dict(width=3, height=3, minArea=0)
        paint = dict(x=.55, y=.45, to=colors[2], mode="region")
        result = process(im, colors, colors, options, paint=paint)
        self.assertEqual(result[4]["recolor"]["edits"][0]["from"], colors[0])
        self.assertEqual(result[4]["recolor"]["edits"][0]["x"], .25)
        self.assertEqual(result[4]["recolor"]["edits"][0]["y"], .25)

        im = Image.new("RGB", (3, 3), "white")
        im.putpixel((1, 1), (0, 0, 0))
        paint.update(x=1.1/3, y=1.1/3)
        result = process(im, colors, colors, dict(options, smooth=True), paint=paint)
        self.assertEqual(result[4]["recolor"]["edits"][0]["from"], colors[0])
        self.assertEqual(result[1], [colors[1], colors[2]])
        with self.assertRaises(ValueError):
            process(im, colors, colors, options, paint=dict(paint, x=1))
    def test_smoothing_matches_preview_and_export(self):
        im = Image.new("RGB", (3, 3), "white")
        im.putpixel((1, 1), (0, 0, 0))
        colors = PALETTE[:2]
        options = dict(width=3, height=3, depth=1, thickness=2, minArea=0,
                       backColor=colors[0], orientation="up")
        original = process(im, colors, colors, options)
        disabled = process(im, colors, colors, dict(options, smooth=False))
        self.assertEqual(original[3:], disabled[3:])

        labels, colors, settings, png, stats = process(im, colors, colors, dict(options, smooth=True))
        np.testing.assert_array_equal(labels, original[0])
        image = Image.open(io.BytesIO(png))
        self.assertEqual(image.size, (12, 12))
        self.assertEqual(image.getpixel((4, 4)), (255, 255, 255))
        self.assertEqual(image.getpixel((5, 5)), (0, 0, 0))
        volume = [part["volume"] for part in stats["materials"]]
        self.assertEqual(volume, [17.5, 0.5])
        for orientation in ("up", "down"):
            data, materials = export_3mf(labels, colors, dict(settings, orientation=orientation), png)
            self.assertEqual([part["volume"] for part in materials], volume)
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                self.assertIsNone(z.testzip())
                self.assertEqual(z.read("Metadata/thumbnail.png"), png)
                root = ET.fromstring(z.read("3D/3dmodel.model"))
                meshes = root.findall(".//{*}mesh")
                expected_outline = {(1.0, 1.5), (1.5, 1.0), (1.5, 2.0), (2.0, 1.5)}
                backing, island = [
                    {(float(v.get("x")), float(v.get("y"))) for v in mesh.findall(".//{*}vertex")}
                    for mesh in meshes
                ]
                self.assertTrue(expected_outline.issubset(backing))
                self.assertEqual(island, expected_outline)
    def test_3mf_package(self):
        l=np.zeros((15,22),np.uint8);l[:,9:]=1;l[5:10,3:7]=2
        for orientation in ('up','down'):
            s=settings_checked(dict(width=220,height=150,thickness=3,depth=1.5,orientation=orientation,backColor=PALETTE[1]))
            data,stats=export_3mf(l,PALETTE[:3],s,png_bytes(Image.new('RGB',(22,15))),title="Test & Kontrola")
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                self.assertIsNone(z.testzip())
                root=ET.fromstring(z.read('3D/3dmodel.model'))
                v=np.array([[float(el.attrib[k]) for k in ('x','y','z')] for el in root.findall('.//{*}vertex')])
                np.testing.assert_allclose(v.min(0),[0,0,0]);np.testing.assert_allclose(v.max(0),[220,150,3])
                self.assertEqual(len(root.findall('.//{*}component')),3)
                self.assertEqual(len(root.findall('.//{*}item')),1)
                self.assertEqual(len(root.findall('.//{*}base')),3)
if __name__=='__main__':unittest.main(verbosity=2)
