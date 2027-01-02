# Changelog

## 1.30.0 · Public version v1.3 — Color Processing 2.0

- Mark v1.3 as stable in the application, local server and bilingual What’s New overview. Update the offline cache to `color2mesh-1.30.0`. See [GitHub release notes](RELEASE_NOTES_v1.3.md).
- K10 offers four detection methods, adjustable small accent protection and isolated noise suppression in Vivid colours, priority sampling, locked palette optimisation and automatic detail protection.
- Detection respects the confirmed crop and model outline. Geometry changes preserve the palette, filament assignments and manual edits. Project format 8 continues to read formats 1–8.

## 1.29.2 · v1.3-dev — Keep the palette when reshaping the model

- Fixed automatic palette replacement during preview updates. Changes to dimensions, corners and transparency outlines now retain every palette row in order, including unused colours, priority locks, filament assignments, manual edits and backing, frame and offset colours.
- Updated Czech and English guidance for detecting colours within the current outline with **Apply colouring**. Confirmed interactive crops retain their existing behaviour.

## 1.29.1 · v1.3-dev — Transparent sample portrait

- Load the built-in portrait PNG with its transparency outline in both the Windows and browser versions. Cache the sample for offline use and preserve the original image in saved projects.

## 1.29.0 · v1.3-dev — Color Processing 2.0 · Stage C3

- Automatically consider locally contrasting coherent details in Photographs and missing saturated hue families in Vivid colours when at least five shades are selected, with bounded global and tile-level perceptual error. Preserve already represented small saturated accents, the requested colour budget, explicit priority rows and existing project format. Vivid accent protection Off retains Stage C2 selection.

## 1.28.0 · v1.3-dev — Color Processing 2.0 · Stage C2

- Reserve locked source shades and filament targets within automatic palette detection. Optimise the remaining slots against fixed Lab anchors using deterministic residual reduction, with method-specific weights and refinement. Keep unchanged K10 when no priorities are supplied.
- Add in-palette locks and a local original-preview colour picker. Keep source and filament assignments distinct, project format 8 and manual geometry-only rows.
- Add priority API validation, masked and exact-colour regression tests, bilingual guide and What’s New updates.

## 1.27.0 · v1.3-dev — Color Processing 2.0 · Stage C1

- Use K10 for adaptive automatic colour detection within rounded and transparency-based outlines. Build the histogram from confirmed artwork pixels, and compute spatial weights only for adjacent valid pixel pairs. Ignore outline edges and holes when evaluating colour contrast.
- Preserve the exact-colour shortcut, the legacy Auto count decision, project format 8, existing geometry and exports. Vivid controls now work inside outlines.
- Update both guides, the localised outline hint, What’s New and offline build; add targeted mask-aware regression coverage.

## 1.26.0 · v1.3-dev — Color Processing 2.0 · Stage B

- Add four small accent protection levels and an independent noise guard to Vivid colours. Reset restores Normal (8) and guard on. Only an explicit Apply colouring commits the changes.
- Validate optional detectionOptions in the shared palette API and project view. Store pending and applied choices separately so a preview refresh, crop or project load cannot apply pending changes. Retain format 8 and the saved palette, locks and manual history.
- Add a read-only `--vivid` check for the 60 parameter references and a comparison with the Stage A defaults.

## 1.25.0 · v1.3-dev — Color Processing 2.0 · Stage A

- Integrate the K10 detector in the shared Python core for automatic colour selection. Reuse a single histogram for Auto and shade selection. Keep the v1.2 masked path for rounded and alpha outlines and preserve exact colours within the limit.
- Use three deterministic Lab clustering starts and source RGB representatives. Refine photo shades with CIEDE2000 and weight coherent rare accents in Vivid. Keep pixel assignment, cleanup, geometry, material matching and project format 8 unchanged.
- Update the four bilingual method hints, outline guidance, What’s New and offline build. Add focused regression tests and an opt-in comparison against external reference palettes and PNGs.

## 1.24.0 · Public version v1.2 — User Interface & Workflow

- Mark v1.2 as stable in the application, local server and bilingual What’s New overview. Update the offline cache to `color2mesh-1.24.0`. See [GitHub release notes](RELEASE_NOTES_v1.2.md).
- Bring together the compact toolbar, preview tools, collapsible settings, saved palettes, filament swatches and web update prompts. Continue reading project formats 1–8 and writing format 8.
- Align both guides with the preview toolbar and slicer controls. The development entries below retain their original build labels.

## 1.23.0 · v1.2-dev — Focus mode and web updates

- Hide desktop settings from the preview toolbar and restore them on demand or on validation errors. Remember the layout locally.
- Include conversion style in the print summary. Distinguish backing, transparent hole fill and frame usage, including frames on alpha outlines.
- Stage complete static builds with the service worker. Check at startup, on return and on reconnect. Prompt before reloading work in progress and isolate the assets of open tabs.
- Reuse versioned runtime downloads across upgrades. Keep an existing offline build on failed installation.

## 1.22.7 · v1.2-dev — What’s New

- Keep bug fixes in the technical changelog and reserve the in-app overview for features and workflow improvements.

## 1.22.6 · v1.2-dev — Preview zoom

- Keep the top and left edges of a zoomed image reachable when scrolling the preview.

## 1.22.5 · v1.2-dev — Colour palette

- Move the saved palette selector and its actions below Add colour. Show the matching palette name with the swatches in the collapsed heading.
- Reopen Colour palette for users who previously kept Saved palettes open.

## 1.22.4 · v1.2-dev — Compact mobile toolbar

- Keep all seven file, project and export actions in one row of icons on small screens. Preserve translated button names and the labelled file picker in the empty preview.

## 1.22.3 · v1.2-dev — Image tools

- Move crop and both flip buttons next to the recolouring brush in the preview toolbar.

## 1.22.2 · v1.2-dev — Empty preview

- Centre the image drop prompt and file picker together in the empty preview.

## 1.22.1 · v1.2-dev — Preview scrolling

- Fit the image into the space left by the tools and model details. In short windows, use page scrolling for the model details and keep the settings panel independently scrollable.
- Let the preview stage resize with the canvas so that Fit removes scrollbars after zooming or resizing the window.

## 1.22.0 · v1.2-dev — User Interface & Workflow · Stage 2

- Group file, image and export actions in the toolbar. Keep processing status, material use and print warnings with the preview.
- Organise model settings into seven keyboard-accessible sections with live summaries. Remember open sections in local browser preferences.
- Move the existing recolouring modes, undo, reset and refresh controls next to the preview. Generate quick colour choices from the target filament selector.
- Adapt the toolbars and scrolling for smaller windows. Cache the new settings script for offline use.

## 1.21.0 · v1.2-dev — User Interface & Workflow · Stage 1

- Bundle a local subset of Lucide SVGs (ISC) in the page for image and project actions, preview controls, palette and filament tools, export and settings headings. Cache the licence with the app.
- Keep translated and changing labels separate from icons, including zoom, theme switching and filament editing. Add localised names to compact controls.
- Align buttons, spacing, active states and keyboard focus across both themes. Adjust action groups for narrow viewports. Update the bilingual What’s New panel.

## 1.20.0 · Public version v1.1 — Image Editing & Geometry

- Mark v1.1 as stable in the application, the local server and the bilingual What’s New dialog. Refresh the offline cache. See [GitHub release notes](RELEASE_NOTES_v1.1.md).
- Finalise crop, horizontal and vertical flips, corner radii, alpha outlines, manual palette rows and the colour-grouped EasyPrint hand-off. Continue writing project format 8 and reading formats 1–8.
- Remove the internal build number from the slicer dialog. When the browser reports it is offline, explain local export and disable sending until connectivity returns. Handle a delayed dialog close during app shutdown.
- Keep the implementation history below. The earlier development labels describe the status of each build at the time.

## 1.19.1 · Public version v1.1 (in development)

- Use a conventional crop icon alongside the two flip buttons, with matching outlines and localised tooltips.

## 1.19.0 · Public version v1.1 (in development)

- Flip the confirmed crop horizontally and vertically. Keep the original file, palette, edit history and model-space corner radii. Reflect the alpha outline and its cut-outs with the artwork.
- Add material-only rows for painting and geometry without reclassifying the image. Keep the detection count independent, lock a shade for the next reduction, protect referenced colours and show material roles.
- Save orientation, manual rows and colour counts in project format 8. Continue reading versions 1–7. Refresh the offline application cache.

## 1.18.2 · Public version v1.1 (in development)

- Simplify the EasyPrint dialog after successful import testing. Remove the separate EasyPrint download and the colour warning. Keep standard local export and the download fallback after a failed transfer.

## 1.18.1 · Public version v1.1 (in development)

- Add an EasyPrint hand-off and local download with one build object, per-triangle base materials and named PrusaSlicer volumes. Map one logical extruder to each used target colour and include both HEX colour lists.
- Preserve the standard local 3MF assembly, thumbnail, orientation, physical interfaces and layer depths. Retain the generic transfer filename and title.
- Add a 95-shell regression fixture. Verify names, assignments, face ranges and contour geometry. Document the web import limitations and the desktop project fallback.

## 1.18.0 · Public version v1.1 (in development)

- Add a model outline selector and an image transparency provider. Preserve the source alpha through crops, settings, preview and 3MF export.
- Trace independent objects, holes, smoothing, offsets, frame and material surfaces in XY. Show the final dimensions and validate the print envelope before export.
- Save outline settings in project format 7, read earlier projects and include the new modules in the offline cache.

## 1.17.0 · Public version v1.1 (in development)

- Add linked and independent corner radii in millimetres with live preview, dimension limits, maximum and reset in both languages.
- Apply the outline after cropping. Sample visible colours for automatic palettes and filament adaptation, preserve manual assignments and export transparent PNG corners.
- Clip the coloured meshes, frame and backing to a common XY profile. Approximate arcs to within 0.001 mm independently of the raster grid. Keep the original rectangular export at zero.
- Store radii and linking in project format 6. Older projects open with zero radii. Include the outline modules in the offline cache.

## 1.16.1 · Public version v1.1 (in development)

- Expand the bilingual v1.0 feature overview in What’s New and organise it by task.

## 1.16.0 · Public version v1.1 (in development)

- Add non-destructive rectangular cropping with free selection, nine fixed ratios, touch, mouse and keyboard controls, reset and cancellation. Rebuild detection, filament adaptation, preview and exports from the selected source pixels.
- Store the original and the confirmed crop in project format 5. Continue opening earlier projects. Preserve user palettes, filament assignments and print settings, with an explicit warning about coordinate-based paint edits.
- Add bilingual offline release notes with a local unread indicator. The public history lives in `web/releases.js`.

## 1.15.4 · Public version v1.0

- Show a tip next to the 3MF export controls about using the Arachne perimeter generator for thin lines.

## 1.15.3 · Public version v1.0

- Explain how to assign filament colours to individual parts after opening a model in EasyPrint.

## 1.15.2 · Public version v1.0

- Offer the official EasyPrint form and a local download of the generated 3MF after a transfer failure. Show the build number in the slicer dialog.

## 1.15.1 · Public version v1.0

- Accept Printables import links with a transfer folder and distinguish unusable links from upload failures.

## 1.15.0 · Public version v1.0

- Open a 3MF in EasyPrint or desktop PrusaSlicer after an explicit transfer to Printables. Omit the source filename during transfer and keep local downloads available offline.

## 1.14.5 · Public version v1.0

- Keep image details, PNG download and 3MF export reachable in short windows and on phones in landscape.

## 1.14.4 · Public version v1.0

- Added the Printables ownership meta tag to the static HTML entry point.

## 1.14.3 · Public version v1.0

- Start in English on first use and remember the language selected by the user.

## 1.14.2 · Public version v1.0

- Calculate the automatic minimum island area at startup using the selected nozzle diameter.

## 1.14.1 · Public version v1.0

- Updated the header version label and added the author credit to the footer.

## 1.14.0 · Public version 1

- Set the longest side of newly loaded images to 200 mm and the initial thickness and colour depth to 1 mm and 0.6 mm.
- Enabled region-preserving filament matching by default and simplified the Palettes panel.
- Aligned controls, improved keyboard and screen-reader feedback, and tightened the web content policy for the GitHub Pages release.

## 1.13.2 · Public version 1

- Added spacing between the colour detection selector and its help text.

## 1.13.1 · Public version 1

- Fixed a false nozzle-resolution warning caused by rounding the automatic pixel grid to whole cells.

## 1.13.0 · Public version 1

- Added Balanced, Flat artwork, Photographs and Vivid colours as selectable detection methods. Projects remember the selected method.

## 1.12.2 · Public version 1

- Improved photographic colour reduction so smaller saturated areas can retain distinct colours alongside larger muted areas.

## 1.12.1 · Public version 1

- Detects dominant near-flat colours by pixel frequency and Lab distance, preserving the seven distinct shades in the JPEG example.

## 1.12.0 · Public version 1

- Unified colour reduction and filament matching under one colour count and one action.
- Limited the frame colour to the active palette and mapped older custom frame colours to the nearest palette entry.
- Updated the built-in mountain illustration.

## 1.11.2 · Public version 1

- Replaced the built-in example with the supplied geometric mountain illustration.

## 1.11.1 · Public version 1

- Switched the app logo, favicon, offline cache and Windows icon source to the supplied PNG.

## 1.11.0 · Public version 1

- Applied the supplied turquoise and orange Color2Mesh logo and colours.
- Added a configurable frame within the model dimensions, a live filament budget and a detection action that uses the limit.
- Displayed how many shades filament matching changed, and named 3MF parts with the colour and exact HEX value.
- Added Panchroma PLA and PETG entries for the eleven existing manufacturers.

## 1.10.2 · Public version 1

- Added the Color2Mesh logo and displayed version 1 in the app.
- Updated the browser image library to the verified Pyodide build of Pillow 13.0.0.
- Hardened local request validation, archive and image input handling, static resource policy, and 3MF metadata output.
- Kept export controls reachable when the fixed preview column fills the viewport.

## 1.10.1

- Expanded the bundled PLA catalog with Anycubic, ELEGOO, Snapmaker, Creality, SUNLU, Polymaker, eSUN and Fiberlogy.

## 1.10.0

- Moved the colour source and count to the top of settings. Detection can use the image, available manufacturer filaments, a saved colour palette, or a personal filament set.
- Manufacturer choices limit the materials shown, and both filters narrow the product-line list.
- Added a reset action for automatic colouring and a dedicated dialog to create, copy, and edit filament sets and manage the library.

## 1.9.2

- The product-line filter shows the lines available from the selected manufacturers.

## 1.9.1

- Built-in palettes can be removed from the local list of presets without replacing the active palette.
- Filament matching explains when the current selection cannot supply enough distinct colors to preserve all regions.
- Image adaptation can use fewer distinct colors when the selected set is smaller than the requested palette. The shared color count and the preview reflect the result.

## 1.9.0

- Moved saved color palettes, filament matching and the library into a dedicated settings section. Saved color palettes can be deleted.
- Kept the preview visible while scrolling through settings on desktop and mobile.
- Unified the color count for detection and filament adaptation. Matching uses the current detected palette.
- Restricted backing colors to the current palette. Older project files with a custom backing use the nearest palette color.
- Made filament set membership visible and editable with checkboxes. Sets can be copied, and adding a filament while viewing a set also adds it to that set.
- The app uses the bundled catalog. Only maintainers can update the snapshot with the import tool.

## 1.8.0

- Added a bundled MIT-licensed PLA catalog for Prusament, Bambu Lab and Aurapol, with optional online updates.
- Added CIEDE2000 matching that preserves existing regions, plus image adaptation with a chosen set of 2–9 filament colors.
- Added manufacturer, material and product-line filters, individual locks, manual assignments and five nearest alternatives.
- Added browser-local filament libraries and named sets, with JSON import and export.
- Project files preserve filament assignments, locks and the original palette. The 3MF preview warns when a separate backing pushes the model above the configured filament limit.
- The static edition can reopen offline after a successful online conversion in a browser that supports offline storage.

## 1.7.1

- Single-pixel edits appear immediately in the working grid. Refresh manually to apply the batch before exporting PNG or 3MF.

## 1.7.0

- Added single-pixel recolouring with a visible editing grid and zoom shortcut.
- Added Geometric and Detailed conversion styles alongside the standard conversion.
- The default pixel-size setting follows the nozzle diameter, with a manual override.

## 1.6.0

- Added highlighted multi-region selection and assignment to one filament as a single undoable edit.
- Project files preserve applied merges. Projects saved by version 1.5 still open.

## 1.5.0

- Added self-contained `.c2m` projects with the original image, palette, settings and manual recolouring history.

## 1.4.0

- Added Czech and English interface languages, including preview and export statuses and validation messages. Switching languages preserves the current work.
- Prepared direct GitHub Pages publishing from the root of `main`, with a shared HTML entry point for the browser and Windows editions.

## 1.3.0

- Added a browser-only edition for GitHub Pages using the same conversion engine as the Windows launcher.
- Added a manual Pages deployment workflow and build-time support for the Printables ownership meta tag.
- Added an English README, retained the Czech documentation and expanded Git ignore rules for private inputs and local artifacts.

## 1.2.0

- Added click-to-recolour editing for one connected region or all regions of the selected colour, with undo and reset.
- Added Fine, Balanced and Simplified detail presets for pixel size and small-island cleanup.
- Manual edits are reapplied during preview updates when the stored point still matches the expected filament. Skipped edits are reported in the interface.

## 1.1.0

- Added optional contour smoothing for shared two-colour boundaries in the preview and exported 3MF. Smoothing is off by default.

## 1.0.0

- Established the initial Windows workflow for local image-to-3MF conversion, automatic palettes, filament assignment, PNG previews and validated multi-material geometry.
- Fixed a browser error when the preview was removed during application shutdown.
