"""What counts as done. Every rule takes measured poses and returns (passed, details). The limits lie outside everything seen in good runs."""
import math

from kit.scene import DATA, KITS, carton_at, relative, tilt
from kit.stock import TODAY, parse

TRAY, CARTON, INSERT = DATA["tray"], DATA["carton"], DATA["insert"]


def _turn(m):
    return math.degrees(math.remainder(math.atan2(m[1][0], m[0][0]), math.pi))      # a pouch may lie either way round


def in_pocket(kit, item, unit, tray):
    """The pouch lies flat in its pocket, label up: within the pocket's play + 1 mm, turned under 3 degrees, tilted under 2."""
    k = KITS[kit]["pockets"][item]
    v, m = relative(*unit, *tray)
    dx, dy = v[0] - k["x"], v[1] - k["y"]
    a, b, c, d = k["play"]
    lean = math.degrees(math.acos(min(1.0, max(-1.0, m[2][2]))))
    ok = -a - .001 < dx < b + .001 and -c - .001 < dy < d + .001 and abs(_turn(m)) < 3 and lean < 2 and -.002 < v[2] < .015
    return ok, dict(dx_mm=1000 * dx, dy_mm=1000 * dy, turn=_turn(m), tilt=lean, height_mm=1000 * v[2])


def units_in(tray, units):
    """Names of the pouches that lie in or over the tray."""
    out = []
    for name, pose in units.items():
        v, _ = relative(*pose, *tray)
        if abs(v[0]) < CARTON["width"] / 2 and abs(v[1]) < CARTON["length"] / 2 and -.02 < v[2] < .09:
            out.append(name)
    return out


def contents(kit, names, codes, used=()):
    """Exactly one good unit of each item of the kit, nothing else, none expired, no serial number used twice. `codes`: prop -> code from orders.json.
    `used`: codes that are in other cartons."""
    got = {n: parse(codes[n]) for n in names}
    bad = {n: "unreadable" for n, v in got.items() if v is None}
    bad.update({n: "expired" for n, v in got.items() if v and v[2] < TODAY})
    items = sorted(v[0] for v in got.values() if v)
    serials = [codes[n] for n in names] + list(used)
    twice = sorted({s for s in serials if s and serials.count(s) > 1})
    want = sorted(KITS[kit]["pockets"])
    return items == want and not bad and not twice, dict(missing=sorted(set(want) - set(items)), strange=sorted(set(items) - set(want)), count=len(names), bad=bad, serial_twice=twice)


def insert_seated(insert, tray):
    """The cardboard insert lies on the kit: its height within -4 to +1 mm of the seat, offset under 3 mm, lean under 1.6 degrees."""
    v, _ = relative(*insert, *tray)
    up, lean = v[2] - TRAY["floor"], tilt(insert[1])
    return -.004 < up < .001 and math.hypot(v[0], v[1]) < .003 and lean < 1.6, dict(up_mm=1000 * up, off_mm=1000 * math.hypot(v[0], v[1]), lean=lean)


def lid_shut(lid_deg, tuck_deg):
    return lid_deg < 1.5 and tuck_deg > 75, dict(lid_deg=lid_deg, tuck_deg=tuck_deg)


def tray_in_carton(tray, slides):
    """Number of the carton that holds the tray, or None. `slides`: carton number -> its slide's position in metres."""
    for n, s in slides.items():
        x, y = carton_at(n, s)
        if math.hypot(tray[0][0] - x, tray[0][1] - y) < .02 and 0 <= tray[0][2] - CARTON["floor"] + .002 < .01:
            return n
    return None


def label_on(label, number, slide):
    """The label lies on the lid of carton `number`: within 5 mm of the middle of the lid, within 4 mm of its top."""
    x, y = carton_at(number, slide)
    off, up = math.hypot(label[0][0] - x, label[0][1] - y), label[0][2] - CARTON["lid_top"]
    return off < .005 and abs(up) < .004, dict(off_mm=1000 * off, up_mm=1000 * up)
