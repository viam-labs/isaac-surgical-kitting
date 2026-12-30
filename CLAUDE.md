# Surgical kitting: notes for a Claude session

This repository is a simulated storeroom and packing bench for the Viam simulation sandbox (`viam-labs:isaac-sim` module). It holds the scene, the machine
config, tools for the bench and the score. It does not hold anything that does the picking. Read `README.md` for the task, the kits, the bins and the rules.

## Set it up in the sandbox

Use the Viam MCP tools if you have them (`list_machines`, `create_machine`, `start_simulation`, `read_simulation`, `read_machine_logs`, `stop_simulation`); the
Viam app's buttons do the same. Shell commands assume `python3` and the `viam` CLI, logged in.

1. **Check what else is running.** An organization may be limited in how many simulations it runs at once. `list_machines`, then `read_simulation` for machines
   that were online recently. Do not stop a simulation you did not start.
2. **Create a machine** in the user's organization and location (ask which if it is not given).
3. **Make a key for the scripts and set up Python.** Ask the user before you make the key. Keep its value out of the repository and out of your reports.

   ```sh
   viam machines api-key create --machine-id <machine id> --name scripts     # prints Key ID and Key Value
   export VIAM_API_KEY_ID=<key id> VIAM_API_KEY=<key value>
   python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
   ```

4. **Set the config** with the script; the file is too big to type into a tool call. It replaces the machine's whole config, so use a machine made for this.

   ```sh
   .venv/bin/python scripts/set_config.py --machine-id <machine id>
   ```

   Run the `export VIAM_ADDRESS=...` line it prints. The config downloads the scene files by itself.
5. **Start the simulation.** `read_simulation` goes from `provisioning` to `started`.
6. **Check it after every start:** `.venv/bin/python scripts/check_ready.py`. It waits for the scene, then expects all components to answer and all props within
   3 mm of their start. If it says NOT READY, or `read_machine_logs` with the filter `StreamTerminatedError` shows that error, stop the simulation and start it
   again: that start-up fault of module 0.0.8 clears on a restart.
7. **Look at pictures:** `.venv/bin/python scripts/stills.py out/stills`, then open `shelves-camera.jpg` and `bench-camera.jpg`: shelves with blue bins of white
   pouches; two open cartons on a roller lane.
8. **Check that the end state can be reached:**

   ```sh
   .venv/bin/python scripts/place_kit.py --order 1 --carton 1
   .venv/bin/python scripts/bench.py close:1 label:1 read:1
   .venv/bin/python scripts/score.py --order 1        # every rule ok, "RESULT 1 of 1 orders ready to ship"
   ```

9. **Stop the simulation** when the work is done and check with `read_simulation` that it stopped. It is billed by the minute.

## Things that will trip you up

- `machine.json` and `orders.json` belong together: `build_config.py` writes both. After a change, set the config and stop and start the simulation.
- `carton-*-lid`, `carton-*-slide` and `label-press` are machinery that the module drives through its `arm` model; `*-glue` and `label-press-vacuum` use its `gripper` model.
- The lid comes to rest on the carton at about -0.2 to -0.3 degrees. `move_to_joint_positions` for a target it cannot quite reach times out after 30 s although the lid is shut.
- Move the lid with `close_lid` and `open_lid` of `kit/client.py`. In one jump it slams and shoves the insert.
- `scan-camera` is placed on the cart (`local_position`). A world `frame` on a camera with `parent_prim` is not applied, so the frame system does not know where it is.
- Import every component class you will use before `RobotClient` connects.
- `set_prop_pose` takes metres and a quaternion as w, x, y, z. Pause the world before you set several things down, then play.

## Working on the repository

- `python -m pytest tests` needs no simulator.
- Keep the README, this file and `docs/sandbox-test.md` in step with what was measured. Do not state a number that was not measured.
- Do not commit keys, machine addresses, organization ids other than the public one in `machine.json`, or anything under `out/`.
