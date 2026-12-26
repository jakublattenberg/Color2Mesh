"""Shared filament palette operations."""

import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment

from color_distance import ciede2000
from messages import UserError
from palette import lab, rgb_tuple, valid_color


def colors_lab(colors):
    return lab([rgb_tuple(color) for color in colors]) if colors else np.empty((0, 3))


def match_colors(source, target, locked, candidates):
    if (not all(isinstance(value, list) for value in (source, target, locked)) or
        not 1 <= len(source) == len(target) == len(locked) <= 9 or any(type(v) is not bool for v in locked)):
        raise UserError("paletteRange")
    source = list(map(valid_color, source))
    target = list(map(valid_color, target))
    groups = {color: [i for i, value in enumerate(target) if value == color] for color in dict.fromkeys(target)}
    fixed = {color for color, indices in groups.items() if any(locked[i] for i in indices)}
    movable = [indices for color, indices in groups.items() if color not in fixed]
    available = [color for color in dict.fromkeys(map(valid_color, candidates)) if color not in fixed]
    if len(available) < len(movable):
        raise UserError("filamentShortage", len(movable), len(available))
    result = target.copy()
    if movable:
        distances = ciede2000(colors_lab(source)[:, None], colors_lab(available))
        costs = np.stack([distances[indices].mean(axis=0) for indices in movable])
        rows, columns = linear_sum_assignment(costs)
        for row, column in zip(rows, columns):
            for index in movable[row]:
                result[index] = available[column]
    return result


def adapt_colors(image, count, fixed, candidates, *, outline=None, inset=0):
    if type(count) is not int or not 2 <= count <= 9:
        raise UserError("detectRange")
    if not all(isinstance(row, dict) and "source" in row and "target" in row for row in fixed):
        raise UserError("invalidFilamentData")
    reserved = {valid_color(row["target"]) for row in fixed}
    fixed_source = [valid_color(row["source"]) for row in fixed]
    needed = count - len(reserved)
    if needed < 0:
        raise UserError("filamentLocks")
    if len(fixed) + needed > 9:
        raise UserError("filamentLockSlots")
    available = [color for color in dict.fromkeys(map(valid_color, candidates))
                 if color not in reserved and color not in fixed_source]
    if len(available) < needed:
        raise UserError("filamentShortage", needed, len(available))
    if not needed:
        return []
    # Sample actual colours and weight local edges so thin features can influence selection.
    if hasattr(outline,"artwork"):
        image=outline.artwork(image)
    sample = image.copy()
    sample.thumbnail((64, 64), Image.Resampling.NEAREST)
    pixels = lab(np.asarray(sample))
    edge = np.zeros(pixels.shape[:2], dtype=np.float32)
    visible = outline.coverage(sample.size, (inset, inset), border=inset)>0 if outline else None
    for axis in (0, 1):
        contrast = np.linalg.norm(np.diff(pixels, axis=axis), axis=-1)
        if outline:
            a,b = (visible[:-1],visible[1:]) if axis==0 else (visible[:,:-1],visible[:,1:])
            contrast *= a & b
        first, second = (edge[:-1], edge[1:]) if axis == 0 else (edge[:, :-1], edge[:, 1:])
        np.maximum(first, contrast, out=first)
        np.maximum(second, contrast, out=second)
    if outline:
        edge,pixels=edge[visible],pixels[visible]
    weights = (1 + np.minimum(edge, 60) / 20).ravel()
    pixels = pixels.reshape(-1, 3)
    fixed_cost = np.full(len(pixels), np.inf)
    palette = colors_lab(available)
    if fixed_source:
        fixed_cost = ciede2000(pixels[:, None], colors_lab(fixed_source)).min(axis=1)
    # Compute once in bounded batches. Squared error gives poorly represented colours more weight.
    costs = np.empty((len(available), len(pixels)), dtype=np.float32)
    for start in range(0, len(available), 32):
        costs[start:start + 32] = ciede2000(palette[start:start + 32, None], pixels) ** 2
    fixed_cost **= 2

    def best_addition(current, excluded):
        scores = np.empty(len(available))
        for start in range(0, len(available), 32):
            scores[start:start + 32] = np.minimum(costs[start:start + 32], current) @ weights
        scores[excluded] = np.inf
        return int(scores.argmin())

    chosen = []
    current = fixed_cost
    for _ in range(needed):
        index = best_addition(current, chosen)
        chosen.append(index)
        current = np.minimum(current, costs[index])
    # Try a replacement in each slot to improve the greedy solution.
    for slot in range(needed):
        rest = chosen[:slot] + chosen[slot + 1:]
        current = np.minimum(fixed_cost, costs[rest].min(axis=0)) if rest else fixed_cost
        chosen[slot] = best_addition(current, rest)
    return [available[i] for i in chosen]


def filament_operation(image, data, *, outline=None, inset=0):
    raw = data["candidates"]
    if not isinstance(raw, list) or len(raw) > 5000:
        raise UserError("invalidFilamentData")
    candidates = list(dict.fromkeys(map(valid_color, raw)))
    action = data["action"]
    if action == "adapt":
        fixed = data["fixed"]
        if not isinstance(fixed, list):
            raise UserError("invalidFilamentData")
        return {"colors": adapt_colors(image, data["count"], fixed, candidates, outline=outline, inset=inset)}
    if action == "match":
        return {"colors": match_colors(data["source"], data["target"], data["locked"], candidates)}
    if action == "rank":
        source = data["source"]
        if not isinstance(source, list) or not 1 <= len(source) <= 9:
            raise UserError("paletteRange")
        return {"distances": ciede2000(colors_lab(source)[:, None], colors_lab(candidates)).tolist()}
    raise UserError("unknownOperation")
