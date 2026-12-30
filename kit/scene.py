"""The scene's dimensions and small pose helpers. Metres and degrees; z is up. The numbers are in scene.json, the settled piles in piles.json."""
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DATA = json.loads((HERE / "scene.json").read_text())
ITEMS, KITS, BINS = DATA["items"], DATA["kits"], DATA["bins"]


def piles():
    """bin -> list of piles; a pile is a list of [x, y, z, qw, qx, qy, qz] in the world, in the order the pouches fell in (the last ones lie on top)."""
    return json.loads((HERE / "piles.json").read_text())


def rotation(q):
    """3 x 3 matrix of a quaternion (w, x, y, z)."""
    w, x, y, z = np.asarray(q, float) / np.linalg.norm(q)
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def yaw(q):
    """Turn about the vertical, degrees."""
    r = rotation(q)
    return math.degrees(math.atan2(r[1, 0], r[0, 0]))


def tilt(q):
    """Lean of the thing's own z axis against the vertical, degrees."""
    return math.degrees(math.acos(min(1.0, max(-1.0, rotation(q)[2, 2]))))


def relative(p, q, base_p, base_q):
    """A pose seen from another: (position, 3 x 3 matrix) in the axes of the base, as plain lists."""
    b = rotation(base_q)
    return (b.T @ (np.asarray(p, float) - np.asarray(base_p, float))).tolist(), (b.T @ rotation(q)).tolist()


def quat_z(deg):
    return [math.cos(math.radians(deg) / 2), 0.0, 0.0, math.sin(math.radians(deg) / 2)]


def carton_at(number, slide_m):
    """World x, y of the middle of carton 1 or 2 with its slide at slide_m. Each carton counts from the place where it waits."""
    c = DATA["carton"]
    along = math.radians(c["heading_deg"] + 90)      # the lane runs along the carton's length
    d = slide_m - (number - 1) * c["gap"]
    return c["centre"][0] + d * math.cos(along), c["centre"][1] + d * math.sin(along)
