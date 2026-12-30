"""Talk to the running scene through the Viam SDK. Needs VIAM_ADDRESS, VIAM_API_KEY_ID and VIAM_API_KEY in the environment."""
import asyncio
import json
import os
import time
from datetime import timedelta
from pathlib import Path

import numpy as np
from viam.components.arm import Arm  # the SDK only makes clients for the component types imported before it connects
from viam.components.camera import Camera
from viam.components.generic import Generic
from viam.components.gripper import Gripper
from viam.proto.component.arm import JointPositions
from viam.robot.client import RobotClient

from kit.scene import DATA, quat_z
from kit.score import lid_shut

CARTON = DATA["carton"]
GAP, TRAVEL = CARTON["gap"], DATA["press"]["travel"]
JOB = Path(__file__).resolve().parent.parent / "orders.json"


def job():
    return json.loads(JOB.read_text())


class Scene:
    @classmethod
    async def connect(cls, wait_s=600):
        gone = [k for k in ("VIAM_ADDRESS", "VIAM_API_KEY_ID", "VIAM_API_KEY") if not os.environ.get(k)]
        if gone:
            raise SystemExit(f"set {', '.join(gone)} first (README, Run it); the address is on the machine's CONNECT tab in the Viam app")
        self, t0 = cls(), time.time()
        options = RobotClient.Options.with_api_key(api_key=os.environ["VIAM_API_KEY"], api_key_id=os.environ["VIAM_API_KEY_ID"])
        while True:
            try:
                self.machine = await RobotClient.at_address(os.environ["VIAM_ADDRESS"], options)
                self.world = Generic.from_robot(self.machine, "sim-world")
                await self.cmd("status")
                return self
            except Exception as e:  # noqa: BLE001  the machine is still starting
                if time.time() - t0 > wait_s:
                    raise
                print("waiting for the scene:", str(e)[:100], flush=True)
                await asyncio.sleep(10)

    async def close(self):
        await self.machine.close()

    async def cmd(self, command, **kw):
        return await self.world.do_command({"command": command, **kw})

    async def now(self):
        """Simulated time in seconds."""
        return float((await self.cmd("status"))["sim_time"])

    async def rest(self, seconds):
        """Wait for simulated seconds."""
        end = await self.now() + seconds
        while await self.now() < end:
            await asyncio.sleep(.05)

    async def pose(self, prop):
        r = (await self.cmd("get_prop_pose", prop=prop))["pose"]
        return [float(v) for v in r["position"]], [float(v) for v in r["orientation_wxyz"]]

    async def poses(self, names):
        """Many poses, 20 at a time: the server refuses more than 100 requests at once."""
        names, out = list(names), {}
        for i in range(0, len(names), 20):
            part = names[i:i + 20]
            out.update(zip(part, await asyncio.gather(*(self.pose(n) for n in part))))
        return out

    async def put(self, prop, position, deg=0.0, quat=None):
        await self.cmd("set_prop_pose", prop=prop, position=[float(v) for v in position], orientation_wxyz=[float(v) for v in (quat or quat_z(deg))])

    async def joints(self, name):
        return list((await Arm.from_robot(self.machine, name).get_joint_positions()).values)

    async def move(self, name, *target):
        await Arm.from_robot(self.machine, name).move_to_joint_positions(JointPositions(values=[float(v) for v in target]))

    async def glide(self, name, target, speed, acceleration, settle=True):
        """Move with a gentle start and stop, so that nothing slides in the carton. target: one value per joint, mm or degrees; speed is that of the joint with
        the longest way. settle: wait until the target is reached; else come back when the path has run out."""
        part = Arm.from_robot(self.machine, name)
        start = np.array((await part.get_joint_positions()).values)
        target = np.atleast_1d(np.array(target, float))
        way = float(np.abs(target - start).max())
        if way >= .05:
            ramp = min(speed / acceleration, (way / acceleration) ** .5)
            end = way / (ramp * acceleration) + ramp
            t = np.append(np.arange(0, end, 1 / 60), end)
            rate = np.clip(np.minimum(t, end - t) / ramp, 0, 1)
            done = np.r_[0, np.cumsum((rate[1:] + rate[:-1]) / 2 * np.diff(t))]
            path = [Arm.TrajectoryPoint(time=timedelta(seconds=max(0.0, float(a) - 2e-4)), positions=(start + (target - start) * b).tolist()) for a, b in zip(t, done / done[-1])]

            async def points():
                yield path
            async for _ in part.move_through_joint_positions_streamed(points()):
                pass
        if settle:
            await self.move(name, *target)

    async def hold(self, name, on=True):
        g = Gripper.from_robot(self.machine, name)
        await (g.grab() if on else g.open())
        return (await g.is_holding_something()).is_holding_something

    async def picture(self, name):
        """A fresh JPEG. A camera sleeps until it is read, and its first pictures then can still show the scene as it was before. So it is read for a second and
        the last picture is taken; that one is also the least grainy."""
        cam, data, good = Camera.from_robot(self.machine, name), None, 0
        for _ in range(20):
            try:
                images, _ = await cam.get_images()
                data, good = images[0].data, good + 1
                if good == 5:
                    return data
            except Exception:  # noqa: BLE001  the camera is waking up
                pass
            await asyncio.sleep(.25)
        raise RuntimeError(f"no picture from {name}")

    async def lid_until(self, number, ok, what):
        for _ in range(30):
            if ok(*await self.joints(f"carton-{number}-lid")):
                return
            await self.rest(.2)
        lid, tuck = await self.joints(f"carton-{number}-lid")
        raise RuntimeError(f"the lid of carton {number} is not {what}: lid at {lid:.1f}, flap at {tuck:.1f} degrees")

    async def close_lid(self, number):
        """Lower the lid and tuck its flap in, in about four seconds: a lid that is slammed shoves the insert. It is asked for a little past shut and comes to rest on
        the carton, so the angle it ends at is judged and not whether it reached its target."""
        await self.glide(f"carton-{number}-lid", (-.7, CARTON["tuck"]), 35, 60, settle=False)
        await self.lid_until(number, lambda lid, tuck: lid_shut(lid, tuck)[0], "shut")

    async def open_lid(self, number):
        """Ease the flap out while the lid comes up, then fold it back. With the flap left tucked it hooks the insert and lifts it out."""
        name = f"carton-{number}-lid"
        if (await self.joints(name))[0] < 60:
            await self.glide(name, (70, 40), 35, 60, settle=False)
        await self.glide(name, (CARTON["lid_open"] + .5, CARTON["tuck"]), 60, 120, settle=False)
        await self.lid_until(number, lambda lid, tuck: lid > CARTON["lid_open"] - 4, "open")

    async def slides(self, count):
        """carton number -> how far it has rolled, in metres."""
        return {n: (await self.joints(f"carton-{n}-slide"))[0] / 1000 for n in range(1, count + 1)}

    async def set_slide(self, number, metres):
        """Roll a carton. 0 is where it waits; carton 2 waits one gap behind carton 1."""
        await self.glide(f"carton-{number}-slide", 1000 * metres, 250, 300)
