# What was tested in the sandbox

2026-12-29, module `viam-labs:isaac-sim` 0.0.8, in the Viam simulation sandbox, with a private copy of the scene files in `assets/`. The scripts are in `scripts/trials/` unless another path is given.

## Stock as in `machine.json` (`--orders CTR-07,MIN-08 --seed 1`), one start

| Check | Script | Result |
|---|---|---|
| Start | `scripts/check_ready.py` | 18 of 18 components answer, all 109 props within 3 mm of their start |
| The commands of the README, step 4 | `place_kit.py`, `bench.py`, `score.py` in `scripts/` | label on and read back, order judged ready to ship |
| Piles lie still | `settle.py` | 101 pouches: at 54 s the farthest is 0.9 mm from its stored place; nothing moved between 28 and 54 s |
| Piles lie still while the label press holds a label and moves | `piles_while_held.py` | 69 s: none of 101 pouches and 3 inserts moved by 0.01 mm |
| `scan-camera` reads the pouches | `scan_code.py` | 10 of 10, one pouch of each item, set down by hand in the spot the camera looks at |
| `scan-camera` rides on the cart | `cart_camera.py` | cart moved 0.5 m and back: the trays keep their place in the picture, the floor changes and comes back |
| Lid over a full kit, insert laid afresh each time | `lid.py` | 5 of 5 shut, insert seated before and after |
| The same without laying the insert again | `lid.py --keep` | 5 of 5 |
| Both orders laid by hand, boxed, labelled, read back | `two_orders.py` | both labels stay on and read right, score 2 of 2 |
| The score refuses wrong packing | `two_orders.py` | 3 of 3: labels swapped, label 20 mm off, flap left out |
| Speed | `speed.py` | real-time factor 1.00 with the cameras asleep, 0.99 with one 1920 x 1080 camera read 4.7 times a second |

## Stock with `--faults expired,duplicate`, a second start

| Check | Script | Result |
|---|---|---|
| Start | `scripts/check_ready.py` | 18 of 18 components, 109 of 109 props |
| The score takes a good kit and refuses a wrong one | `bad_kits.py` | good kit taken; 7 of 7 wrong ones refused, each for its own reason: one missing, one too many, wrong item, expired, serial number used twice, tilted pouch, no insert |

## The public scene package, a third start

A machine in another organization, with `machine.json` as committed, downloaded `surgical-kitting-assets` 1.0.0. 18 of 18 components answered, 109 of 109 props were in place, and the commands of the README, step 4, ended with the order judged ready to ship.

The machine logs of the three starts hold no out-of-memory message.

## What earlier trials changed

The distances here were read off the screen during those trials; no log was kept.

- A lid sent to its target in one jump shoved the insert about 10 mm. The lid now moves along a four-second path.
- Opening the lid with the flap tucked lifted the insert out. The flap is now eased out first.
- Rolling an open, loaded carton to the packing place shifted the insert about 3 mm, and the lid then did not shut. Roll the carton first, then fill it.
- The second picture after a pause could still be an old one. `kit/client.py` now reads a camera for a second and keeps the last picture.
- An insert let go up to 12 mm off its place slides into its seat, so that is not judged as a fault.

## Not tested

- Picking from the bins: nothing in this repository picks.
- Reading a code while the pouch is moving, tilted away from the camera or still in its bin.
- Orders with DRM-07, other seeds, and the faults `wrong`, `unreadable`, `short` and `empty` in the simulator. The checks in `tests/` build stock for 29 seeds.
