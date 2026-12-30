"""Write the machine config and the job for it.
usage: python3 scripts/build_config.py [--orders CTR-07,MIN-08] [--seed 1] [--faults expired,duplicate] [--out machine.json] [--job orders.json]
Kits: CTR-07, MIN-08, DRM-07. Faults: expired, wrong, duplicate, unreadable, short, empty. The stock lies the same way for the same seed.
--org and --package name another archive with the scene files (see scripts/pack_assets.py)."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from kit import stock as st  # noqa: E402
from kit.scene import DATA, ITEMS, quat_z  # noqa: E402

PUBLIC_ORG, PACKAGE, VERSION, MODULE = "5abeed3c-7781-4841-997c-21dacf8f9837", "surgical-kitting-assets", "1.0.0", "0.0.8"
# The first setting makes every printed label load in full before the first picture; the others keep the clear film of the pouches clear.
RENDER = {"/rtx-transient/resourcemanager/enableTextureStreaming": False, "/rtx/translucency/worldEps": 0.00001, "/rtx/translucency/maxRefractionBounces": 8,
          "/rtx/post/aa/op": 4, "/rtx/directLighting/sampledLighting/autoEnable": False, "/rtx/directLighting/sampledLighting/enabled": False}
VIEWS = {"wide-cam": "shelves-camera", "aisle1-cam": "aisle-1-camera", "aisle2-cam": "aisle-2-camera", "pack-cam": "bench-camera", "label-cam": "label-camera", "lane-cam": "lane-camera"}


def mm(p):
    return dict(zip("xyz", (round(1000 * v, 1) for v in p)))


def props(orders, stock, scene):
    def usd(name, file, mass, position, quat):
        return dict(name=name, type="usd", usd_path=f"{scene}/{file}.usda", mass=mass, position=[round(v, 5) for v in position], orientation_wxyz=[round(v, 6) for v in quat])
    out = []
    for units in stock.values():
        for u in units:
            x, y, z, *q = u["pose"]
            out.append(usd(u["prop"], u["prop"], ITEMS[u["item"]]["mass"], (x, y, z + .0002), q))
    cart, tray, ins, press, carton = (DATA[k] for k in ("cart", "tray", "insert", "press", "carton"))
    out.append(usd("cart", "cart", cart["mass"], cart["position"], quat_z(0)))
    for i, o in enumerate(orders):
        out.append(usd(o["tray"], f"tray_{o['kit']}_{i + 1}", tray["mass"], tray["on_cart"][i], tray["quat"]))
        out.append(usd(o["label"], f"label_{o['kit']}_{i}", press["label_mass"], press["labels"][i], carton["quat"]))
    for i, p in enumerate(ins["pile"]):
        out.append(usd(f"insert{i + 1}", "insert", ins["mass"], p, carton["quat"]))
    return out


def components(orders, stock, scene):
    world, cart, carton = {"world": "sim-world"}, DATA["cart"], DATA["carton"]

    def part(name, kind, attributes, depends=(), frame=None):
        c = dict(name=name, api=f"rdk:component:{kind}", model=f"viam-labs:isaac-sim:{'world' if kind == 'generic' else kind}", attributes=attributes)
        if depends:
            c["depends_on"] = list(depends)
        if frame:
            c["frame"] = frame
        return c

    def camera(name, at, to, fov, width=1920, height=1080):
        return part(name, "camera", {**world, "target": [round(v, 4) for v in to], "width": width, "height": height, "fov_deg": fov}, frame={"parent": "world", "translation": mm(at)})
    out = [part("sim-world", "generic", {
        "headless": True, "livestream": False, "usd_stage": f"{scene}/room.usda", "dome_light": False, "lighting": {"lights": []}, "kit_settings": RENDER, "real_time": True,
        "physics_dt": 1 / 120, "rendering_dt": 1 / 15, "camera_idle_sec": 0.5, "boot_timeout_sec": 600, "world_state_store": "", "props": props(orders, stock, scene)})]
    # It rides on the cart, so its place is given on the cart and not in the world.
    out.append(part("scan-camera", "camera", {
        **world, "parent_prim": "/World/cart", "local_position": cart["scan_lens"], "local_orientation_wxyz": cart["scan_quat"], "local_camera_axes": "ros",
        "width": cart["scan_picture"][0], "height": cart["scan_picture"][1], "fov_deg": cart["scan_fov"]}))
    # The module moves fixed machinery through its arm and gripper models: a hinge, a roller lane and a press here.
    for i in range(len(orders)):
        n, prim = i + 1, f"/World/carton{i + 1}"
        out.append(part(f"carton-{n}-lid", "arm", {
            **world, "usd_path": f"{scene}/carton{i}.usda", "prim_path": prim, "fixed_base_link": "rail", "joint_names": ["lid_joint", "tuck_joint"], "end_effector_prim": f"{prim}/lid",
            "initial_joint_positions_deg": [carton["lid_open"], carton["tuck"]], "drive_stiffness": [1.0, 0.3], "drive_damping": [0.05, 0.01]}))
        out.append(part(f"carton-{n}-slide", "arm", {**world, "prim_path": prim, "joint_names": ["box_slide"], "end_effector_prim": f"{prim}/carton"}, [f"carton-{n}-lid"]))
        out.append(part(f"carton-{n}-glue", "gripper", {
            **world, "arm": f"carton-{n}-lid", "asset": "suction", "suction_backend": "weld", "parent_prim": f"{prim}/lid", "local_position": carton["glue_at"],
            "cup_radius_m": 0.01, "cup_height_m": 0.001, "reach_m": 0.003}, [f"carton-{n}-lid"]))
    out.append(part("label-press", "arm", {**world, "usd_path": f"{scene}/labeller.urdf", "prim_path": "/World/labeller", "urdf_fix_base": True, "joint_names": ["tamp_joint"], "end_effector_prim": "/World/labeller/tamp"}))
    out.append(part("label-press-vacuum", "gripper", {
        **world, "arm": "label-press", "asset": "suction", "suction_backend": "weld", "parent_prim": "/World/labeller/tamp", "local_position": [0, 0, 0.022],
        "local_orientation_rpy_deg": [180, 0, 0], "cup_radius_m": 0.01, "cup_height_m": 0.02, "reach_m": 0.004}, ["label-press"]))
    x, y = DATA["press"]["centre"]
    x, top = x + .15, carton["lid_top"]                # a carton stops here to have its label read
    out.append(camera("label-check-camera", (x, y + .60, top + .85), (x, y, top), 13, 1600, 1200))
    out.append(camera("label-check-camera-2", (x, y + .87, top + 1.23), (x, y, top), 9, 1600, 1200))
    return out + [camera(VIEWS[n], c["at"], c["to"], c["fov"]) for n, c in DATA["cameras"].items()]


def config(kits, seed=1, faults=(), org=PUBLIC_ORG, package=PACKAGE, version=VERSION):
    orders, stock = st.orders(kits), st.stock(seed, faults)
    cfg = dict(
        modules=[dict(type="registry", name="isaac-sim", module_id="viam-labs:isaac-sim", version=MODULE, first_run_timeout="2h0m0s")],
        packages=[dict(name=package, package=f"{org}/{package}", type="archive", version=version)],
        components=components(orders, stock, "${packages.archive.%s}/scene" % package))
    job = dict(orders=orders, seed=seed, faults=list(faults), today=str(st.TODAY), stock={n: [dict(prop=u["prop"], item=u["item"], code=u["code"]) for u in us] for n, us in stock.items()})
    return cfg, job


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--orders", default="CTR-07,MIN-08")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--faults", default="")
    ap.add_argument("--out", default=str(ROOT / "machine.json"))
    ap.add_argument("--job", default=str(ROOT / "orders.json"))
    ap.add_argument("--org", default=PUBLIC_ORG)
    ap.add_argument("--package", default=PACKAGE)
    ap.add_argument("--version", default=VERSION)
    a = ap.parse_args()
    names = [f for f in a.faults.split(",") if f]
    assert all(f in DATA["faults"] for f in names), f"faults are {', '.join(DATA['faults'])}"
    c, j = config(a.orders.split(","), a.seed, names, a.org, a.package, a.version)
    Path(a.out).write_text(json.dumps(c, indent=1) + "\n")
    Path(a.job).write_text(json.dumps(j, indent=1) + "\n")
    print(a.out, len(c["components"]), "components,", len(c["components"][0]["attributes"]["props"]), "props;", a.job, ", ".join(o["id"] for o in j["orders"]))
