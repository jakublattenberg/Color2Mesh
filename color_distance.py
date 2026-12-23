"""Vectorized CIEDE2000 for D65 CIELAB values and unit parametric factors."""

import numpy as np


def ciede2000(first, second):
    # Formula and hue boundary conventions from Sharma, Wu and Dalal (2005).
    l1, a1, b1 = np.moveaxis(np.asarray(first, dtype=float), -1, 0)
    l2, a2, b2 = np.moveaxis(np.asarray(second, dtype=float), -1, 0)
    chroma = ((np.hypot(a1, b1) + np.hypot(a2, b2)) / 2) ** 7
    correction = 1.5 - .5 * np.sqrt(chroma / (chroma + 25 ** 7))
    a1, a2 = a1 * correction, a2 * correction
    c1, c2 = np.hypot(a1, b1), np.hypot(a2, b2)
    h1 = np.degrees(np.arctan2(b1, a1)) % 360
    h2 = np.degrees(np.arctan2(b2, a2)) % 360
    neutral = (c1 * c2) == 0
    dh = h2 - h1
    dh = np.where(neutral, 0, np.where(dh > 180, dh - 360, np.where(dh < -180, dh + 360, dh)))
    hue_sum = h1 + h2
    hue = np.where(neutral, hue_sum, np.where(
        abs(h1 - h2) <= 180, hue_sum / 2, (hue_sum + np.where(hue_sum < 360, 360, -360)) / 2,
    ))
    light = ((l1 + l2) / 2 - 50) ** 2
    c = (c1 + c2) / 2
    t = (1 - .17 * np.cos(np.radians(hue - 30)) + .24 * np.cos(np.radians(2 * hue))
         + .32 * np.cos(np.radians(3 * hue + 6)) - .20 * np.cos(np.radians(4 * hue - 63)))
    dl = (l2 - l1) / (1 + .015 * light / np.sqrt(20 + light))
    dc = (c2 - c1) / (1 + .045 * c)
    dh = 2 * np.sqrt(c1 * c2) * np.sin(np.radians(dh / 2)) / (1 + .015 * c * t)
    rotation = -2 * np.sqrt(c ** 7 / (c ** 7 + 25 ** 7)) * np.sin(
        np.radians(60 * np.exp(-((hue - 275) / 25) ** 2))
    )
    return np.sqrt(np.maximum(0, dl ** 2 + dc ** 2 + dh ** 2 + rotation * dc * dh))
