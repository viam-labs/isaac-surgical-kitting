"""Test helper: sets a finished kit down by hand, to show that the end state can be reached and that the score notices mistakes.
usage: python3 scripts/place_kit.py [--order 1] [--carton 1] [--bad CASE] [--no-insert] [--reset]
Lays the order's pouches into its tray inside the open carton (roll the carton to the packing place first: an open, loaded carton must not be rolled), then the insert on top. Close and label with scripts/bench.py.
--reset puts the whole scene back to its start first.
--bad: missing (one pouch left out), extra (one too many), wrong (another item in a pocket), expired, twice (its scalpel's twin, with the same serial number, lies in the other order's tray),
       tilted (a pouch lies on a rib)
expired and twice need stock built with --faults expired,duplicate."""
import argparse
import asyncio
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from kit.client import GAP, Scene, job  # noqa: E402
from kit.scene import DATA, KITS, carton_at, yaw  # noqa: E402
from kit.stock import TODAY, parse  # noqa: E402

CARTON, TRAY = DATA["carton"], DATA["tray"]


def spare(usable, item):
    """A pouch that neither order uses."""
    if len(usable[item]) < 3:
        raise SystemExit(f"this stock has no third {item} for this case: build it with another --seed")
    return usable[item][-3]


def choose(j, order, bad):
    """item -> prop of the pouch to use, and one more to lay on top."""
    usable, seen = {}, set()
    for units in j["stock"].values():
        for u in units:
            v = parse(u["code"])
            if v and v[0] == u["item"] and v[2] >= TODAY and u["code"] not in seen:
                usable.setdefault(u["item"], []).append(u["prop"])
                seen.add(u["code"])
    n = j["orders"].index(order)
    pockets = list(KITS[order["kit"]]["pockets"])
    few = [k for k in pockets if len(usable.get(k, [])) <= n]
    if few:
        raise SystemExit(f"not enough good units of {', '.join(few)} in this stock: this order cannot be finished")
    good = {k: usable[k][-1 - n] for k in pockets}                 # the second order takes the next one down
    if bad == "missing":
        good.pop(pockets[0])
    elif bad == "wrong":
        good["scalpel"] = spare(usable, "stevens")
    elif bad == "expired":
        good["adson"] = "x_expired"
    elif bad == "twice":
        good["scalpel"] = next(u["prop"] for us in j["stock"].values() for u in us if u["code"] == DATA["fault_units"]["duplicate"]["code"] and u["prop"] != "x_duplicate")
    return good, spare(usable, "gauze") if bad == "extra" else None


async def main(a):
    j, s = job(), await Scene.connect()
    order = j["orders"][a.order - 1]
    known = {u["prop"] for us in j["stock"].values() for u in us}
    good, extra = choose(j, order, a.bad)
    missing = [p for p in (*good.values(), extra, "x_duplicate" if a.bad == "twice" else None) if p and p not in known]
    if missing:
        raise SystemExit(f"{', '.join(missing)} is not in this stock: build it with --faults expired,duplicate")
    if a.reset:
        await s.cmd("reset")
        await s.rest(1)
    x, y = carton_at(a.carton, (await s.slides(len(j["orders"])))[a.carton])
    lid = (await s.joints(f"carton-{a.carton}-lid"))[0]
    if lid < 90 or math.dist((x, y), CARTON["centre"]) > (.005 if a.carton == 1 else GAP + .005):
        raise SystemExit(f"carton {a.carton} must be open and waiting or at the packing place: python3 scripts/bench.py open:{a.carton}")
    h, floor = math.radians(CARTON["heading_deg"]), CARTON["floor"]

    def spot(vx, vy):
        return x + math.cos(h) * vx - math.sin(h) * vy, y + math.sin(h) * vx + math.cos(h) * vy
    await s.cmd("pause")
    await s.put(order["tray"], (x, y, floor + .0008), CARTON["heading_deg"])
    for item, prop in good.items():
        k = KITS[order["kit"]]["pockets"][item]
        dx = .008 if a.bad == "tilted" and item == "gauze" else 0.0      # half on the rib
        await s.put(prop, (*spot(k["x"] + dx, k["y"]), floor + TRAY["floor"] + (.012 if dx else .0015)), CARTON["heading_deg"])
    if extra:
        k = KITS[order["kit"]]["pockets"]["gauze"]
        await s.put(extra, (*spot(k["x"], k["y"]), floor + TRAY["floor"] + .016), CARTON["heading_deg"])
    if a.bad == "twice":
        other = j["orders"][2 - a.order]
        (tx, ty, tz), q = await s.pose(other["tray"])
        k, t = KITS[other["kit"]]["pockets"]["scalpel"], math.radians(yaw(q))
        await s.put("x_duplicate", (tx + math.cos(t) * k["x"] - math.sin(t) * k["y"], ty + math.sin(t) * k["x"] + math.cos(t) * k["y"], tz + TRAY["floor"] + .0015), yaw(q))
    if not a.no_insert:
        await s.cmd("play")
        await s.rest(1)
        await s.put(f"insert{a.order}", (*spot(0, 0), DATA["insert"]["seat"] + .004), CARTON["heading_deg"])
    await s.cmd("play")
    await s.rest(1.5)
    print(f"{order['id']} lies in carton {a.carton}:", ", ".join(good.values()), f"+ {extra}" if extra else "")
    await s.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--order", type=int, default=1, choices=(1, 2))
    ap.add_argument("--carton", type=int, default=1, choices=(1, 2))
    ap.add_argument("--bad", default="", choices=("", "missing", "extra", "wrong", "expired", "twice", "tilted"))
    ap.add_argument("--reset", action="store_true")
    ap.add_argument("--no-insert", action="store_true")
    asyncio.run(main(ap.parse_args()))
