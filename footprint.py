"""Physical XY footprints. Coordinates are in mm, clockwise from the image top left."""
from __future__ import annotations

import math
import numpy as np
from messages import UserError

# Integer overlay coordinates, well below the 3MF writer's precision limit.
UNITS = 10_000_000
CHORD_ERROR = 0.001  # maximum arc deviation in millimetres


def checked_radii(values, width, height, linked):
    if (type(linked) is not bool or not isinstance(values, list) or len(values) != 4 or
            any(type(r) not in (int, float) or not 0 <= r < math.inf for r in values)):
        raise UserError("invalidRadii")
    if linked:
        return [min(values[0], min(width, height) / 2)] * 4
    # After a resize, scale the four radii together until every side fits.
    radii = [min(r, width, height) for r in values]
    for i, length in enumerate((width, height, width, height)):
        total = radii[i] + radii[(i+1) % 4]
        if total > length:
            radii = [r * (length / total) for r in radii]
    return radii


class RoundedRectangle:
    """One physical outline for clipping meshes, sampling colours and masking previews."""

    def __init__(self, width, height, radii, frame=0, frame_color=None):
        self.frame, self.frame_color = frame, frame_color
        self.width, self.height = width, height
        self.radii = radii

    def boundary(self):
        points = []
        for i, radius in enumerate(self.radii):
            right, bottom = i in (1, 2), i in (2, 3)
            cx = self.width - radius if right else radius
            cy = self.height - radius if bottom else radius
            # Include the 45 degree point and both tangencies, even at very small radii.
            segments = 1 if not radius else 2 * math.ceil(
                math.pi / (8 * math.acos(1 - min(.005, CHORD_ERROR / radius))))
            for j in range(segments+1):
                angle = (2 + i + j/segments) * math.pi/2
                point = (round((cx + radius*math.cos(angle))*UNITS),
                         round((cy + radius*math.sin(angle))*UNITS))
                if not points or point != points[-1]:
                    points.append(point)
        if points[0] == points[-1]:
            points.pop()
        return points

    def coverage(self, size, inset=(0, 0), antialias=False, border=0):
        """Evaluate pixel centres in image coordinates, optionally inside an inset frame."""
        w, h = size
        fx, fy = inset
        dx, dy = (self.width-2*fx)/w, (self.height-2*fy)/h
        result = np.full((h, w), 255, dtype=np.uint8)
        if border:
            x = fx+(np.arange(w)+.5)*dx
            y = fy+(np.arange(h)+.5)*dy
            result[:,np.minimum(x,self.width-x)<border] = 0
            result[np.minimum(y,self.height-y)<border,:] = 0
        for i, radius in enumerate(self.radii):
            rx, ry = radius-fx, radius-fy
            radius -= border
            if min(rx,ry,radius) <= 0:
                continue
            nx, ny = min(w, math.ceil(rx/dx)), min(h, math.ceil(ry/dy))
            x = np.maximum(0, rx-(np.arange(nx)+.5)*dx)
            y = np.maximum(0, ry-(np.arange(ny)+.5)*dy)
            corner = result[::(-1 if i >= 2 else 1), ::(-1 if i in (1, 2) else 1)][:ny, :nx]
            # Bound temporary memory even for a single corner spanning the entire grid.
            for start in range(0, ny, 128):
                strip = corner[start:start+128]
                d = np.hypot(y[start:start+128, None], x)
                if antialias:
                    alpha = np.clip(.5+(radius-d)/max(dx,dy), 0, 1)
                    part = np.rint(255*alpha).astype(np.uint8)
                else:
                    part = (d <= radius).astype(np.uint8)*255
                np.minimum(strip, part, out=strip)
        return result

    def area(self):
        return self.width*self.height - (1-math.pi/4)*sum(r*r for r in self.radii)


def footprint(settings, image=None):
    """Resolve the live outline from a validated project and its confirmed crop."""
    if settings.get("outlineType") == "alpha":
        from masks import image_mask
        return image_mask(image, settings)
    if settings.get("outlineType") == "rectangle":
        return None
    radii = settings.get("cornerRadii")
    if radii and any(radii):
        return RoundedRectangle(settings["width"], settings["height"], radii,
                                settings.get("frameWidth", 0), settings.get("frameColor"))
    return None
