# Surgical kitting: an Isaac Sim storeroom for Viam

A storeroom and packing bench that run in the Viam simulation sandbox on the [`viam-labs:isaac-sim`](https://app.viam.com/module/viam-labs/isaac-sim) module.
Sealed surgical instruments lie loose in shelf bins. The task is to pick two orders, check every pouch, lay each in its pocket of a kit tray, then box and label the kits.

The repository holds the scene and the task: the scene files, the machine config, the tools that work the packing bench, and the score. It does not hold anything that does the picking; that is yours to add.

![The storeroom](docs/img/shelves.jpg)

## The task

Two orders are filled in one trip. Each names a kit:

| Kit | Name | Items, one of each |
|---|---|---|
| CTR-07 | Carpal tunnel pack | mcdonald, gauze, scalpel, stevens, catspaw, adson, halsey |
| MIN-08 | Minor ops pack | gillies, gauze, scalpel, stevens, mosquito, iris, halsey, adson |
| DRM-07 | Dermatology pack | gillies, gauze, scalpel, stevens, mosquito, halsey, adson |

1. **Pick.** For each item, take one sealed pouch from its bin. The pouches lie as they fell: crossed, tilted, some nearly buried.
2. **Check.** Read the pouch's code (under `scan-camera` on the cart, for example). It holds item, lot, expiry and serial: `CTP-3015/26K0917/X290610/S101`. Refuse a pouch that is the wrong item, expired, unreadable or already used, and put it in the red tote on the cart.
3. **Lay** a good pouch in its marked pocket of the order's tray. Two trays ride on the cart.
4. **Pack.** Bring the cart to the bench. Set the tray in the open carton and lay a cardboard insert on top.
5. **Close and label.** Shut the lid, press the shipping label on, read it back.

![A finished kit in its carton](docs/img/kit.jpg)

### What counts as done

`scripts/score.py` reads the poses in the scene and judges each order. The rules are in `kit/score.py`.

| Rule | Limit |
|---|---|
| contents | exactly one good pouch of each item of the kit, nothing else, none expired, no serial number used twice |
| each pouch in its pocket | label up, within the pocket's play + 1 mm, turned under 3 degrees (either way round), tilted under 2, height within -2 to +15 mm of the tray's underside |
| tray in a carton | centre within 20 mm of the carton's, standing on its floor |
| insert seated | height within -4 to +1 mm of the seat, offset under 3 mm, lean under 1.6 degrees |
| lid shut and tucked | lid under 1.5 degrees, flap folded in past 75 |
| label on this carton | within 5 mm of the middle of the lid, 4 mm in height |

`scripts/bench.py read:1` reads the label back with a camera and holds it against the order in the carton. The score judges where things lie, not how they got there.

## What is in the scene

![Picking bins](docs/img/aisle.jpg)

- **Two aisles of shelving**, full of bins and cases. Ten bins hold loose pouches you can pick; the rest is scenery that does not move.

| Bin | Item | Reference | Pouch |
|---|---|---|---|
| 1L1H2 | Scalpel No 3 handle, No 15 blade | CTP-3015 | 170 x 57 mm, 25 g |
| 1L2L2 | Kilner catspaw retractor | CTP-2150 | 210 x 57 mm, 30 g |
| 1L3L2 | Iris scissors straight 10 cm | CTP-5140 | 130 x 57 mm, 20 g |
| 1R1L2 | Adson forceps 12 cm | CTP-6120 | 150 x 57 mm, 22 g |
| 1R2H2 | Halsey needle holder 13 cm | CTP-7130 | 165 x 57 mm, 32 g |
| 1R3H2 | McDonald dissector 19 cm | CTP-1190 | 230 x 57 mm, 30 g |
| 2L1H2 | Gauze 5 x 5 cm, 5 pcs | CTP-4050 | 75 x 57 mm, 8 g |
| 2L3L2 | Gillies skin hook fine 18 cm | CTP-2310 | 220 x 57 mm, 18 g |
| 2R1L2 | Stevens tenotomy scissors 11 cm | CTP-5110 | 140 x 57 mm, 25 g |
| 2R2H2 | Mosquito forceps curved 13 cm | CTP-7210 | 165 x 57 mm, 28 g |

  A bin's name is aisle, side, bay and level: `1L2L2` is aisle 1, left, bay 2, level L2. Dimensions and bin places are in `kit/scene.json`.
- **Stock** of about 100 pouches, laid from settled piles, 2 to 14 in a bin. With some seeds a bin is nearly empty. `orders.json` lists every pouch: name, item and code.
- **Cart** with two kit trays, a red tote and `scan-camera`, which rides on the cart. It is a loose object of 25 kg on the floor.
- **Packing bench:** two open cartons on a roller lane, a stack of cardboard inserts, a label press.

![The packing bench](docs/img/bench.jpg)

The module moves fixed machinery through its `arm` and `gripper` models. `RobotClient` in the scripts is the Viam SDK's name for a connection to any machine. These are the components:

| Component | What |
|---|---|
| `sim-world` | the world; its commands move and read objects |
| `carton-1-lid`, `carton-2-lid` | two joints each: lid (104 open, 0 shut), tuck flap (98 folded) |
| `carton-1-slide`, `carton-2-slide` | the carton's travel along the lane |
| `label-press`, `label-press-vacuum` | the stamp, and the pad that carries the label down |
| `carton-1-glue`, `carton-2-glue` | the label's adhesive |
| `scan-camera` | on the cart, 2592 x 1944 |
| `label-check-camera`, `label-check-camera-2` | read the label back |
| `shelves-`, `aisle-1-`, `aisle-2-`, `bench-`, `label-`, `lane-camera` | views |

Axes: x along the aisles, z up, metres.

## Run it

You need a Viam account, the [`viam` CLI](https://docs.viam.com/dev/tools/cli/) logged in, and Python 3.10 or newer.

1. Create a machine in the Viam app. Make a key for the scripts and set up Python:

   ```sh
   viam machines api-key create --machine-id <machine id> --name scripts
   export VIAM_API_KEY_ID=<key id> VIAM_API_KEY=<key value>
   python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
   ```

2. Give the machine its config, `machine.json`. Paste it in the app (CONFIGURE, JSON mode, save; then `export VIAM_ADDRESS=` the address on the CONNECT tab), or:

   ```sh
   .venv/bin/python scripts/set_config.py --machine-id <machine id>
   ```

   The script prints an `export VIAM_ADDRESS=...` line; run it.
3. Start the simulation from the machine's page, then wait until everything answers:

   ```sh
   .venv/bin/python scripts/check_ready.py
   ```

4. See a finished order without picking anything. The first command sets a kit down by hand; the others work the bench and judge the result:

   ```sh
   .venv/bin/python scripts/place_kit.py --order 1 --carton 1
   .venv/bin/python scripts/bench.py close:1 label:1 read:1
   .venv/bin/python scripts/score.py --order 1
   ```

Stop the simulation from the machine's page when you are done; it is billed by the minute. `CLAUDE.md` has the same steps for a Claude session, with the checks to make after each one.

## Change the orders and the stock

```sh
.venv/bin/python scripts/build_config.py --orders DRM-07,CTR-07 --seed 7 --faults expired,duplicate
```

This writes `machine.json` and `orders.json`. Give the machine the new config, then stop and start the simulation. The same seed gives the same stock.

| Fault | What is wrong |
|---|---|
| `expired` | the top pouch of bin 1R1L2 is past its date |
| `wrong` | a pouch of another item lies on top in 1R2H2 |
| `duplicate` | the top two pouches in 1L1H2 carry the same serial number |
| `unreadable` | the top pouch in 2R1L2 has a spoiled code |
| `short` | one pouch left in 2L1H2 |
| `empty` | none left in 1L2L2: orders that need it cannot be finished |

Expiry dates are judged as of 2026-12-23.

## Things to know before you write your program

- **`orders.json` knows every code.** It is the answer sheet for the score. Read codes with a camera if you want the task to be honest.
- **A pose read is one request.** The server refuses more than 100 at once; `kit/client.py` sends 20 at a time.
- **Lower the lid gently.** A lid sent to its target in one jump slams and shoves the insert about 10 mm. `bench.py close` takes about four seconds. Roll an empty carton to the packing place before you fill it: rolling an open, loaded one shifts the insert. To open a carton again use `bench.py open`, which eases the flap out first; a flap left tucked lifts the insert out.
- **The first pictures after a pause can be old ones.** A camera sleeps until it is read. `kit/client.py` reads it for a second and keeps the last picture.
- **Leave texture streaming off** (it is off in `machine.json`). With it on we once saw labels drawn black.
- **Changing objects or the world's settings needs a stop and start.** `sim-world` answers `{"command": "reset"}`, which puts everything back to its start.
- A picture can come out smeared: it happened once in the trials, and the cause is not known. Read the camera again before you rely on small print.

## Measured in the sandbox

2026-12-29, module 0.0.8. The full list, with what was not tested, is in `docs/sandbox-test.md`.

| Check | Result |
|---|---|
| Starts | 3 of 3, all components ready: two with this stock, one with planted faults |
| Piles | every pouch within 0.9 mm of its stored place; none moved while the label press worked |
| `scan-camera` | read 10 of 10 pouches set down in front of it, one of each item |
| Lid shut over a full kit | 5 of 5, insert still seated |
| Both orders laid by hand, boxed and labelled | 2 of 2 judged ready to ship, both labels read back |
| Wrong kits and wrong packing | 10 of 10 refused |
| Real-time factor | 1.00, and 0.99 while a camera is read |

## Limits

- Pouches are rigid: they do not bend, and their film does not crinkle.
- The label's adhesive and the vacuum pad hold or do not hold; there is nothing in between.
- Cameras are ideal: no lens distortion, noise or motion blur.
- The rest of the stock is scenery. Only the ten bins above can be picked from.
- The scene files are shipped as built. The code that drew them is not in this repository, so changing the room means editing the USD files. `scripts/pack_assets.py` packs a changed scene for your own organization.

## Files

| Path | What |
|---|---|
| `machine.json`, `orders.json` | the machine config, and the orders and stock that belong to it |
| `assets/` | the scene files and textures |
| `kit/scene.json`, `kit/piles.json` | dimensions, kits, bins; settled piles |
| `kit/stock.py`, `kit/score.py`, `kit/client.py` | orders and stock; the rules; connection helpers |
| `scripts/set_config.py`, `scripts/check_ready.py`, `scripts/stills.py` | give a machine its config; check it after a start; save pictures |
| `scripts/bench.py`, `scripts/score.py` | work the packing bench; judge the orders |
| `scripts/place_kit.py` | set a finished or a faulty kit down by hand |
| `scripts/build_config.py`, `scripts/pack_assets.py` | other orders and stock; pack the scene files |
| `scripts/trials/` | the scripts behind `docs/sandbox-test.md` |
| `tests/` | checks that need no simulator: `pip install -r requirements-build.txt`, then `python -m pytest tests` |

## Licence

Apache 2.0. See `NOTICE` and `docs/licences.md`.
