"""No simulator needed: python3 -m pytest tests"""
import json
import math
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import build_config  # noqa: E402
from kit import score as sc  # noqa: E402
from kit import stock as st  # noqa: E402
from kit.scene import DATA, KITS, carton_at, quat_z  # noqa: E402

TRAY = ((-.94, .34, DATA["carton"]["floor"]), quat_z(90))


def lay(kit, item, dx=0.0, dy=0.0, up=0.0, turn=0.0, lean=0.0):
    k = KITS[kit]["pockets"][item]
    vx, vy = k["x"] + dx, k["y"] + dy
    a, b = math.radians(90 + turn) / 2, math.radians(lean) / 2
    q = (math.cos(a) * math.cos(b), math.cos(a) * math.sin(b), math.sin(a) * math.sin(b), math.sin(a) * math.cos(b))
    return (TRAY[0][0] - vy, TRAY[0][1] + vx, TRAY[0][2] + DATA["tray"]["floor"] + up), q


@pytest.mark.parametrize("kit", KITS)
def test_every_pocket_takes_its_item(kit):
    for item in KITS[kit]["pockets"]:
        assert sc.in_pocket(kit, item, lay(kit, item), TRAY)[0]
        assert sc.in_pocket(kit, item, lay(kit, item, turn=180), TRAY)[0]
        assert not sc.in_pocket(kit, item, lay(kit, item, dx=.008), TRAY)[0]
        assert not sc.in_pocket(kit, item, lay(kit, item, lean=5), TRAY)[0]
        assert not sc.in_pocket(kit, item, lay(kit, item, turn=5), TRAY)[0]
        assert not sc.in_pocket(kit, item, lay(kit, item, lean=180), TRAY)[0]      # label down


@pytest.mark.parametrize("seed", range(1, 30))
def test_stock_can_fill_both_orders(seed):
    s = st.stock(seed)
    codes = [u["code"] for us in s.values() for u in us]
    assert all(len(us) >= 2 for us in s.values()) and len(set(codes)) == len(codes)
    assert all(st.parse(c)[2] > st.TODAY for c in codes)


def unit(s, item, i=-1):
    return next(us for n, us in s.items() if st.BINS[n] == item)[i]


def test_contents_rule():
    s = st.stock(3, ("expired", "duplicate", "unreadable", "wrong"))
    codes = {u["prop"]: u["code"] for us in s.values() for u in us}
    kit = "CTR-07"
    first = {i: next(u["prop"] for us in s.values() for u in us if u["item"] == i and not u["prop"].startswith("x_")) for i in KITS[kit]["pockets"]}
    good = list(first.values())
    assert sc.contents(kit, good, codes)[0]
    assert not sc.contents(kit, good[1:], codes)[0]
    assert not sc.contents(kit, [*good, "iris_1"], codes)[0]
    assert not sc.contents(kit, [*(v for k, v in first.items() if k != "adson"), "x_expired"], codes)[0]
    assert not sc.contents(kit, [*(v for k, v in first.items() if k != "stevens"), "x_unreadable"], codes)[0]
    assert not sc.contents(kit, good, codes, used=[codes[good[0]]])[0]
    twin = DATA["fault_units"]["duplicate"]["code"]
    assert sum(c == twin for c in codes.values()) == 2


def test_insert_lid_and_label():
    seat = DATA["insert"]["seat"]
    assert sc.insert_seated(((-.94, .34, seat - .002), quat_z(90)), TRAY)[0]
    assert not sc.insert_seated(((-.94, .34, seat + .0018), quat_z(90)), TRAY)[0]      # a forced bad seat measured in the sim
    assert not sc.insert_seated(((-.936, .34, seat - .002), quat_z(90)), TRAY)[0]
    assert sc.lid_shut(-.74, 97.95)[0] and not sc.lid_shut(12, 97)[0] and not sc.lid_shut(-.7, 40)[0]
    top = DATA["carton"]["lid_top"]
    for n in (1, 2):
        slide = DATA["carton"]["gap"] * (n - 1) + DATA["press"]["travel"]
        assert math.dist(carton_at(n, slide), DATA["press"]["centre"]) < 1e-4
        assert sc.label_on(((*DATA["press"]["centre"], top), quat_z(90)), n, slide)[0]
    assert not sc.label_on(((*DATA["press"]["centre"], top), quat_z(90)), 1, .2)[0]
    assert sc.tray_in_carton(TRAY, {1: 0.0, 2: 0.0}) == 1


def test_config_is_complete():
    cfg, job = build_config.config(["CTR-07", "MIN-08"], 1, ("expired",))
    names = [c["name"] for c in cfg["components"]]
    assert len(set(names)) == len(names)
    for c in cfg["components"]:
        assert set(c.get("depends_on", [])) <= set(names)
    for path in re.findall(r"\$\{[^}]+\}/([^\"]+)", json.dumps(cfg)):
        assert (ROOT / "assets" / path).is_file(), path


def test_assets_are_whole():
    for f in (ROOT / "assets/scene").iterdir():
        text = f.read_text()
        assert not re.search(r"/home/|/Users/|/opt/|/tmp/|[a-z]+://", text), f.name
        for ref in re.findall(r"@(\.\.?/[^@]+)@", text):
            assert (f.parent / ref).resolve().is_file(), (f.name, ref)
