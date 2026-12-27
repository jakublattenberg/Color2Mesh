# Color2Mesh v1.1 – Image Editing & Geometry

Turn an illustration or photo into a multicolour 3MF and choose the shape of the print. Start with **Sample image** to try cropping and rounded corners, or open a transparent PNG to trace the artwork itself.

## Image editing

- Crop freely or pick one of nine aspect ratios. Reopen the crop to recover any part of the original.
- Flip the confirmed selection horizontally, vertically or both ways. Painted pixels and recoloured regions follow the artwork. Independent corner radii stay with the model.
- Add a filament to the palette without reassigning the image pixels. Use it for painting, the backing, a frame or an outline offset. Unused colours do not create empty 3MF parts.

## Geometry

- Link all four corner radii or adjust each in millimetres. Use **Maximum** to make a circle from a square or a capsule from a rectangle.
- Use image transparency to define the outline. Adjust the alpha threshold, offset and smoothing. Preserve holes or fill them, remove small islands by area or keep only the largest object.
- Check the result in the preview and the exported PNG. The same outline trims the colour layers and backing in 3MF.

## Slicers and projects

The EasyPrint hand-off groups disconnected regions into one named part per used colour. It includes HEX colours, filament names and logical tool numbers. Check the spool mapping and sliced layers before printing. **Export 3MF** still creates a local assembly. Sending through Printables requires a connection and your confirmation.

Open **What’s New** for the English or Czech overview. The app works offline after the first online conversion and caching. Save your work as a `.c2m` project to keep the original image, crop, flips, outline, palette and edits. v1.1 reads formats 1–8 and writes format 8. Keep a copy of older projects for use with v1.0.

## Before printing

The transparency outline requires varying alpha in the selected image. White pixels in a JPEG are opaque. Smoothing and offsets can close small holes or join nearby parts. Check thin features against the nozzle and extrusion width. The 3MF contains geometry and materials. Choose the printer and print profile in your slicer.

[User guide](README.md) · [Český návod](README.cs.md) · [Changelog](CHANGELOG.md)
