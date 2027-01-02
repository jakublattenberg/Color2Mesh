# Color2Mesh

<img src="web/color2mesh-logo.png" alt="Color2Mesh logo" width="72" height="72">

[Česká dokumentace](README.cs.md) · [Changelog](CHANGELOG.md) · [GitHub Pages publishing guide](PUBLISHING.md)

Color2Mesh turns flat artwork into multi-material 3MF models for FDM printing. Its English and Czech interface runs in your browser, either from GitHub Pages or through a local Windows launcher. Logos, illustrations and simplified portraits with distinct colours work best.

New images are sized to 200 mm on their longest side. The initial model thickness is 1 mm, with a colour depth of 0.6 mm.

**Stable release v1.3 · Color Processing 2.0** · Internal build `1.30.0` · Project format 8

[Release notes for v1.3](RELEASE_NOTES_v1.3.md) · [v1.2 · User Interface & Workflow](RELEASE_NOTES_v1.2.md) · [v1.1 · Image Editing & Geometry](RELEASE_NOTES_v1.1.md)

Use the toolbar beside the preview to crop, flip and recolour your image. Hide the settings panel for a larger preview, or collapse individual sections to keep the current values in view. **What’s New** in the header lists the highlights of each release.

## What it does

- Opens PNG, JPEG, WebP, BMP and TIFF files. It detects a palette automatically or reduces the image to a selected target of 2–9 colours. The detector uses shades present in the sampled artwork.
- Separates source colours, which classify pixels, from filament colours, which appear in the model. You can name filaments and save reusable palettes in your browser.
- Recolours one connected region or every region of the same colour by clicking the processed preview. Undo a single edit or reset all manual edits.
- Highlights multiple selected regions and assigns them one filament in a single undoable edit.
- Edits individual cells of the working grid at high zoom. Pixel edits appear immediately in the grid. Use **Refresh preview** once to apply the batch before exporting PNG or 3MF. You can save the project with pending edits.
- Saves and opens a self-contained `.c2m` project with the original image, palette, model settings and manual recolouring.
- Offers Standard, Geometric and Detailed conversion styles. Geometric consolidates colours in triangular patches, while Detailed enhances local contrast before palette mapping. Detail presets, small-island cleanup and optional contour smoothing have independent controls.
- Exports a PNG preview and a 3MF assembly with named material parts. The exporter checks meshes for closure, consistent orientation, degenerate triangles and volume.

### Workspace and settings

On desktop, use the panel icon next to zoom to hide or show settings. The preview keeps its zoom. The browser remembers the layout separately from the project. On small screens the settings stay below the preview. If a value needs correction, the relevant section opens.

Collapse **Detail and printing** to check conversion style, preset, nozzle diameter and manual pixel size. **Backing & Frame** shows which colours the model uses. At full colour depth there is no separate backing. Filling holes in a transparency outline can still use the backing colour. The summary uses the calculated outline to identify the fill.

Use the top toolbar to open an image or project, save your work and export a PNG or 3MF. The preview toolbar starts with crop, horizontal flip, vertical flip and the recolouring brush. **EasyPrint / PrusaSlicer** opens the transfer options. Check the material list, model dimensions, warnings and Arachne tip below the preview.

Use the brush beside the preview to open **Manual recolouring**. Choose a mode and click a swatch or select the target filament by name. Undo, clear edits and refresh are next to the preview. On phones the tools run across the top of the image. Pixel changes still wait for **Refresh preview**.

The settings panel has six sections. Start with **Colour detection**, **Colour palette** and **Model dimensions**. Under **Colour palette**, use **Saved palettes** below **Add colour** to apply, save or delete a palette. Expand **Model outline**, **Backing & Frame** or **Detail and printing** as needed. Click any heading or use Enter or Space to toggle it. The two buttons above the sections expand or collapse all six. Collapsed headings show current settings. The browser remembers which sections are open for this site, independently of the project. Changing section visibility keeps your preview and edits.

On phones the top toolbar shows icons in one row. The orange buttons at either end open an image and export a 3MF. In between, from left to right, are the sample image, open project, save project, PNG export and slicer transfer. A teal highlight marks the active preview and flips. Use Tab to move between controls and Enter or Space to activate a focused button. Hover over an icon-only button for its name.

The centre zoom control shows **Fit** or the current percentage. Click it to fit the preview to the window. Switching language or theme keeps the current zoom and palette. The icons are part of the page and work offline.

## Run from a website

The static app runs from the GitHub Pages project root. For offline use, open the site online, generate a preview and export a 3MF once. Reopen the same address in the same browser profile. Clearing site data removes the offline cache and browser libraries.

The web version checks for updates on opening, when you return after a break and when connectivity returns. When the update is ready, an empty tab reloads automatically as soon as it is visible. With an image or work in progress, choose **Later** or save your project as a `.c2m` file before selecting **Update**. Each tab decides when to reload. Conversion runs on this device. See the [publishing guide](PUBLISHING.md).

When moving from a build predating the update prompt, save your project and reload the page once after the new worker is installed. Manual cache clearing can remove your filament library. The local Python server and EXE use the files you install locally.

## Run on Windows

1. Install the latest 64-bit Python 3.14 maintenance release if you do not already have a compatible Python installation.
2. Obtain and extract the source archive, or open your local checkout.
3. Run `Spustit_Color2Mesh.cmd`. The first run creates `.venv` and installs dependencies, which requires an internet connection.
4. Open [http://127.0.0.1:8787/](http://127.0.0.1:8787/) if the launcher does not open your browser. Keep the terminal open while you work. Use **Quit** (**Ukončit** in Czech) in the app or press **Ctrl+C** in the terminal.

You can also set up and launch Color2Mesh manually from the project directory in PowerShell.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

If port 8787 is in use, pass `--port 8788` or `--port 0` to choose an available port. Browser-stored palettes are tied to the address and port.

### Optional Windows build

After setting up `.venv`, run `Vytvorit_EXE.cmd` to build a portable folder with PyInstaller. Keep the executable together with the other files in `dist\Color2Mesh`. The source tree does not include a compiled executable.

## Make your first model

1. Click **Sample image** to try a portrait with a transparent background. **Model outline → Image transparency** follows the figure. Use **Open image** for your own file. The app starts in English and remembers your language choice.
2. Review **Colour palette** and assign your filament colours. For local corrections, click the brush beside the preview, choose a filament and click a region in **Result**. In **Multiple regions**, click each region you want to highlight and use **Merge selection** to assign the chosen filament. Click a selected region again to remove it from the selection.
3. Set the physical dimensions and colour depth and select a backing colour from the current palette. A depth equal to the full thickness produces a model without a backing layer. Choose **Detail level** to adjust the raster resolution and small-island threshold together.
4. Click **Export 3MF** and open the result in your slicer. Review the filament assignments and print settings there. The 3MF contains model geometry and materials. Printer-specific profiles are configured in the slicer.

For thin lines in PrusaSlicer, select **Print Settings → Layers and perimeters → Perimeter generator → Arachne**. Check the layer preview after slicing to make sure the thin lines are visible.

### EasyPrint and PrusaSlicer

**Export 3MF** saves the standard assembly locally. **Send 3MF to Printables** sends a single 3MF with parts grouped by colour. Both slicer links refer to that file.

The EasyPrint file uses one object and one named volume per used colour. Each volume carries the target HEX shade, filament name and a logical tool number. Disconnected islands keep their original positions. Colour information is also stored on the triangles. The model includes no printer profile. Check actual spools after import.

If a transfer fails, **Send directly to EasyPrint** resubmits the generated 3MF using the Printables form in a new tab. **Download 3MF** saves that same model for manual import in PrusaSlicer without another upload or conversion.

Select **EasyPrint / PrusaSlicer** and confirm **Send 3MF to Printables**. Open the uploaded model in EasyPrint in a new tab or in the installed desktop PrusaSlicer with its downloader enabled. Mobile devices offer EasyPrint only. Review filament assignments in the slicer.

Both shortcuts use the [Printables import service](https://slicer.printables.com/developers/import). Only the confirmed transfer sends the model, including its preview and material names, with a generic title and filename. The temporary link works for 30 minutes. Printables documents automatic storage cleanup within a day and a 100 MB size limit. **Export 3MF** stays local and works offline.

Use **Save project** to keep working on the model later. **Open project** restores the original image, palette, settings, preview view and edit history, including applied merges. The project file contains the source image itself. Treat it like the image when sharing.

The default requested pixel size matches the nozzle diameter. For example, a 0.30 mm nozzle gives a 0.30 mm pixel size. Uncheck **Match pixel size to nozzle** to use a manual value. Use **Single pixel → Zoom to pixels** for fine corrections.

The Windows server listens only on `127.0.0.1`. The website uses a worker on the current device. Unsaved source images, previews and manual edits last for the current session. Uploads are limited to 35 MiB and source images to 40 megapixels. Fine details below the extrusion width may be difficult to print. If a detailed image exceeds the mesh complexity limit, increase the pixel size or the small-island threshold.

## Crop an image

After opening a file or the sample, select **Crop image** (two overlapping corners) next to the project controls. The editor always shows the full original. Choose **Free crop** or 1:1, 2:3, 3:4, 4:5, 9:16, 3:2, 4:3, 5:4 or 16:9. Drag the selection to move it. Drag a corner or an edge to resize it. You can also use the arrow keys to move, Alt + arrows to resize and Shift for larger steps. The size is measured in original pixels.

**Apply crop** recalculates the preview, PNG and 3MF from the selected area. The longer side retains its current size in millimetres. Thickness, colour depth and a manually selected backing stay in place. Automatic colour detection uses the crop, while manual palettes, locked shades and assigned filaments are preserved. Changing the crop clears manual region and pixel edits because their coordinates belong to the previous image. Save a project first if you want to keep those edits.

**Cancel** or Escape discards the selection. To remove an existing crop, choose **Restore original image** or **No crop**, then confirm. A cropped `.c2m` project includes the **full original file**, including areas outside the crop. Project format 8 also saves both flips, manual colours, the selected and applied colour counts, the outline and linked or independent corner radii. Older projects open with both flips off and their existing palette assignments. Projects from version 6 retain their corner radii. Version 5 retains its crop and versions 1–4 open without one.

## Flip the artwork

Use **Flip horizontally** or **Flip vertically** beside Crop. Press the same button again to undo that axis. Both can be active. Reopening Crop shows the full image in the selected orientation, with the same pixels selected. Cancelling leaves the last confirmed crop intact.

The artwork, transparency and manual edits move together. The original file, model dimensions, individual corner radii and filament assignments stay in place. The result preview, PNG and both 3MF paths use the same orientation.

## Add a colour without changing the image

1. Apply a four-colour palette, then click **＋ Add colour**. The fifth row is **Manual**. Set its name, HEX or filament. The four source colours still determine the image, including after resizing.
2. Use the extra colour to paint pixels, recolour or merge regions, or choose it for backing, a frame or an outline offset. Filling holes uses the backing shade. Check the material list for each colour’s role. Unused rows take no space in the 3MF.
3. Click **Manual** to lock the new shade for the next reduction. Select **5 colours**, then **Apply colouring**. When matching filaments, clear **Keep existing regions and recolouring** to recompute the regions. A fresh reduction can replace unlocked rows.
4. Remove an unused row with **×**. Unlock it first. Rows needed by the image, model or edit history are protected. The palette holds up to nine rows, including unused ones. Identical target HEX values share a material.

## Model outline

**Model outline** selects the printable footprint. **Rectangle** keeps the original rectangular workflow. **Rounded rectangle** uses four configurable corner radii. **Image transparency** traces the alpha channel of the confirmed crop. The source stays intact. The UI enables this option when the crop contains varying alpha values with both visible and transparent pixels.

### Image transparency

1. Open a transparent PNG, WebP or another supported image with an alpha channel. Confirm the crop and set the width and height in millimetres. They define the scale of the *whole cropped canvas*, including transparent margins.
2. Select **Image transparency**. The chequerboard shows the space outside the part. **Alpha threshold** keeps pixels at or above the selected alpha (0–255, default 128). Alpha zero is always excluded.
3. Adjust **Outline offset** in mm. Positive values add a strip in a palette colour, negative values cut into the silhouette. The default is 0. Check the final dimensions below the controls. The model can grow past the source and still retain its original scale. The maximum final side is 2000 mm.
4. Use **Outline smoothing** (0–100) to soften stair steps. Zero preserves the original outline. **Minimum object area** removes separate islands by area in mm². **Keep largest object only** limits the model to the largest island. Colour clean-up inside the artwork has separate controls.
5. Keep **Preserve internal holes** enabled for real through-holes. Disable it to fill them with the backing colour. The same geometry clips the frame, coloured layers and backing. PNG and 3MF use the same outline. Multiple disconnected objects may require separate handling during printing.

Changing dimensions, corner radii or a transparency outline keeps the entire palette in order, even when some colours disappear from the preview. Filament assignments, locks, priority colours, manual edits and the backing, frame and offset colours stay in place.

To detect colours again, select **Automatic** under **Colour detection** and click **Apply colouring**. Detection samples the visible part of the current crop inside the outline, respecting the alpha threshold and locked colours. Save a project to reopen the original, crop and outline parameters together. Format 8 also reads earlier projects, using the original rectangle or stored corner radii.

The contour is sampled at up to 1400 pixels along the longest side and processed in millimetres. Very small details can disappear after resizing, offsetting or smoothing. The preview and size readout use the final cropped bounds. Check thin features in your slicer.

## Corner Radius

After applying a crop, enter a radius in millimetres or drag the slider in **Corner Radius**. **Maximum** sets all four radii to half the shorter side. A 100 × 100 mm square becomes a circle with a 50 mm radius. A 200 × 100 mm rectangle becomes a capsule. **Reset** sets all radii to zero and restores the rectangle with the same crop.

Clear **Link all four corners** to edit each corner separately. Two neighbouring radii can add up to at most the length of their shared side. If you shrink the model, the controls reduce any oversized radii to fit.

The preview updates as you drag. The PNG is transparent outside the outline. The 3MF follows the same outline through the coloured regions, optional frame and backing. Thickness and colour depth stay the same.

## What’s New

Open **What’s New** to see the v1.3, v1.2, v1.1 and v1.0 releases, newest first. The dot disappears when you open the list. Your browser remembers the last revision you read. The list also works offline.

## Compatibility and limits

- v1.3 opens project formats 1–8. **Save project** writes format 8. Keep a separate copy of the old file if you still use v1.0. Saving a cropped project includes the entire source image.
- Choose one outline at a time. Corner radii belong to the rounded rectangle. Image transparency uses the input image’s alpha channel. A solid white JPEG background stays part of the picture.
- The app converts flat colours into material regions. Gradients, narrow gaps and fine lines can change with the print resolution. Check the layer preview and the filament mapping before printing.
- PNG and standard 3MF export work offline after caching. Sending a model to Printables requires a connection. If the browser reports that it is offline, close the slicer dialog and use **Export 3MF**.

## Colour detection

With **Automatically** as the colour source, select a detection method and choose **Apply colouring**.

- **Balanced** is the default for mixed artwork and photos. It looks for flat areas first, then selects representative shades if needed.
- **Flat artwork** picks the most frequent eligible source colour in each group of related shades. Try it for logos and illustrations.
- **Photographs** prioritises tonal fidelity in shadows, highlights and gradients.
- **Vivid colours** favours small, connected accents of saturated colour. The overall image may be less faithful to the original.

### Advanced colour settings

Choose **Automatic** as the colour source and **Vivid colours** as the detection method. Expand **Advanced colour settings** below the method.

- **Small colour accent protection** gives small, connected colours a better chance of getting a palette slot. Choose **Off** (0), **Low** (4), **Normal** (8, default) or **High** (12). Off keeps saturation weighting. Stronger protection can displace a more common shade and cannot guarantee a printable feature.
- **Suppress isolated colour noise** is on by default. It reduces the influence of scattered pixels on shade selection. Turn it off to compare the result if a small accent disappears. It does not remove pixels or change the minimum printable size.
- **Reset defaults** selects Normal and turns suppression on. The preview and manual changes stay in place until you choose **Apply colouring** for a new detection. Save a copy first if you want to keep both versions.

The pending notice distinguishes your selection from the settings used for the last detection. Projects store both in optional format 8 view fields. Opening an older project restores the saved palette and uses Normal with suppression on for a future Vivid detection. Confirming a crop uses the last applied detection settings. Exact colours retain their previous rules. Vivid controls also apply within rounded and transparency-based outlines when adaptive detection is needed. Filament matching uses its own colour source.

In v1.3, K10 selects shades from the active crop. **Automatic** uses the same colour count decision as v1.2. When the sample contains up to nine distinct colours within your limit, all of them are kept, including isolated pixels. Similar shades can share a group, so the palette can contain fewer colours than requested. Rounded corners and transparency outlines use K10 within the artwork boundary. The histogram and spatial weights ignore pixels outside the artwork, including gaps and holes; the outline itself is not a colour edge.

Changing the method alone leaves your palette and edits in place. Save a copy before applying a new reduction. Opening a project restores its saved colours and edits. The new detection can take longer, particularly in the web version.

The project saves the selected method. **Restore automatic colouring** returns to **Balanced**. Manufacturer and library sources use their selected filament colours.

### Why a palette can differ from earlier results

Opening a project restores its saved palette. Selecting **Apply colouring** can produce a different result. For example, excluding the background of a transparent image can free a slot for a visible shade. Each lock reserves a slot and influences the remaining choices. With five or more shades, the Photographs and Vivid colours methods may use a slot for a small contrasting detail. Compare results with the same crop, outline, count, locks and protection settings.

### Automatic detail protection

With five or more detected shades, Photographs considers coherent local lightness contrasts and Vivid colours looks for poorly represented saturated hue families. Alternatives must reduce the weighted detail error within a bounded overall and regional colour error. Existing coherent saturated accents are also guarded. The protection level in Vivid colours controls the trade-off; Off skips automatic detail protection in this method. This analysis does not detect faces, increase the material count, or override explicit priorities. It does not guarantee that a detail can be printed; use the priority colour picker if an important shade is missing.

### Priority colours

A lock next to a row keeps its source shade, filament and name. With the automatic colour source, **Apply colouring** reserves those rows within the selected colour count and optimises only the remaining source shades. To sample an important shade, select **Pick priority colour**, click the source swatch of a row to replace, then click the visible original image. The source shade is sampled from the displayed original preview. If the filament still matches the source and has no assigned catalogue entry, both swatches change; otherwise the assigned filament stays unchanged. The row is locked and the preview updates; **Apply colouring** runs the full constrained detection. Cancel with Esc or the same button. A locked manual colour is activated only by an explicit new reduction. If you request fewer colours than locked rows, unlock an unwanted row first. Project format 8 already stores locks. Priorities do not guarantee that every detail prints; assigning a priority takes a slot from other colours.

## Work with real filaments

1. At the top of settings, choose **Automatically**, **From manufacturers**, or **From my palette**, and set the colour count. The last option accepts your filament library, a named set or a saved colour palette. Manufacturer filters narrow the material and product-line choices, and material selections narrow the product-line choices again. An empty filter includes all available values.
2. Select **Apply colouring** to reduce the original image to the selected count without dithering. When a filament source offers fewer distinct shades, the app uses the available count.
3. To keep the current layout and manual recolouring, retain the current colour count or choose **Automatically** for the count, then leave the default **Keep existing regions and recolouring** enabled and select **Apply colouring**. Matching minimizes CIEDE2000 difference and assigns a distinct HEX to each material group. Expand a row to compare swatches, check ΔE₀₀, and choose an alternative. Lock any row you want to keep across recalculations. **Restore original palette** brings back the palette and manual edits from before adaptation. **Restore automatic colouring** resets the source, count, colour locks, and manual recolouring.
4. Open **Manage filaments and sets** to add filament, assemble a named set with checkboxes, or copy a set. When the library is filtered to a set, new filaments are also added to that set. Export a JSON backup to transfer the library. Import merges items and sets by ID. Save, apply, or remove colour presets separately in **Palettes**.
5. When you select a numeric count, the preview shows how many filaments the model uses against that setting.

The bundled catalog contains active PLA and PETG variants with a single reference HEX from Anycubic, Aurapol, Bambu Lab, Creality, ELEGOO, eSUN, Fiberlogy, Polymaker, Prusament, Snapmaker and SUNLU, plus Panchroma PLA. The app reads the bundled snapshot for offline use.

Maintainers can regenerate the bundled snapshot with `node tools/import-filaments.cjs`, or pass `--snapshot` followed by the official bulk JSON or JSON.gz file. Pass extra brand slugs to include their eligible PLA and PETG variants. The snapshot records the upstream version and data source. [Open Filament Database API](https://openfilamentdatabase.org/docs) · [CIEDE2000 reference](https://hajim.rochester.edu/ece/sites/gsharma/ciede2000/)

Set **Frame (mm)** and select **Frame colour** from the image palette in **Model dimensions**. Zero disables the frame. The frame fits within the model and rounds to the working grid. The preview shows its resulting width. Older projects with a custom frame or backing colour use the nearest shade in the palette. The 3MF names each part with a colour name and HEX value.

## Development and testing

The external K10 reference predates automatic detail protection (C3). For strict comparisons, use build 1.28.0 without active priorities. To compare the production detector with the external K10 reference, use `python -B tests/verify_k10.py <bundle-root>` in the project environment. Add `--prior` to check the earlier palette set. The verifier reads local fixtures and reports palette order, automatic counts, PNG hashes and decoded pixels. Use `--strict-png` to require byte-identical PNGs in the reference environment. Keep the bundle outside the repository. Use `--vivid` for the 60 Stage B configurations and the 12 default comparisons against Stage A.

| Path | Purpose |
| --- | --- |
| `app.py` | Local HTTP server and API |
| `conversion.py` | Shared conversion session for Windows and the browser |
| `palette.py` | Image loading, colour classification and region edits |
| `filaments.py`, `color_distance.py` | Filament assignment, CIEDE2000 and constrained image reduction |
| `web/data/filaments.json` | Bundled Open Filament Database subset |
| `project.py` | Versioned project file format and validation |
| `footprint.py`, `masks.py`, `web/corners.js`, `web/masks.js` | XY outlines, mask providers, radius controls and preview clipping |
| `geometry.py` | Contours, mesh validation and 3MF packaging |
| `index.html`, `web/` | Shared browser interface and browser worker |
| `tests/` | Unit tests and an end-to-end HTTP smoke test |

Run the unit tests from the project directory. The JavaScript syntax check uses Node.js.

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests
node --check web\client.js
node --check web\i18n.js
node --check web\browser-worker.js
node --check web\filament-ui.js
node --check web\filament-catalog.js
node --check web\crop.js
node --check web\corners.js
node --check web\masks.js
node --check web\releases.js
node --check web/updates.js
node --check offline.js
```

For an end-to-end test, start the server in one terminal.

```powershell
.\.venv\Scripts\python.exe -B app.py --port 8788 --no-browser
```

In another terminal, run the smoke test to generate and validate a 3MF from the built-in image.

```powershell
.\.venv\Scripts\python.exe -B tests\api_smoke.py --url http://127.0.0.1:8788/
```

Use `--smooth` to exercise contour smoothing. The optional `--image` and `--save` arguments let you test a local input and save the generated 3MF. For project guidelines, see [AGENTS.md](AGENTS.md).

## Roadmap

- **v1.1 · Image Editing & Geometry** — previous release.
- **v1.2 · User Interface & Workflow** — previous release.
- **v1.3 · Color Processing 2.0** — stable. K10 samples the artwork inside the model outline, honours priority colours and protects small details.

Custom SVG or PNG masks and additional frame options are ideas for future versions with no assigned release.

## License

The interface includes a local subset of [Lucide](https://lucide.dev/) 0.468.0 icons (ISC). [Copyright and licence](web/data/LUCIDE-LICENSE.txt).

Color2Mesh is available under the [MIT License](LICENSE).

The bundled Open Filament Database data is copyright © 2025 SimplyPrint ApS and the Open Filament Database contributors and is distributed under its MIT license. [Open Filament Database](https://github.com/SimplyPrint/open-filament-database) · [Original MIT notice](web/data/OFDB-LICENSE.txt)
