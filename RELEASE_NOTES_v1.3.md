# Color2Mesh v1.3 – Color Processing 2.0

Turn a photo, illustration or logo into a multicolour 3MF and choose which details get a place in your filament palette. Try the built-in portrait to see how colour selection follows a transparent silhouette.

[Open Color2Mesh](https://jakublattenberg.github.io/Color2Mesh/) · [English guide](README.md) · [Český návod](README.cs.md)

## Choose colours for your artwork

The new K10 engine selects shades from the image. Start with **Balanced** for mixed artwork, **Flat artwork** for logos and illustrations, **Photographs** for tonal fidelity, or **Vivid colours** for small, connected accents.

- **Fine-tune small accents.** In Vivid colours, adjust protection and suppress isolated colour noise. Click **Apply colouring** when you are ready. Projects remember both pending and applied settings.
- **Reserve important shades.** Pick a priority colour directly from the original or lock an existing row. K10 keeps the locked shades and their filament assignments, then optimises the remaining slots within your colour limit.
- **Protect details automatically.** With five or more colours, Photographs checks small areas of tonal contrast and Vivid colours looks for missing saturated hues. Both check local and overall fidelity before replacing a shade.
- **Sample the visible artwork.** Detection respects the confirmed crop, rounded corners, transparency threshold, gaps and holes in the model outline.

## Keep your work as you reshape the model

Changing dimensions, radii or outline settings preserves palette order, unused shades, filament assignments, manual edits and backing, frame and offset colours. To sample the new outline, choose **Automatic** as the colour source and click **Apply colouring**. Confirming an interactive crop still follows the existing crop workflow.

## Compatibility

- Open existing `.c2m` projects in formats 1–8. Saving uses format 8. Opening a project restores its saved palette. Running detection again can produce different shades, especially for masked artwork, locked colours and fine details.
- Small accent protection can trade some overall colour fidelity for local detail. Preview the result at your intended print size.
- The local app and static web app share the same engine. Let the web app finish loading its resources before working offline.

**Internal build 1.30.0**
