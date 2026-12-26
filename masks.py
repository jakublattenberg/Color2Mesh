"""Planar masks in physical units. Image providers supply polygons, not mesh operations."""
from __future__ import annotations

import math
import numpy as np
from PIL import Image
import shapely
from scipy import ndimage as ndi

from footprint import UNITS
from messages import UserError

# All overlays share the integer lattice used by FootprintClip and the 3MF writer.
MAX_SIDE = 1400


def mask_settings(s, out, color):
    mode = s.get("outlineType")
    if mode not in ("rectangle", "rounded", "alpha"):
        raise UserError("invalidMask")
    out["outlineType"] = mode
    for key, default, low, high in [
        ("alphaThreshold", 128, 0, 255), ("outlineOffset", 0, -2000, 2000),
        ("outlineSmooth", 0, 0, 100), ("objectArea", 0, 0, 4_000_000)
    ]:
        value = s.get(key, default)
        if type(value) not in (float, int) or not low <= value <= high:
            raise UserError("invalidMask")
        if key == "alphaThreshold" and type(value) is not int:
            raise UserError("invalidMask")
        out[key] = value
    for key, default in [("preserveHoles", True), ("largestOnly", False)]:
        if type(s.get(key, default)) is not bool:
            raise UserError("invalidMask")
        out[key] = s.get(key, default)
    out["offsetColor"] = color(s.get("offsetColor", out["backColor"]))


def usable_alpha(image):
    if image is None or image.mode != "RGBA":
        return False
    low, high = image.getextrema()[3]
    return low < 255 and high > 0 and low < high


def polygons_only(geometry):
    """Remove zero-area contacts from grid overlays, including mixed collections."""
    for piece in shapely.get_parts(geometry):
        if piece.geom_type == "Polygon" and piece.area:
            yield piece
        elif piece.geom_type in ("MultiPolygon", "GeometryCollection"):
            yield from polygons_only(piece)


def clean(geometry):
    if geometry.is_empty:
        return shapely.Polygon()
    if not geometry.is_valid:
        geometry = shapely.make_valid(geometry)
    parts = list(polygons_only(geometry))
    if not parts:
        return shapely.Polygon()
    return shapely.set_precision(shapely.union_all(parts, grid_size=1), 1)


def trace(binary, width, height):
    """Trace pixel borders. Separate diagonally touching islands at their shared point."""
    from geometry import rings, polygons, bad_corners
    if np.count_nonzero(binary[:, 1:] != binary[:, :-1]) + np.count_nonzero(
            binary[1:] != binary[:-1]) > 1_000_000:
        raise UserError("meshComplex")
    bad = bad_corners(binary)
    if bad.any():
        i,j = np.nonzero(bad)
        binary = binary.repeat(3, axis=0).repeat(3, axis=1)
        binary[3*i[:, None]+[2,2,3,3],3*j[:, None]+[2,3,2,3]] = False
    h,w = binary.shape
    xs = np.rint(np.linspace(0, width*UNITS, w+1))
    ys = np.rint(np.linspace(0, height*UNITS, h+1))
    parts = []
    for outer, *holes in polygons(rings(binary[::-1])):
        coords = []
        for loop in [outer,*holes]:
            x,y = np.asarray(loop).T
            coords.append(np.column_stack([xs[x],ys[y]]))
        parts.append(shapely.Polygon(coords[0], coords[1:]))
    return clean(shapely.GeometryCollection(parts))


def offset(shape, mm):
    if not mm or shape.is_empty:
        return shape
    # Limit chord error in millimetres independently of the raster pitch.
    steps = max(4, math.ceil(math.pi / (4*math.acos(1-min(.01, .003/abs(mm))))))
    return clean(shape.buffer(mm*UNITS, quad_segs=steps))


def filter_parts(shape, settings):
    parts = [p for p in polygons_only(shape) if p.area >= settings["objectArea"]*UNITS**2]
    if not parts:
        raise UserError("emptyMask")
    if settings["largestOnly"]:
        return max(parts, key=lambda p:p.area)
    return shapely.union_all(parts, grid_size=1)


def image_mask(image, s):
    if not usable_alpha(image):
        raise UserError("alphaUnavailable")
    width, height = s["width"], s["height"]
    alpha = image.getchannel("A")
    alpha.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.BOX)
    threshold = max(1, s["alphaThreshold"])
    binary = np.asarray(alpha) >= threshold
    if not binary.any():
        raise UserError("emptyMask")
    original = trace(binary, width, height)
    motif = filter_parts(original, s)
    smoothing = s["outlineSmooth"]
    if smoothing:
        # Simplify at a physical scale and round the simplified edges. Limit the
        # radius to keep fine features on small originals and holes intact.
        distance = min(width, height) * smoothing / 20000
        motif = clean(motif.simplify(distance*UNITS, preserve_topology=True))
        motif = offset(offset(motif, distance), -distance)
    return PolygonMask(motif, s)


class PolygonMask:
    """Common mask interface. Planar coordinates use the model origin, Y up."""

    def __init__(self, motif, settings):
        self.width, self.height = settings["width"], settings["height"]
        self.frame = settings.get("frameWidth", 0)
        self.frame_color = settings.get("frameColor")
        self.regions = {}
        self.roles = {}
        self.offset = settings["outlineOffset"]
        self.threshold = max(1,settings["alphaThreshold"])
        motif = clean(motif)
        self.outer = offset(motif, self.offset)
        if self.outer.is_empty:
            raise UserError("emptyMask")
        self.bounds = self.outer.bounds
        x1,y1,x2,y2 = self.bounds
        self.size = ((x2-x1)/UNITS,(y2-y1)/UNITS)
        if max(self.size)>2000:
            raise UserError("outlineTooLarge")
        inner = offset(self.outer, -self.frame)
        if inner.is_empty:
            raise UserError("emptyMask")
        self.window = clean(shapely.intersection(inner, motif, grid_size=1))
        if self.window.is_empty:
            raise UserError("emptyMask")
        self.visible = self.window
        self.source = motif
        self.add('colourFrame', self.frame_color, shapely.difference(self.outer, inner, grid_size=1))
        self.add('colourOffset', settings["offsetColor"], shapely.difference(inner, motif, grid_size=1))
        if not settings["preserveHoles"]:
            filled = clean(shapely.union_all([shapely.Polygon(p.exterior) for p in polygons_only(self.outer)]))
            self.add('colourHoles', settings["backColor"], shapely.difference(filled, self.outer, grid_size=1))
            self.outer = filled
        self.regions = {color:clean(shape) for color,shape in self.regions.items()}
        for shape in [self.outer,self.window,*self.regions.values()]:
            shapely.prepare(shape)

    def reflect(self, settings):
        """Reflect the final XY layers around the crop, not their trimmed bounds."""
        from shapely.affinity import scale
        x=-1 if settings.get("flipX") else 1
        y=-1 if settings.get("flipY") else 1
        origin=(self.width*UNITS/2,self.height*UNITS/2)

        def reflected(part):
            result=shapely.set_precision(scale(part,xfact=x,yfact=y,origin=origin),1)
            shapely.prepare(result)
            return result

        self.source_bounds=self.bounds
        self.flip_x=x<0
        self.flip_y=y<0
        self.outer=reflected(self.outer)
        self.window=reflected(self.window)
        self.visible=self.window
        self.regions={colour:reflected(part) for colour,part in self.regions.items()}
        self.bounds=self.outer.bounds

    def mask_image(self, size):
        ratio=min(1,MAX_SIDE/max(size))
        size=tuple(max(1,round(n*ratio)) for n in size)
        return Image.fromarray(self.coverage(size))

    def add(self, role, color, shape):
        if shape.area:
            self.roles[role]=color
            self.regions[color] = shapely.union_all([self.regions.get(color),shape],grid_size=1)

    def area(self):
        return self.outer.area / UNITS**2

    def coverage(self, size, inset=(0,0), border=0):
        """Map physical image coordinates to the part containing actual artwork."""
        return self.raster(self.window, size, (0,0,self.width*UNITS,self.height*UNITS))

    def raster(self, geometry, size, bounds=None):
        w,h = size
        x1,y1,x2,y2 = self.bounds if bounds is None else bounds
        x = x1+(np.arange(w)+.5)*(x2-x1)/w
        y = y2-(np.arange(h)+.5)*(y2-y1)/h
        return shapely.contains_xy(geometry, x, y[:,None])

    def artwork(self, image):
        """Keep unassociated RGB. Extend nearest visible paint only as interpolation support."""
        scale=min(1,MAX_SIDE/max(image.size))
        size=tuple(max(1,round(n*scale)) for n in image.size)
        image=image.resize(size,Image.Resampling.NEAREST)
        pixels=np.asarray(image.convert("RGB"))
        valid=self.coverage(size) & (np.asarray(image.getchannel("A"))>=self.threshold)
        if not valid.any():
            raise UserError("emptyMask")
        if valid.all():
            return image.convert("RGB")
        nearest=ndi.distance_transform_edt(~valid,return_distances=False,return_indices=True)
        return Image.fromarray(pixels[tuple(nearest)])

    def render(self, image,overlay=False):
        """Render a clipped material raster with the same added polygons as the mesh."""
        w,h = image.size
        width,height = self.size
        scale = max(512,w,h)/max(width,height)
        size = (max(1,round(width*scale)),max(1,round(height*scale)))
        x1,y1,x2,y2 = self.bounds
        view = (x1/self.width/UNITS,1-y2/self.height/UNITS,
                x2/self.width/UNITS,1-y1/self.height/UNITS)
        # Always resolve half-pixel ties in the original direction.
        def mirror(raster):
            if getattr(self,"flip_x",False):
                raster=raster.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            if getattr(self,"flip_y",False):
                raster=raster.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            return raster

        left,bottom,right,top=getattr(self,"source_bounds",self.bounds)
        extent=(left/self.width/UNITS*w,(1-top/self.height/UNITS)*h,
                right/self.width/UNITS*w,(1-bottom/self.height/UNITS)*h)
        source = mirror(mirror(image).transform(size, Image.Transform.EXTENT, extent))
        preview = source.convert("RGBA")
        if overlay:
            preview.putalpha(Image.fromarray(np.where(self.raster(self.window,size),
                                   np.asarray(preview.getchannel("A")),0).astype(np.uint8)))
            return preview,view
        preview.putalpha(Image.fromarray(self.raster(self.outer,size)))
        for color,shape in self.regions.items():
            preview.paste(color,mask=Image.fromarray(self.raster(shape,size)))
        return preview, view
