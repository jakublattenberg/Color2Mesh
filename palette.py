"""Colour quantization and print-oriented region cleanup."""
from __future__ import annotations
import io, re, math
from functools import cached_property
import numpy as np
from messages import UserError
from footprint import checked_radii, footprint
from PIL import Image, ImageFilter, ImageOps
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from geometry import BEVEL_GRID_SCALE, bad_corners, bevel_corners, resolve_corners
from color_distance import ciede2000

HEX=re.compile(r'^#[a-fA-F0-9]{6}$')
MAX_PIXELS=40_000_000
IMAGE_FORMATS = ("PNG", "JPEG", "WEBP", "BMP", "TIFF")
DETECTION_MODES = ("balanced", "graphic", "photo", "vivid")
DEFAULT_RARE_STRENGTH = 8


def checked_detection_options(options):
    """Normalise the only two controls supported by Vivid. Reject coerced JSON types."""
    if not isinstance(options, dict) or options.keys() - {"rareStrength", "noiseGuard"}:
        raise UserError("invalidDetectionOptions")
    strength = options.get("rareStrength", DEFAULT_RARE_STRENGTH)
    guard = options.get("noiseGuard", True)
    if type(strength) is not int or strength not in (0, 4, 8, 12) or type(guard) is not bool:
        raise UserError("invalidDetectionOptions")
    return {"rareStrength": strength, "noiseGuard": guard}

Image.MAX_IMAGE_PIXELS=MAX_PIXELS
def valid_color(x):
    if not isinstance(x,str) or not HEX.fullmatch(x):raise UserError("invalidColor")
    return x.upper()
def rgb_tuple(x):return tuple(bytes.fromhex(valid_color(x)[1:]))
def hex_color(x):return '#'+''.join(f'{int(v):02X}' for v in x)
def lab(a):
    a=np.asarray(a,dtype=np.float32)/255
    a=np.where(a>.04045,((a+.055)/1.055)**2.4,a/12.92)
    xyz=a@np.array([[.4124564,.2126729,.0193339],[.3575761,.7151522,.1191920],[.1804375,.0721750,.9503041]],np.float32)
    xyz/=np.array([.95047,1.,1.08883],np.float32)
    f=np.where(xyz>.008856,np.cbrt(xyz),7.787*xyz+16/116)
    return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],axis=-1)
def load_image(raw,background="#FFFFFF",*,keep_alpha=False):
    with Image.open(io.BytesIO(raw), formats=IMAGE_FORMATS) as im:
        if im.width*im.height>MAX_PIXELS:raise UserError("imageTooLarge")
        im=ImageOps.exif_transpose(im)
        if 'A' in im.getbands() or 'transparency' in im.info:
            rgba=im.convert('RGBA')
            return rgba if keep_alpha else flatten_image(rgba,background)
        return im.convert('RGB')
def flatten_image(im,background="#FFFFFF"):
    bg=Image.new('RGBA',im.size,rgb_tuple(background)+(255,))
    return Image.alpha_composite(bg,im).convert('RGB')

def png_bytes(image):
    buf=io.BytesIO();image.save(buf,format="PNG",optimize=True);return buf.getvalue()
def original_preview(im):
    x=im.copy();x.thumbnail((900,900),Image.Resampling.LANCZOS);return png_bytes(x)

class _Histogram:
    """One Lab histogram shared by the v1.2 count decision and K10 shade selection."""

    def __init__(self, sample, *, spatial, visible=None):
        pixels = np.asarray(sample, dtype=np.uint32)
        packed = (pixels[:, :, 0] << 16) | (pixels[:, :, 1] << 8) | pixels[:, :, 2]
        # An entirely visible outline follows the identical unmasked path.
        self.visible = None if visible is None or visible.all() else visible
        if self.visible is not None:
            packed_visible = packed[self.visible]
        else:
            packed_visible = packed
        if spatial:
            values, inverse, frequency = np.unique(packed_visible, return_inverse=True, return_counts=True)
            if self.visible is None:
                self.inverse = inverse.reshape(packed.shape)
            else:
                # The placeholder outside the mask never participates in weights.
                self.inverse = np.zeros(packed.shape, dtype=inverse.dtype)
                self.inverse[self.visible] = inverse.ravel()
        else:
            values, frequency = np.unique(packed_visible.ravel(), return_counts=True)
        self.rgb = np.column_stack((values >> 16, (values >> 8) & 255, values & 255))
        self.frequency = frequency
        self.perceptual = lab(self.rgb)
        cells = np.rint(self.perceptual / 6).astype(np.int32)
        cells -= cells.min(axis=0)
        cell_ids = np.ravel_multi_index(cells.T, tuple(cells.max(axis=0) + 1))
        _, self.bins = np.unique(cell_ids, return_inverse=True)
        self.weights = np.bincount(self.bins, weights=frequency)
        self.centres = np.column_stack([
            np.bincount(self.bins, weights=channel * frequency) / self.weights
            for channel in self.perceptual.T
        ])
        self.tree = cKDTree(self.centres)
        self.neighbours = self.tree.query_ball_point(self.centres, r=10)

    def representatives(self):
        # Actual source RGB nearest each bin centre, breaking ties in packed RGB order.
        delta = np.sum((self.perceptual - self.centres[self.bins]) ** 2, axis=1)
        order = np.lexsort((np.arange(len(delta)), delta, self.bins))
        _, first = np.unique(self.bins[order], return_index=True)
        return self.rgb[order[first]]

    def spatial_weights(self):
        """Four-neighbour coherence and peak contrast on the intact sampled grid."""
        grid = self.perceptual[self.inverse]
        contrast = np.zeros(self.inverse.shape, np.float32)
        coherent = np.zeros(self.inverse.shape, bool)
        for axis in (0, 1):
            distance = np.linalg.norm(np.diff(grid, axis=axis), axis=-1)
            views = [(side, slice(None)) if axis == 0 else (slice(None), side)
                     for side in (slice(None, -1), slice(1, None))]
            similar = distance <= 12
            if self.visible is not None:
                # Only true four-neighbours inside the artwork count. Polygon
                # borders, holes and gaps are not artificial colour edges.
                valid_pair = self.visible[views[0]] & self.visible[views[1]]
                distance[~valid_pair] = 0
                similar &= valid_pair
            for view in views:
                np.maximum(contrast[view], distance, out=contrast[view])
                coherent[view] |= similar

        # Aggregate over radius-10 neighbourhoods so a fringe of a common shade
        # does not qualify as a rare accent on its own.
        edge = np.clip((contrast - 10) / 40, 0, 1) * coherent
        if self.visible is not None:
            pixel_bins = self.bins[self.inverse[self.visible]]
            coherent = coherent[self.visible]
            edge = edge[self.visible]
        else:
            pixel_bins = self.bins[self.inverse].ravel()
        groups = np.repeat(np.arange(len(self.weights)), [len(g) for g in self.neighbours])
        nearby = np.concatenate(self.neighbours)

        def totals(mass):
            return np.bincount(groups, weights=mass[nearby], minlength=len(self.weights))

        support = totals(self.weights)
        coherence = totals(np.bincount(pixel_bins, weights=coherent.ravel())) / support
        edges = totals(np.bincount(pixel_bins, weights=edge.ravel())) / support
        total = self.weights.sum()
        gate = (support >= max(2, total * .00025)) & (coherence >= .5)
        rare = np.clip(1 - support / (.025 * total), 0, 1) * np.sqrt(edges) * coherence * gate
        guard = np.where((support < .01 * total) & (coherence < .25), .1, 1.)
        return guard, rare


def _legacy_palette(histogram, count, mode):
    """Original reduction for determining the automatic colour count."""
    rgb, frequency, bins = histogram.rgb, histogram.frequency, histogram.bins
    perceptual, weights = histogram.perceptual, histogram.weights
    centres, neighbours = histogram.centres, histogram.neighbours
    graphic = mode == "graphic"
    if mode in ("balanced", "graphic"):
        flat = flat_palette(rgb, frequency, bins, weights.copy(), neighbours, count if graphic else None,
                            graphic=graphic)
        if flat and (count is None or count >= len(flat)):
            return flat
    chroma_weight = {"balanced": 1.5, "vivid": 3.0}.get(mode, 0.0)
    return photo_palette(rgb, perceptual, bins, weights, centres, neighbours, count, chroma_weight)

def flat_palette(rgb, frequency, bins, weights, neighbours, count, *, graphic, support_scale=1):
    """Find dominant groups of nearly flat colours, including in compressed artwork."""
    pixel_count = frequency.sum()
    palette = []
    claimed = np.zeros(len(weights), dtype=bool)
    minimum_support = max(1, pixel_count * (.005 if graphic else .0025) * support_scale)
    for index in range((count or 9) if graphic else 10):
        support = np.array([weights[group].sum() if weight else 0
                            for group, weight in zip(neighbours, weights)])
        peak = int(support.argmax())
        if support[peak] < minimum_support:
            break
        if index == 9:
            return []
        group = np.asarray(neighbours[peak])
        group = group[~claimed[group]]
        candidates = np.flatnonzero(np.isin(bins, group))
        palette.append(hex_color(rgb[candidates[frequency[candidates].argmax()]]))
        weights[group] = 0
        claimed[group] = True
    if graphic or weights.sum() <= pixel_count * .02:
        return palette
    return []

def photo_palette(rgb, perceptual, bins, weights, centres, neighbours, count, chroma_weight):
    """Choose representative source shades by their reduction in perceptual error."""
    candidates = np.repeat(np.arange(len(centres)), [len(group) for group in neighbours])
    nearby = np.concatenate(neighbours)
    local_errors = np.sum((centres[candidates] - centres[nearby]) ** 2, axis=1)
    # Give smaller chromatic regions a chance against large, muted areas.
    chroma = np.linalg.norm(centres[:, 1:], axis=1)
    importance = weights * (1 + chroma_weight * np.minimum(chroma / 40, 2) ** 2)
    support = np.bincount(candidates, weights=weights[nearby])
    minimum_support = min(support.max(), max(1, weights.sum() * .001))
    # Cap the error so extreme pixels cannot outrank coherent areas on distance alone.
    residual = np.full(len(centres), 27.0 ** 2)
    palette = []
    for _ in range(count or 9):
        improvement = np.maximum(0, residual[nearby] - local_errors)
        score = np.bincount(candidates, weights=importance[nearby] * improvement)
        score[support < minimum_support] = 0
        if count is None:
            score[residual < 10 ** 2] = 0
        selected = int(score.argmax())
        if not score[selected]:
            break
        members = np.flatnonzero(bins == selected)
        error = np.sum((perceptual[members] - centres[selected]) ** 2, axis=1)
        palette.append(hex_color(rgb[members[error.argmin()]]))
        residual = np.minimum(residual, np.sum((centres - centres[selected]) ** 2, axis=1))
    return palette

def _distances(points, centres):
    return np.sum((points[:, None] - centres[None]) ** 2, axis=-1)


def _cluster(centres, representatives, weights, count):
    """K10: three seeded starts, measured after snapping to distinct source shades."""
    k = min(count, len(centres))
    if k == 1:
        mean = np.average(centres, axis=0, weights=weights)
        return [int(np.argmin(np.sum((representatives - mean) ** 2, axis=1)))]

    rng = np.random.default_rng(70500 + count)
    best, best_loss = None, np.inf
    for restart in range(3):
        first = int(weights.argmax() if restart == 0 else rng.choice(len(centres), p=weights / weights.sum()))
        seeds = [first]
        distance = np.sum((centres - centres[first]) ** 2, axis=1)
        while len(seeds) < k:
            score = weights * distance
            score[seeds] = 0
            if score.sum() > 0:
                index = int(rng.choice(len(centres), p=score / score.sum()))
            else:
                index = next(j for j in range(len(centres)) if j not in seeds)
            seeds.append(index)
            distance = np.minimum(distance, np.sum((centres - centres[index]) ** 2, axis=1))

        means = centres[seeds]
        for _ in range(25):
            distances = _distances(centres, means)
            labels = distances.argmin(axis=1)
            updated = means.copy()
            for j in range(k):
                mask = labels == j
                if mask.any():
                    updated[j] = np.average(centres[mask], axis=0, weights=weights[mask])
                else:
                    updated[j] = centres[(weights * distances.min(axis=1)).argmax()]
            if np.allclose(updated, means, atol=.02, rtol=0):
                means = updated
                break
            means = updated

        assignment = _distances(centres, means).argmin(axis=1)
        selected = []
        for j in range(k):
            delta = np.sum((representatives - means[j]) ** 2, axis=1)
            delta[selected] = np.inf
            members = np.flatnonzero((assignment == j) & np.isfinite(delta))
            selected.append(int(members[delta[members].argmin()] if len(members) else delta.argmin()))
        loss = np.sum(weights * _distances(centres, representatives[selected]).min(axis=1))
        if loss < best_loss:
            best, best_loss = selected, loss
    return best


def _refine_photo(centres, representatives, weights, selected, allowed):
    """Keep Lab assignments, accepting only improvements in weighted CIEDE2000."""
    def objective(indices):
        labels = _distances(centres, representatives[indices]).argmin(axis=1)
        error = ciede2000(centres, representatives[np.array(indices)[labels]])
        return np.sum(weights * error), labels

    loss, labels = objective(selected)
    for _ in range(2):
        changed = False
        for j in range(len(selected)):
            mask = labels == j
            members = np.flatnonzero(mask)
            if not len(members):
                continue
            centre = np.average(centres[mask], axis=0, weights=weights[mask])
            near = members[np.argsort(np.sum((representatives[members] - centre) ** 2, axis=1))[:8]]
            dominant = members[np.argsort(-weights[members])[:4]]
            pool = dict.fromkeys([selected[j], *near.tolist(), *dominant.tolist()])
            candidates = [i for i in pool if allowed[i] and (i == selected[j] or i not in selected)]
            errors = ciede2000(centres[mask, None], representatives[candidates][None])
            for rank in np.argsort(np.sum(weights[mask, None] * errors, axis=0))[:3]:
                trial = selected.copy()
                trial[j] = candidates[rank]
                if trial == selected:
                    continue
                new_loss, assignment = objective(trial)
                if new_loss < loss - 1e-8:
                    selected, labels, loss = trial, assignment, new_loss
                    changed = True
                    break
        if not changed:
            break
    return selected


def _artwork_palette(histogram, shades, allowed):
    """Choose the most frequent allowed source RGB in each region of Lab space."""
    distance = _distances(histogram.perceptual, shades)
    labels = distance.argmin(axis=1)
    choices = []
    for j in range(len(shades)):
        members = np.flatnonzero((labels == j) & allowed[histogram.bins])
        frequency = histogram.frequency[members]
        order = np.lexsort((members, distance[members, j], -frequency))
        choices.append((frequency.sum(), hex_color(histogram.rgb[members[order[0]]])))
    return [colour for _, colour in sorted(choices, key=lambda pair: -pair[0])]


def _k10(histogram, count, mode, options):
    guard, rare = histogram.spatial_weights()
    allowed = guard >= 1
    if not allowed.any():
        allowed[:] = True
    if mode == "balanced" and allowed.all():
        # E02 uses a quarter of the original minimum support for flat artwork.
        flat = flat_palette(histogram.rgb, histogram.frequency, histogram.bins,
                            histogram.weights.copy(), histogram.neighbours, None,
                            graphic=False, support_scale=.25)
        if flat and count >= len(flat):
            return flat

    source = histogram.representatives()
    representatives = lab(source)
    centres = histogram.centres
    if mode == "vivid":
        chroma = np.linalg.norm(centres[:, 1:], axis=1)
        # Turning off rare accents leaves chroma weighting and noise protection independent.
        if not options["noiseGuard"]:
            guard = np.ones_like(guard)
        weights = histogram.weights * (1 + np.minimum(chroma / 40, 2) ** 2) * (1 + options["rareStrength"] * rare) * guard
        selected = _cluster(centres, representatives, weights, count)
    else:
        weights = histogram.weights * guard
        indices = _cluster(centres, representatives, weights, min(count, int(allowed.sum())))
        selected = []
        for index in indices:
            if not allowed[index] or index in selected:
                distance = np.sum((representatives - representatives[index]) ** 2, axis=1)
                distance[~allowed] = np.inf
                distance[selected] = np.inf
                index = int(distance.argmin())
            selected.append(index)
        if mode == "photo":
            selected = _refine_photo(centres, representatives, weights, selected, allowed)
        if mode == "graphic":
            return _artwork_palette(histogram, representatives[selected], allowed)

    # Report by actual population, independent of the weights used to choose shades.
    labels = _distances(centres, representatives[selected]).argmin(axis=1)
    population = np.bincount(labels, weights=histogram.weights, minlength=len(selected))
    order = np.lexsort((selected, -population))
    return [hex_color(source[selected[i]]) for i in order]



def _detail_weights(h, mode, shades):
    """Locally contrasting, colour-coherent pixel groups, never mask borders.

    Use a box filter at 6% of the shorter sampled side and at least two
    similar four-neighbours. Photo measures luminance; Vivid also measures
    the chromatic contrast and favours hue families absent from the palette.
    """
    grid = h.perceptual[h.inverse]
    visible = np.ones(grid.shape[:2], bool) if h.visible is None else h.visible
    size = max(5, int(min(grid.shape[:2]) * .06) // 2 * 2 + 1)
    coverage = np.maximum(ndi.uniform_filter(visible.astype(np.float32), size), .001)
    residual = np.zeros(visible.shape, np.float32)
    for channel in range(3):
        field = grid[..., channel]
        local = ndi.uniform_filter(field * visible, size) / coverage
        residual += (field - local) ** 2
        if channel == 0:
            tonal_contrast = np.sqrt(residual)
    chromatic_contrast = np.sqrt(residual)
    contrast = tonal_contrast if mode == "photo" else chromatic_contrast
    coherent = np.zeros(visible.shape, np.uint8)
    for axis in (0, 1):
        a, b = ((slice(None, -1), slice(None)), (slice(1, None), slice(None))) if axis == 0 else (
            (slice(None), slice(None, -1)), (slice(None), slice(1, None)))
        similar = (np.linalg.norm(grid[a] - grid[b], axis=-1) < 12) & visible[a] & visible[b]
        coherent[a] += similar
        coherent[b] += similar
    bins = h.bins[h.inverse[visible]]
    mass = np.bincount(bins, weights=(np.clip((contrast - 8) / 25, 0, 1) ** 2 *
                        (coherent >= 2))[visible], minlength=len(h.weights))
    # Pool neighbouring shades, not individual RGB values or isolated speckles.
    groups = h.tree.query_ball_point(h.centres, r=16)
    support = np.array([h.weights[g].sum() for g in groups])
    local_mass = np.array([mass[g].sum() for g in groups])
    total = h.weights.sum()
    eligible = ((support >= max(12, total * .0003)) &
                (local_mass >= np.maximum(8, support * .12)) & (support < total * .12))
    factor = np.clip(1 - support / (total * .12), 0, 1) * (total / np.maximum(support, total * .001)) ** .8
    detail = mass * factor * eligible
    # Protect already well represented saturated, coherent small details too.
    full_mass = np.bincount(bins, weights=(np.clip((chromatic_contrast - 8) / 25, 0, 1) ** 2 *
                              (coherent >= 2))[visible], minlength=len(h.weights))
    protection = ((support >= max(12, total * .0003)) & (support < total * .025) &
                  (full_mass >= max(6, total * .00004)) &
                  (np.linalg.norm(h.centres[:, 1:], axis=1) >= 35))
    if mode == "vivid":
        points = h.centres[:, 1:]
        chroma = np.linalg.norm(points, axis=1)
        palette_chroma = np.linalg.norm(shades[:, 1:], axis=1)
        unit = points / np.maximum(chroma[:, None], 1e-6)
        palette_unit = shades[:, 1:] / np.maximum(palette_chroma[:, None], 1e-6)
        cosine = unit @ palette_unit.T
        cosine[:, palette_chroma < 20] = -1
        angle = np.degrees(np.arccos(np.clip(cosine.max(axis=1), -1, 1)))
        novelty = np.clip((angle - 12) / 32, 0, 1) * np.clip((chroma - 18) / 20, 0, 1)
        missing = detail * novelty ** 2
        if missing.sum() <= .025 * detail.sum():
            return None
        detail = missing
    if detail.sum() <= 0:
        return None
    # Compare local fidelity in the sampled artwork, ignoring almost-empty
    # tiles. These are geometric image tiles, not a face or object detector.
    y = np.arange(visible.shape[0]) * 8 // visible.shape[0]
    x = np.arange(visible.shape[1]) * 8 // visible.shape[1]
    ids = (y[:, None] * 8 + x[None, :])[visible]
    tiles = np.bincount(ids * len(h.weights) + bins, minlength=64 * len(h.weights)).reshape(64, -1)
    population = tiles.sum(axis=1)
    valid = population >= max(12, total * .002)
    if not valid.any():
        return None
    return detail / detail.sum(), eligible, tiles[valid] / population[valid, None], protection


def _detail_palette(h, base, mode, options):
    """C3: accept a detail-aware palette only with bounded fidelity loss.

    At most 48 diverse source candidates, plus a few ordinary seeded
    clustering starts. Evaluate the actual Lab nearest-colour assignment
    with CIEDE2000. Never allocate an extra colour or change rasterization.
    """
    strength = options["rareStrength"]
    if (mode not in ("photo", "vivid") or len(base) < 5 or
            (mode == "vivid" and strength == 0) or
            min(h.inverse.shape) < 16 or h.inverse.size > 640 * 640):
        return base
    shades = lab([rgb_tuple(c) for c in base])
    info = _detail_weights(h, mode, shades)
    if info is None:
        return base
    detail, eligible, tiles, protection = info
    reps = h.representatives()
    candidates = lab(reps)
    colours = [hex_color(c) for c in reps]
    dist = _distances(h.centres, shades)
    errors = ciede2000(h.centres[:, None], shades[None])
    current = errors[np.arange(len(h.weights)), dist.argmin(axis=1)]
    protected = protection & (current <= 10)
    protection_limit = current[protected] + 8
    global_weights = h.weights / h.weights.sum()
    if mode == "photo":
        cap, scale, tile_cap = .5, 1.3, 3.
    else:
        cap, scale, tile_cap = {4: (.35, .9, 2.5), 8: (.55, 1.5, 3.),
                                12: (.7, 2., 4.)}[strength]
    weights = global_weights + scale * detail
    initial = float(global_weights @ current)
    local_initial = float(detail @ current)
    tile_initial = tiles @ current
    # Do not let a detail heuristic spend more than an absolute or relative
    # global tolerance; it must make a meaningful improvement on the detail.
    cap = min(cap, .15 * initial)
    gain = min(.6, .1 * local_initial)
    if gain < .05:
        return base
    guard, _ = h.spatial_weights()
    allowed = guard >= 1 if mode == "photo" or options["noiseGuard"] else np.ones(len(guard), bool)
    opportunity = detail * np.maximum(current - 4, 0)
    scores = np.array([opportunity[g].sum() for g in h.neighbours])
    shortlist = []
    for i in np.argsort(-scores, kind="stable"):
        if scores[i] <= 0:
            break
        if not eligible[i] or not allowed[i] or colours[i] in base:
            continue
        if shortlist and np.min(np.linalg.norm(candidates[shortlist] - candidates[i], axis=1)) < 5:
            continue
        shortlist.append(int(i))
        if len(shortlist) >= 48:
            break
    if not shortlist:
        return base
    pool_dist = _distances(h.centres, candidates[shortlist])
    pool_error = ciede2000(h.centres[:, None], candidates[shortlist][None])
    best_score = float(weights @ current)
    result = base.copy()
    for j in range(len(base)):
        other = dist.copy()
        other[:, j] = np.inf
        index = other.argmin(axis=1)
        remain = other[np.arange(len(index)), index]
        remain_error = errors[np.arange(len(index)), index]
        trial_error = np.where(pool_dist < remain[:, None], pool_error, remain_error[:, None])
        # Ties in closest() go to the earlier index. Re-evaluate the exact
        # whole candidate palette below, including this tie convention.
        scores = weights @ trial_error
        rejected = ((global_weights @ trial_error > initial + cap) |
                    ((tiles @ trial_error - tile_initial[:, None]).max(axis=0) > tile_cap) |
                    (detail @ trial_error > local_initial - gain) |
                    (trial_error[protected] > protection_limit[:, None]).any(axis=0))
        scores[rejected] = np.inf
        for a in np.argsort(scores, kind="stable"):
            if scores[a] >= best_score - .04:
                break
            trial = base.copy()
            trial[j] = colours[shortlist[a]]
            trial_shades = lab([rgb_tuple(c) for c in trial])
            trial_e = ciede2000(h.centres, trial_shades[_distances(h.centres, trial_shades).argmin(axis=1)])
            score = float(weights @ trial_e)
            if (global_weights @ trial_e <= initial + cap and
                    (tiles @ trial_e - tile_initial).max() <= tile_cap and
                    detail @ trial_e <= local_initial - gain and
                    (trial_e[protected] <= protection_limit).all() and score < best_score - .04):
                best_score, result = score, trial
                break
    # Re-clustering can free a slot without sacrificing a whole local tone.
    # Noise-gated representative bins cannot be used for new shades when
    # noise suppression is active.
    for boost in ((.05, .15) if mode == "photo" else (.05, .15, .4)):
        selected = _cluster(h.centres, candidates, global_weights + boost * detail, len(base))
        if len(selected) != len(base) or not allowed[selected].all():
            continue
        trial_shades = candidates[selected]
        labels = _distances(h.centres, trial_shades).argmin(axis=1)
        trial_e = ciede2000(h.centres, trial_shades[labels])
        score = float(weights @ trial_e)
        if (global_weights @ trial_e <= initial + cap and
                (tiles @ trial_e - tile_initial).max() <= tile_cap and
                detail @ trial_e <= local_initial - gain and
                (trial_e[protected] <= protection_limit).all() and score < best_score - .04):
            best_score = score
            result = [colours[i] for i in selected]
    # Keep K10's population ordering; check the resulting tie order again.
    if result != base:
        final = lab([rgb_tuple(c) for c in result])
        labels = _distances(h.centres, final).argmin(axis=1)
        populations = np.bincount(labels, weights=h.weights, minlength=len(result))
        result = [result[i] for i in np.argsort(-populations, kind="stable")]
        final = lab([rgb_tuple(c) for c in result])
        e = ciede2000(h.centres, final[_distances(h.centres, final).argmin(axis=1)])
        if (global_weights @ e > initial + cap or (tiles @ e - tile_initial).max() > tile_cap or
                detail @ e > local_initial - gain or (e[protected] > protection_limit).any() or
                weights @ e >= weights @ current - .04):
            return base
    return result


def checked_priority_rows(rows):
    """API rows reserve a slot; null source is geometry-only, never an anchor."""
    if not isinstance(rows, list) or len(rows) > 9:
        raise UserError("invalidPriorityRows")
    fixed = []
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"source", "target"}:
            raise UserError("invalidPriorityRows")
        try:
            source = None if row["source"] is None else valid_color(row["source"])
            target = valid_color(row["target"])
        except UserError:
            raise UserError("invalidPriorityRows") from None
        fixed.append((source, target))
    return fixed

def _priority_candidates(h, forbidden, allowed):
    rgb=h.rgb
    packed=(rgb[:,0]<<16)|(rgb[:,1]<<8)|rgb[:,2]
    blocked=np.isin(packed,[int(c[1:],16) for c in forbidden])
    valid=~blocked & allowed[h.bins]
    if not valid.any():return np.empty((0,3),np.uint8)
    delta=np.sum((h.perceptual-h.centres[h.bins])**2,axis=1)
    available=np.flatnonzero(valid)
    order=available[np.lexsort((available,delta[available],h.bins[available]))]
    _,first=np.unique(h.bins[order],return_index=True)
    return rgb[order[first]]

def _best_priority_slot(centres,candidates,weights,residual,unavailable,cache=None):
    # Bound temporary matrix size in the browser; tie break by candidate ordering.
    best=-1;loss=np.inf
    for start in range(0,len(candidates),128):
        end=min(start+128,len(candidates))
        ds=cache[:,start:end] if cache is not None else _distances(centres,candidates[start:end])
        values=np.sum(weights[:,None]*np.minimum(ds,residual[:,None]),axis=0)
        values[np.asarray(unavailable[start:end],bool)]=np.inf
        index=int(values.argmin())
        if values[index]<loss:
            best=start+index;loss=values[index]
    return best,float(loss)

def _constrained_palette(h, n, mode, opts, fixed, forbidden, total_count):
    """Select free source shades against immutable Lab anchors.

    Fixed rows spend slots before optimization. Greedy residual reduction and
    two coordinate sweeps optimize the remaining weighted Lab error; Photo
    refines using weighted CIEDE2000 and Graphic picks actual common RGB.
    This path is used only when a caller provides reserved/priority rows.
    """
    guard,rare=h.spatial_weights()
    allowed=guard>=1
    if not allowed.any():allowed[:]=True
    weights=h.weights*guard
    if mode=='vivid':
        if not opts['noiseGuard']:guard=np.ones_like(guard)
        chroma=np.linalg.norm(h.centres[:,1:],axis=1)
        weights=h.weights*(1+np.minimum(chroma/40,2)**2)*(1+opts['rareStrength']*rare)*guard
        allowed=np.ones_like(allowed)
    rgb=_priority_candidates(h,forbidden,allowed)
    # A rare bin may be the only available source after locks. Use it if all
    # allowed candidates were blocked; don't add arbitrary non-source colours.
    if not len(rgb):rgb=_priority_candidates(h,forbidden,np.ones_like(allowed))
    if not len(rgb) or not n:return []
    candidates=lab(rgb);fixed_lab=lab([rgb_tuple(c) for c in fixed]) if fixed else np.empty((0,3),np.float32)
    centres=h.centres
    cache=_distances(centres,candidates) if len(centres)*len(candidates)<=1_500_000 else None
    base=_distances(centres,fixed_lab).min(axis=1) if len(fixed_lab) else np.full(len(centres),np.inf)
    selected=[];used=np.zeros(len(rgb),bool);res=base.copy()
    for _ in range(min(n,len(rgb))):
        i,_=_best_priority_slot(centres,candidates,weights,res,used,cache)
        if i<0:break
        selected.append(i);used[i]=True
        res=np.minimum(res,np.sum((centres-candidates[i])**2,axis=1))
    # Reoptimise free slots holding all priority shades and the other free
    # slots fixed. Coordinate descent never increases the Lab objective.
    for _ in range(2):
        changed=False
        for j,i in enumerate(selected):
            others=selected[:j]+selected[j+1:]
            res=np.minimum(base,_distances(centres,candidates[others]).min(axis=1)) if others else base
            current=float(np.sum(weights*np.minimum(res,np.sum((centres-candidates[i])**2,axis=1))))
            used[i]=False
            trial,loss=_best_priority_slot(centres,candidates,weights,res,used,cache)
            if trial>=0 and loss<current-1e-8:
                selected[j]=trial;changed=True
            used[selected[j]]=True
        if not changed:break
    if mode=='photo':
        # Re-evaluate only plausible neighbouring representatives with the
        # exact Photo objective while assignments still use Lab.
        def objective(ids):
            shades=np.concatenate([fixed_lab,candidates[ids]],axis=0)
            labels=_distances(centres,shades).argmin(axis=1)
            return float(np.sum(weights*ciede2000(centres,shades[labels]))),labels
        loss,labels=objective(selected)
        for _ in range(2):
            changed=False
            for j,i in enumerate(selected):
                mask=labels==len(fixed_lab)+j
                if not mask.any():continue
                center=np.average(centres[mask],axis=0,weights=weights[mask])
                near=np.argsort(np.sum((candidates-center)**2,axis=1),kind='stable')[:12]
                for alt in near:
                    if alt in selected:continue
                    trial=selected.copy();trial[j]=int(alt)
                    new,assignment=objective(trial)
                    if new<loss-1e-8:
                        selected,loss,labels=trial,new,assignment;changed=True;break
            if not changed:break
    if mode=='graphic':
        shades=np.concatenate([fixed_lab,candidates[selected]],axis=0)
        ds=_distances(h.perceptual,shades);labels=ds.argmin(axis=1)
        banned=set(forbidden);output=[]
        for j,i in enumerate(selected):
            members=np.flatnonzero((labels==len(fixed_lab)+j)&allowed[h.bins])
            order=members[np.lexsort((members,ds[members,len(fixed_lab)+j],-h.frequency[members]))]
            # Do not consume any other planned representative in a tie/empty region.
            reserved={hex_color(rgb[k]) for k in selected if k!=i}
            c=next((hex_color(h.rgb[k]) for k in order if hex_color(h.rgb[k]) not in banned|reserved), hex_color(rgb[i]))
            output.append(c);banned.add(c)
        return output
    shades=np.concatenate([fixed_lab,candidates[selected]],axis=0)
    labels=_distances(centres,shades).argmin(axis=1)
    population=np.bincount(labels,weights=h.weights,minlength=len(shades))[len(fixed_lab):]
    result = [hex_color(rgb[selected[j]]) for j in np.argsort(-population,kind='stable')]
    # Guard against a poorer local optimum than the old prepend/truncate
    # workflow. Compare the final ordering under the selected mode's actual
    # weighted objective, keeping the same number of free source shades.
    previous = [colour for colour in _k10(h, total_count, mode, opts)
                if colour not in forbidden][:n]
    if len(previous) == len(result):
        def final_loss(free):
            shades = lab([rgb_tuple(colour) for colour in [*fixed, *free]])
            distances = _distances(centres, shades)
            if mode == "photo":
                error = ciede2000(centres, shades[distances.argmin(axis=1)])
            else:
                error = distances.min(axis=1)
            return float(np.sum(weights * error))
        if final_loss(previous) < final_loss(result) - 1e-8:
            return previous
    return result


def detect(im, n=None, mode="balanced", *, outline=None, inset=0, detection_options=None, fixed_rows=None):
    if n is not None and (type(n) is not int or not 2 <= n <= 9):
        raise UserError("detectRange")
    if mode not in DETECTION_MODES:
        raise UserError("invalidDetectionMode")
    options = checked_detection_options({} if detection_options is None else detection_options)
    fixed = checked_priority_rows([] if fixed_rows is None else fixed_rows)
    if n is not None and len(fixed) > n:
        raise UserError("filamentLocks")
    prefix = [source or target for source, target in fixed]
    anchors = list(dict.fromkeys(source for source, _ in fixed if source is not None))
    forbidden = set(prefix) | {target for _, target in fixed}
    if n is not None and fixed and n == len(fixed):
        if not anchors:
            raise UserError("paletteRange")
        return prefix
    # Read exact flat colours first; only use adaptive palette when genuinely needed.
    if hasattr(outline, "artwork"):
        im=outline.artwork(im)
    sample=im.copy();sample.thumbnail((640,640),Image.Resampling.NEAREST)
    visible = None
    exact_sample = sample
    if outline:
        visible = outline.coverage(sample.size, (inset, inset), border=inset) > 0
        if not visible.any() and hasattr(outline, "artwork"):
            # Tiny motifs can fit between the centres of a reduced sample.
            sample=im
            visible=outline.coverage(sample.size)
        if not visible.any():
            raise UserError("emptyMask")
        # Only the exact-colour shortcut needs a packed sample. Keep the 2D
        # grid for K10 and count only the confirmed artwork in its histogram.
        if not visible.all():
            exact_sample = Image.fromarray(np.asarray(sample)[visible].reshape(-1, 1, 3))
        else:
            exact_sample = sample
            visible = None
    exact=exact_sample.getcolors(10)
    if exact is not None and 1<=len(exact)<=9:
        colours = [hex_color(c) for _,c in sorted(exact,reverse=True)]
        if not fixed and (n is None or n>=len(exact)):
            return colours
        if fixed:
            # Auto keeps the original count decision, plus any required
            # slots. Exact colours survive when the combined palette fits.
            exact_limit = n if n is not None else min(9, max(len(colours), len(fixed) + int(not anchors)))
            remaining = [colour for colour in colours if colour not in forbidden]
            if len(prefix)+len(remaining) <= exact_limit and (anchors or remaining):
                return prefix + remaining
    histogram = _Histogram(sample, spatial=True, visible=visible)
    if n is None:
        n = len(exact) if fixed and exact is not None and 1<=len(exact)<=9 else len(_legacy_palette(histogram, None, mode))
        if fixed:
            n = min(9, max(n, len(fixed) + int(not anchors)))
    if not fixed:
        base = _k10(histogram, n, mode, options)
        return _detail_palette(histogram, base, mode, options)
    remaining = _constrained_palette(histogram, n-len(fixed), mode, options, anchors, forbidden, n) if n>len(fixed) else []
    if not anchors and not remaining:
        raise UserError("paletteRange")
    return prefix + remaining

def closest(rgb,palette,distance=None):
    a=lab(rgb);p=lab([rgb_tuple(c) for c in palette])
    if distance == 'ciede2000':
        flat = a.reshape(-1, 3)
        labels = np.empty(len(flat), dtype=np.uint8)
        for start in range(0, len(flat), 16384):
            part = flat[start:start + 16384]
            labels[start:start + len(part)] = ciede2000(part[:, None], p).argmin(axis=1)
        return labels.reshape(a.shape[:2])
    best=np.empty(a.shape[:2],dtype=np.uint8)
    dmin=np.full(a.shape[:2],np.inf,dtype=np.float32)
    for i,cl in enumerate(p):
        d=((a-cl)**2).sum(axis=-1)
        ok=d<dmin;best[ok]=i;dmin[ok]=d[ok]
    return best

def cleanup(labels,min_pixels):
    if min_pixels<=1:return labels,0
    ncolors=int(labels.max())+1
    structure=ndi.generate_binary_structure(2,1)
    changed=0
    for _ in range(3):
        for c in range(ncolors):
            regions,n=ndi.label(labels==c,structure)
            counts=np.bincount(regions.ravel())
            for k,sl in enumerate(ndi.find_objects(regions),start=1):
                if sl is None or counts[k]>=min_pixels:continue
                y,x=sl
                y0,y1=max(0,y.start-1),min(labels.shape[0],y.stop+1)
                x0,x1=max(0,x.start-1),min(labels.shape[1],x.stop+1)
                reg=regions[y0:y1,x0:x1]==k
                block=labels[y0:y1,x0:x1]
                target=reg&(block==c)
                if not target.any():continue
                ring=ndi.binary_dilation(target,structure)&~target
                near=block[ring];near=near[near!=c]
                if near.size:
                    block[target]=np.argmax(np.bincount(near,minlength=ncolors))
                    changed+=int(target.sum())
    return labels,changed

def settings_checked(s):
    out={}
    for axis in ("flipX","flipY"):
        if axis in s:
            if type(s[axis]) is not bool:
                raise UserError("invalidProject")
            out[axis]=s[axis]
    auto_pitch = s.get('autoPitch', False)
    if not isinstance(auto_pitch, bool):
        raise UserError("autoPitchBoolean")
    for k,lo,hi,default in [('width',1,2000,300),('height',1,2000,300),('thickness',.05,100,2),('depth',.05,100,1),('pitch',.05,5,.3),('minArea',0,100,0.5),('nozzle',.1,2,.4)]:
        if k == 'pitch' and auto_pitch:
            continue
        try:v=float(s.get(k,default))
        except (ValueError,TypeError):raise UserError("invalidSetting", k)
        if not math.isfinite(v) or not lo<=v<=hi:raise UserError("settingRange", k, lo, hi)
        out[k]=v
    if auto_pitch:
        out['pitch'] = out['nozzle']
    if 'autoPitch' in s:
        out['autoPitch'] = auto_pitch
    if 'style' in s:
        if s['style'] not in ('original', 'geometric', 'detailed'):
            raise UserError("invalidStyle")
        out['style'] = s['style']
    if 'paletteDistance' in s:
        if s['paletteDistance'] != 'ciede2000':
            raise UserError("invalidSetting", "paletteDistance")
        out['paletteDistance'] = s['paletteDistance']
    if out['depth']>out['thickness']:raise UserError("depthTooLarge")
    if "frameWidth" in s:
        try:
            frame = float(s["frameWidth"])
        except (ValueError, TypeError) as exc:
            raise UserError("invalidSetting", "frameWidth") from exc
        if not math.isfinite(frame) or frame < 0 or frame * 2 >= min(out["width"], out["height"]):
            raise UserError("frameSize")
        out["frameWidth"] = frame
        out["frameColor"] = valid_color(s.get("frameColor", "#FFA000"))
    if "cornerRadii" in s or "cornersLinked" in s:
        linked = s.get("cornersLinked", True)
        out["cornerRadii"] = checked_radii(s.get("cornerRadii", [0]*4), out["width"], out["height"], linked)
        out["cornersLinked"] = linked
    out['backColor']=valid_color(s.get('backColor','#0B0B0A'))
    out['orientation']='up' if s.get('orientation')=='up' else 'down'
    if 'smooth' in s:
        if not isinstance(s['smooth'], bool):
            raise UserError("smoothBoolean")
        out['smooth'] = s['smooth']
    if "outlineType" in s:
        from masks import mask_settings
        mask_settings(s, out, valid_color)
    return out

def style_raster(im, size, style):
    if style == 'geometric':
        return im.resize(size, Image.Resampling.BOX)
    if style == 'detailed':
        return im.resize(size, Image.Resampling.LANCZOS).filter(
            ImageFilter.UnsharpMask(radius=1, percent=120, threshold=3))
    return im.resize(size, Image.Resampling.NEAREST)

def geometric_regions(labels, color_count):
    """Assign the dominant filament to alternating triangular raster patches."""
    h, w = labels.shape
    y, x = np.indices(labels.shape, sparse=True, dtype=np.int32)
    blocks = (y//4)*((w+3)//4) + x//4
    alternate = ((y//4+x//4) % 2).astype(bool)
    alternate_diagonal = x % 4 + y % 4 >= 3
    main_diagonal = x % 4 > y % 4
    triangles = 2*blocks + np.where(alternate, alternate_diagonal, main_diagonal)
    votes = np.bincount((triangles*color_count + labels).ravel(),
                        minlength=2*((h+3)//4)*((w+3)//4)*color_count)
    return votes.reshape(-1, color_count).argmax(axis=1).astype(labels.dtype)[triangles]

def beveled_preview(labels, rgb, corners, values=None):
    """Sample the same midpoint diagonals used by the mesh, with 2x antialiasing."""
    values = labels if values is None else values
    h, w = labels.shape
    scale = min(4, 1400/max(w, h))
    out_w, out_h = max(1, round(w*scale)), max(1, round(h*scale))
    samples = np.empty((2*out_h, 2*out_w), dtype=values.dtype)
    padded = np.pad(corners, 1)
    x = (np.arange(2*out_w) + .5)*w/(2*out_w)
    cols, cx = x.astype(int), (x+.5).astype(int)
    for start in range(0, 2*out_h, 128):
        y = (np.arange(start, min(start+128, 2*out_h)) + .5)*h/(2*out_h)
        rows, cy = y.astype(int), (y+.5).astype(int)
        block = values[rows[:, None], cols]
        quadrant = 1 + 2*(rows >= cy)[:, None] + (cols >= cx)
        distance = np.abs(y-cy)[:, None] + np.abs(x-cx)
        yy, xx = np.nonzero((padded[cy[:, None], cx] == quadrant)
                            & (distance < 1/BEVEL_GRID_SCALE))
        block[yy, xx] = values[rows[yy], 2*cx[xx]-1-cols[xx]]
        samples[start:start+len(rows)] = block
    return Image.fromarray(rgb[samples]).resize((out_w, out_h), Image.Resampling.BOX)

def beveled_areas(labels, corners, counts):
    y, x = np.nonzero(corners)
    quadrant = corners[y, x] - 1
    row, col = quadrant//2, quadrant%2
    minority = labels[y+row, x+col]
    majority = labels[y+row, x+1-col]
    gained = np.bincount(majority, minlength=len(counts))
    lost = np.bincount(minority, minlength=len(counts))
    # Each bevel transfers a right triangle of half a grid cell on both legs.
    return counts + (gained-lost)/(2*BEVEL_GRID_SCALE**2)

def edit_position(selection):
    x, y = selection["x"], selection["y"]
    if any(type(value) not in (int, float) or not 0 <= value < 1 for value in (x, y)):
        raise UserError("editPoint")
    return x, y

def edit_mode(selection):
    mode = selection["mode"]
    if mode not in ("region", "color", "pixel"):
        raise UserError("editMode")
    return mode

def checked_region_edit(edit):
    if edit["mode"] == "merge":
        return {"mode": "merge", "to": valid_color(edit["to"]),
                "regions": checked_selection(edit["regions"])}
    mode = edit_mode(edit)
    result = {**checked_seed(edit), "to": valid_color(edit["to"]), "mode": mode}
    if mode == "pixel":
        grid = edit.get("grid")
        if not isinstance(grid, (list, tuple)) or len(grid) != 2 or any(
            type(size) is not int or not 1 <= size <= 1400 for size in grid
        ):
            raise UserError("invalidPixelGrid")
        result["grid"] = list(grid)
    return result

def checked_seed(region):
    x, y = edit_position(region)
    return {"x": x, "y": y, "from": valid_color(region["from"])}

def checked_selection(selection):
    if not isinstance(selection, list):
        raise UserError("invalidSelection")
    return [checked_seed(region) for region in selection]

def seed_cell(labels, region):
    x, y = edit_position(region)
    h, w = labels.shape
    return min(h-1, int(y*h)), min(w-1, int(x*w))

def connected_regions(labels):
    """Give each 4-connected component its own ID across material colours."""
    ids = np.empty(labels.shape, dtype=np.int32)
    offset = 0
    for color in np.unique(labels):
        mask = labels == color
        components, count = ndi.label(mask)
        np.add(components, offset, out=ids, where=mask)
        offset += count
    return ids

def recolor_cells(labels, row, col, target, mode):
    source = labels[row, col]
    if source == target:
        return False
    if mode == "pixel":
        labels[row, col] = target
        return True
    selected = labels == source
    if mode == "region":
        components, _ = ndi.label(selected)
        selected = components == components[row, col]
    labels[selected] = target
    return True

def pick_cell(labels, x, y, smooth, refined=None):
    """Map the visible point back to its editable cell before corner correction."""
    if refined is None:
        refined, _ = resolve_corners(labels)
    h, w = refined.shape
    x, y = x*w, y*h
    col, row = min(w-1, int(x)), min(h-1, int(y))
    if smooth:
        cx, cy = int(x+.5), int(y+.5)
        if 0 < cx < w and 0 < cy < h and abs(x-cx)+abs(y-cy) < 1/BEVEL_GRID_SCALE:
            corner = bevel_corners(refined[cy-1:cy+1, cx-1:cx+1])[0, 0]
            quadrant = 1 + 2*(row >= cy) + (col >= cx)
            if corner == quadrant:
                col = 2*cx-1-col
    scale = h//labels.shape[0]
    base_row, base_col = row//scale, col//scale
    if refined[row, col] != labels[base_row, base_col]:
        # A repaired 2×2 patch takes the base colour from its upper-left cell.
        return (row-2)//scale, (col-2)//scale
    return base_row, base_col

def orient(array, settings):
    """Reflect XY cells from the canonical crop. This operation is its own inverse."""
    return array[::(-1 if settings.get("flipY") else 1), ::(-1 if settings.get("flipX") else 1)]


def source_point(point, settings):
    """New clicks are in view space. Saved seeds always belong to the unflipped crop."""
    x,y = edit_position(point)
    # The click domain is half open. Its first pixel must map to the last one.
    def reverse(value):
        return math.nextafter(1-value,0.0)

    return dict(point, x=reverse(x) if settings.get("flipX") else x,
                y=reverse(y) if settings.get("flipY") else y)


class RegionSelection:
    """Editable components behind one immutable material preview."""

    def __init__(self, labels, colors, smooth):
        self.labels = labels
        self.colors = colors
        self.smooth = smooth

    @cached_property
    def components(self):
        return connected_regions(self.labels)

    @cached_property
    def refined(self):
        return resolve_corners(self.labels)[0]

    @cached_property
    def bevels(self):
        return bevel_corners(self.refined) if self.smooth else None

    @cached_property
    def pixel_preview(self):
        rgb = np.asarray([rgb_tuple(color) for color in self.colors], np.uint8)
        return png_bytes(Image.fromarray(rgb[self.labels]))

    def toggle(self, selection, point):
        selected = {}
        for region in checked_selection(selection):
            cell = seed_cell(self.labels, region)
            if self.colors[self.labels[cell]] != region["from"]:
                raise UserError("selectionChanged")
            selected[self.components[cell]] = region
        x, y = edit_position(point)
        row, col = pick_cell(self.labels, x, y, self.smooth, self.refined)
        component = self.components[row, col]
        if component in selected:
            del selected[component]
        else:
            h, w = self.labels.shape
            selected[component] = {"x": (col+.5)/w, "y": (row+.5)/h,
                                   "from": self.colors[self.labels[row,col]]}
        return list(selected.values()), self.overlay(selected) if selected else None

    def overlay(self, selected):
        mask = np.isin(self.components, list(selected))
        if self.refined.shape != mask.shape:
            # Match pick_cell: a patched cell uses its upper-left neighbour only
            # where the patch changed the material of that cell.
            selection = mask.repeat(3, 0).repeat(3, 1)
            yy, xx = np.nonzero(bad_corners(self.labels))
            for dy in (2, 3):
                for dx in (2, 3):
                    changed = self.labels[yy+dy//3,xx+dx//3] != self.labels[yy,xx]
                    selection[3*yy[changed]+dy,3*xx[changed]+dx] = mask[yy[changed],xx[changed]]
            mask = selection
        rgba = np.array([[0, 0, 0, 0], [0, 175, 245, 105]], dtype=np.uint8)
        if self.bevels is not None and self.bevels.any():
            overlay = beveled_preview(self.refined, rgba, self.bevels, mask.astype(np.uint8))
        else:
            overlay = Image.fromarray(rgba[mask.astype(np.uint8)])
            overlay.thumbnail((1400, 1400), Image.Resampling.NEAREST)
        pixels = np.array(overlay)
        visible = pixels[...,3] > 51
        inside = ndi.binary_erosion(visible)
        pixels[visible & ~inside] = (5, 28, 44, 230)
        pixels[inside & ~ndi.binary_erosion(inside)] = (221, 250, 255, 235)
        return Image.fromarray(pixels)

def merge_regions(labels, colors, edit, *, strict=False):
    """Apply one batch to a snapshot of the components before recolouring."""
    target = edit["to"]
    regions = edit["regions"]
    if target not in colors:
        if strict:
            raise UserError("editFilament")
        return False, len(regions)
    cells = []
    skipped = 0
    for region in regions:
        cell = seed_cell(labels, region)
        if colors[labels[cell]] != region["from"]:
            skipped += 1
        elif region["from"] != target:
            cells.append(cell)
    if skipped and strict:
        raise UserError("selectionChanged")
    if not cells:
        return False, skipped
    components = connected_regions(labels)
    ids = [components[cell] for cell in cells]
    labels[np.isin(components, ids)] = colors.index(target)
    return True, skipped

def apply_region_edits(labels, colors, edits, paint, smooth):
    if not isinstance(edits, list):
        raise UserError("editList")
    h, w = labels.shape
    history = []
    skipped = 0
    for original in edits:
        edit = checked_region_edit(original)
        history.append(edit)
        if edit["mode"] == "merge":
            _, missed = merge_regions(labels, colors, edit)
            skipped += missed
            continue
        if edit["mode"] == "pixel" and edit["grid"] != [w, h]:
            skipped += 1
            continue
        x, y = edit["x"], edit["y"]
        row, col = min(h-1, int(y*h)), min(w-1, int(x*w))
        target = edit["to"]
        if colors[labels[row, col]] != edit["from"] or target not in colors:
            skipped += 1
            continue
        recolor_cells(labels, row, col, colors.index(target), edit["mode"])
    changed = False
    if paint is not None and paint["mode"] == "merge":
        edit = checked_region_edit(paint)
        changed, _ = merge_regions(labels, colors, edit, strict=True)
        if changed:
            history.append(edit)
    elif paint is not None:
        x, y = edit_position(paint)
        mode = edit_mode(paint)
        target = valid_color(paint["to"])
        if target not in colors:
            raise UserError("editFilament")
        row, col = seed_cell(labels, paint) if mode == "pixel" else pick_cell(labels, x, y, smooth)
        before = colors[labels[row, col]]
        changed = recolor_cells(labels, row, col, colors.index(target), mode)
        if changed:
            edit = {"x": (col+.5)/w, "y": (row+.5)/h, "from": before, "to": target, "mode": mode}
            if mode == "pixel":
                edit["grid"] = [w, h]
            history.append(edit)
    return {"edits": history, "skipped": skipped, "changed": changed}

def process(im, source_palette, target_palette, s, *, region_edits=None, paint=None):
    result, _ = preview_data(im, source_palette, target_palette, s, region_edits=region_edits, paint=paint)
    return result

def preview_data(im,source_palette,target_palette,s,*,region_edits=None,paint=None):
    s=settings_checked(s)
    shape=footprint(s,im)
    masked=hasattr(shape, "outer")
    # Null sources are material-only rows. They can paint pixels or form geometry,
    # but must never compete for the nearest source colour, even on a later resize.
    target=list(map(valid_color,target_palette))
    if len(source_palette)!=len(target) or not 1<=len(target)<=9:raise UserError("paletteRange")
    sources=[(valid_color(c),i) for i,c in enumerate(source_palette) if c is not None]
    if not sources:raise UserError("paletteRange")
    src=[color for color,_ in sources]
    width,height=s['width'],s['height']
    # Preserve the physical aspect, never upsample past the source's native resolution.
    frame=s.get("frameWidth", 0)
    if masked:
        frame=0
    if frame:
        w=max(3,round(width/s['pitch']))
        h=max(3,round(height/s['pitch']))
    else:
        w=max(1,min(im.width,int(round(width/s['pitch']))))
        h=max(1,min(im.height,int(round(height/s['pitch']))))
    scale=min(1,1400/max(w,h))
    minimum=3 if frame else 1
    w=max(minimum,round(w*scale));h=max(minimum,round(h*scale))
    fx=min((w-1)//2,max(1,round(frame*w/width))) if frame else 0
    fy=min((h-1)//2,max(1,round(frame*h/height))) if frame else 0
    style = s.get('style', 'original')
    if masked:
        im=shape.artwork(im)
    r=style_raster(im, (w-2*fx,h-2*fy), style)
    labels=closest(np.asarray(r),src,s.get('paletteDistance'))
    # Source colour classification and target filament colors are independent.
    unique=list(dict.fromkeys(target))
    assigned=np.bincount(labels.ravel(),minlength=len(src))
    source_usage=[0]*len(target)
    for count,(_,index) in zip(assigned,sources):
        source_usage[index]=int(count)
    mapping=np.array([unique.index(target[i]) for _,i in sources],np.uint8)
    labels=mapping[labels]
    if style == 'geometric':
        labels = geometric_regions(labels, len(unique))
    pixel_area=width*height/(w*h)
    min_pixels=max(1,math.ceil(s['minArea']/pixel_area))
    labels,removed=cleanup(labels,min_pixels)
    if frame:
        frame_color=s["frameColor"]
        if frame_color not in unique:
            rgb=rgb_tuple(frame_color)
            frame_color=min(unique,key=lambda color:sum((a-b)**2 for a,b in zip(rgb,rgb_tuple(color))))
            s["frameColor"]=frame_color
        frame_index=unique.index(frame_color)
        labels=np.pad(labels, ((fy,fy),(fx,fx)), constant_values=frame_index)
    recolor = None
    if paint is not None and paint.get("mode")!="merge":
        paint=source_point(paint,s)
    if region_edits is not None or paint is not None:
        recolor = apply_region_edits(labels, unique, [] if region_edits is None else region_edits,
                                     paint, s.get('smooth', False))
        if frame:
            labels[:fy,:]=labels[-fy:,:]=frame_index
            labels[:,:fx]=labels[:,-fx:]=frame_index
    regions = RegionSelection(labels, unique, s.get("smooth", False))
    # Resolve asymmetric diagonal junctions in source space too. Flipping before
    # classification, cleanup or corner repair would change colour assignments.
    labels,corners=resolve_corners(labels)
    if s.get("flipX") or s.get("flipY"):
        labels=orient(labels,s)
        if masked:
            shape.reflect(s)
    active=sorted(np.unique(labels).tolist())
    if masked:
        for color in shape.regions:
            if color not in unique:
                unique.append(color)
            if unique.index(color) not in active:
                active.append(unique.index(color))
    remap=np.zeros(len(unique),dtype=np.uint8)
    for j,k in enumerate(active):remap[k]=j
    labels=remap[labels]
    unique=[unique[k] for k in active]
    rgb = np.asarray([rgb_tuple(x) for x in unique], np.uint8)
    counts=np.bincount(labels.ravel(),minlength=len(unique))
    bevels = bevel_corners(labels) if s.get('smooth', False) else None
    if bevels is not None and bevels.any():
        thumb = beveled_preview(labels, rgb, bevels)
        counts = beveled_areas(labels, bevels, counts)
    else:
        # Full geometry remains on the refined grid; preview is limited for display.
        thumb=Image.fromarray(rgb[labels])
        thumb.thumbnail((1400,1400),Image.Resampling.NEAREST)
    area=width*height
    if masked:
        area=shape.area()
        thumb,view=shape.render(thumb)
        regions.outline=shape
        weights=shape.coverage((labels.shape[1],labels.shape[0]))
        counts=np.bincount(labels[weights], minlength=len(unique)).astype(float)
        counts*=shape.window.area/max(1,counts.sum())
        for color,part in shape.regions.items():
            counts[unique.index(color)]+=part.area
        counts*=labels.size/counts.sum()
    elif shape:
        area=shape.area()
        # Rasterise only for the preview. Use an independent display resolution
        # even if the native image is a single solid pixel.
        size=max(512,max(thumb.size))
        size=(max(1,round(size*width/max(width,height))),max(1,round(size*height/max(width,height))))
        if thumb.size!=size:
            thumb=thumb.resize(size,Image.Resampling.NEAREST)
        if frame:
            thumb.paste(frame_color, mask=Image.fromarray(255-shape.coverage(size,border=frame)))
        regions.unmasked=png_bytes(thumb)
        thumb.putalpha(Image.fromarray(shape.coverage(size,antialias=True)))
        weights=shape.coverage((labels.shape[1],labels.shape[0]),antialias=True)
        visible=labels
        if frame:
            visible=labels.copy()
            visible[shape.coverage((labels.shape[1],labels.shape[0]),border=frame)==0]=remap[frame_index]
        counts=np.bincount(visible.ravel(), weights=weights.ravel(), minlength=len(unique))
        counts=counts*(labels.size/counts.sum())
    full=png_bytes(thumb)
    dep=s['depth'];base=s['thickness']-dep
    stats=[]
    for i,c in enumerate(unique):
        surface=counts[i]/labels.size
        if not surface and not (base>0 and c==s['backColor']):
            continue
        stats.append({"color":c,"surface":round(float(surface)*100,2),"volume":round(float(surface*area*dep+(area*base if base>0 and c==s['backColor'] else 0)),3),"backing":c==s['backColor'] and base>0})
    if base>0 and s['backColor'] not in unique:
        stats.append({"color":s['backColor'],"surface":0,"volume":round(area*base,3),"backing":True,"backingOnly":True})
    info = {"grid":[w,h],"meshGrid":[labels.shape[1],labels.shape[0]],"pitch":[width/w,height/h],"correctedCorners":int(corners),"removedPixels":removed,"materials":stats,"totalVolume":round(area*s['thickness'],3)}
    info["sourceUsage"]=source_usage
    info["imageColors"]=[unique[i] for i in np.unique(labels[weights] if masked else labels)]
    info["geometryRoles"]=shape.roles if masked else {}
    if frame:
        # The frame is geometry, not part of the converted image.
        scale=labels.shape[0]//h
        inner=labels[fy*scale:-fy*scale,fx*scale:-fx*scale]
        info["imageColors"]=[unique[i] for i in np.unique(inner)]
    if masked:
        info["outline"]={"size":list(shape.size),"viewport":list(view),
                         "objects":len(list(shape.outer.geoms)) if hasattr(shape.outer,"geoms") else 1}
    if frame:
        info["frame"] = {"width": [fx*width/w, fy*height/h], "color": frame_color}
    if recolor is not None:
        info["recolor"] = recolor
    return (labels,unique,s,full,info), regions
