"""Standalone MJCF generator. SI internally. A/B/C differ only in the return surface."""

from dataclasses import dataclass
from pathlib import Path
from math import sin, cos, atan, pi, hypot, radians, sqrt, tan
import mujoco as mj
from airhockey.safety import court
from airhockey.config import PHYSICS


@dataclass(frozen=True)
class Config:
    mode: str = "A"
    depth_mm: float = 80.0
    slope: float = PHYSICS["slope_deg"]
    length_mm: float = PHYSICS["return_length_mm"]
    side_mm: float = 4.0
    flat_mm: float = 60.0
    mu: float = 0.05
    dt: float = PHYSICS["step_s"]
    paddle_damping: float = PHYSICS["paddle_damping"]

    shield: bool = False
    shape: str = "rect"
    bridge_mm: int = PHYSICS["bridge_mm"]
    drag: float = 0.0

    @property
    def line(self):
        return court.line(self.shape)

    @property
    def lip(self):
        return self.line + self.bridge_mm * 0.001

    @property
    def run(self):
        return self.length_mm / 1000

    @property
    def drop(self):
        return self.run * tan(radians(self.slope))

    @property
    def end(self):
        return self.lip + self.run

    @property
    def rest(self):
        return self.end + 0.077

    def rise(self, y):
        h = min(self.side_mm / 1000, self.drop)
        if self.mode == "A" or h == 0:
            return 0.0
        if self.mode == "B":
            r = (0.1**2 + h * h) / (2 * h)
            return r - sqrt(max(0, r * r - y * y))
        w = self.flat_mm / 2000
        return h * (max(0, abs(y) - w) / (0.1 - w)) ** 2

    def __post_init__(self):
        if not 0 <= self.drag <= 1:
            raise ValueError("Invalid damping")
        if self.shape not in court.RADII or self.bridge_mm not in (
            24,
            36,
            40,
            42,
            44,
            48,
        ):
            raise ValueError("Invalid court geometry")
        if self.mode not in ("A", "B", "C") or not (
            1 <= self.slope <= 5 and 50 <= self.length_mm <= 105
        ):
            raise ValueError("Expected A/B/C, 1..5 degrees, 50..105 mm")
        if not (
            0 <= self.depth_mm <= 85
            and 0 <= self.side_mm < 10
            and 0 < self.flat_mm < 195
            and 0 <= self.mu <= 1
            and 0.00025 <= self.dt <= 0.002
        ):
            raise ValueError("Configuration outside prototype bounds")


def fmt(args):
    return " ".join(f"{x:.10g}" for x in args)


def xml(c):
    navy = ".045 .110 .175 1"
    steel = ".24 .38 .46 1"
    ice = ".78 .91 .94 1"
    teal = ".02 .57 .54 1"
    orange = ".98 .27 .06 1"
    blue = ".03 .34 .79 1"
    chalk = ".24 .58 .63 1"
    assets = []
    geoms = []

    def box(name, p, h, col=navy, decor=False, attrs=""):
        flags = 'contype="0" conaffinity="0" group="2" mass="0"' if decor else ""
        geoms.append(
            f'<geom name="{name}" type="box" pos="{fmt(p)}" size="{fmt(h)}" rgba="{col}" {flags} {attrs}/>'
        )

    def ring(name, x, y, z, r, col):
        geoms.append(
            f'<geom name="{name}" type="cylinder" pos="{x} {y} {z}" size="{r} .00004" rgba="{col}" group="2" contype="0" conaffinity="0" mass="0"/>'
        )

    if c.shape != "rect":
        court.walls(c.shape, box, assets, geoms, ice, navy, teal, orange, blue, fmt)
    else:
        box("base", (0, 0, -0.039), (0.624, 0.324, 0.009), navy)
        box("surface", (0, 0, -0.015), (0.6, 0.3, 0.015), ice)
    ring("ring", 0, 0, 0.00007, 0.104, teal)
    ring("ring_center", 0, 0, 0.00016, 0.099, ice)
    box("center", (0, 0, 0.00025), (0.0016, 0.3, 0.00004), chalk, True)
    for sign, side, color in [(-1, "left", blue), (1, "right", orange)]:
        if c.shape == "rect":
            box(side + "_wall", (0, 0.31 * sign, 0.025), (0.62, 0.01, 0.025))
            box(
                side + "_trim",
                (0, 0.31 * sign, 0.0503),
                (0.6, 0.002, 0.0003),
                teal,
                True,
            )
        for j in [-1, 1]:
            if c.shape == "rect":
                box(
                    f"{side}_post{j}", (sign * 0.61, 0.2 * j, 0.025), (0.01, 0.1, 0.025)
                )
                box(
                    f"{side}_line{j}",
                    (sign * 0.6, j * 0.2, 0.0504),
                    (0.003, 0.098, 0.0004),
                    color,
                    True,
                )
            box(
                f"{side}_rail{j}",
                (sign * (c.line + 0.020 + c.rest + 0.03) / 2, 0.106 * j, 0.013),
                ((c.rest + 0.03 - c.line - 0.020) / 2, 0.006, 0.025),
                steel,
            )
        box(
            side + "_bridge",
            (sign * (c.line + c.lip) / 2, 0, -0.015),
            (c.bridge_mm / 2000, 0.1, 0.015),
            ice,
        )
        box(
            side + "_crossbar",
            (sign * (c.line + 0.006), 0, 0.038),
            (0.006, 0.1, 0.012),
            color,
            False,
            'group="3"',
        )
        box(side + "_end", (sign * (c.rest + 0.022), 0, 0.012), (0.008, 0.1, 0.026))
        box(
            side + "_goal",
            (sign * c.line, 0, 0.00035),
            (0.001, 0.1, 0.0001),
            color,
            True,
        )
        box(
            side + "_lip",
            (sign * (c.lip - 0.001), 0, 0.0003),
            (0.0007, 0.1, 0.0001),
            teal,
            True,
        )
        ring(side + "_spot", sign * 0.45, 0, 0.00012, 0.024, teal)
        ring(side + "_inner", sign * 0.45, 0, 0.00021, 0.021, ice)
        # A single continuous height grid per end, including the transition into the tray.
        n = 20
        total = 2 * c.run
        if c.run < 0.1:
            n = round(10 * (c.run + 0.11) / c.run)
            total = c.run * n / 10
        rows = []
        for iy in range(21):
            y = (iy - 10) * 0.01
            rows.extend(
                1 - min((i if sign == 1 else n - i) / 10, 1) * (1 - c.rise(y) / c.drop)
                for i in range(n + 1)
            )
        assets.append(
            f'<hfield name="{side}_bed" nrow="21" ncol="{n + 1}" size="{total / 2} .1 {c.drop} .02" elevation="{fmt(rows)}"/>'
        )
        geoms.append(
            f'<geom name="{side}_bed" type="hfield" hfield="{side}_bed" pos="{sign * (c.lip + total / 2)} 0 {-c.drop}" rgba=".28 .67 .68 1" priority="1" friction="{c.mu} .001 .0001" solref=".004 1"/>'
        )
        geoms.append(f'<body name="{side}_blade" pos="{sign * c.rest} 0 .007">')
        # Paired stop on the protected rig. Keep the same 1 mm fault threshold.
        stop = ' solreflimit="0.005 1"' if c.shield else ""
        joint = "return" if sign == 1 else "player_return"
        geoms.append(
            f'<joint name="{joint}" type="slide" axis="{-sign} 0 0" range="0 {c.rest - 0.46}" damping="1"{stop}/>'
        )
        for j in [-1, 1]:
            # Inner face through x = rest - abs(y)*c.depth_mm/92.
            a = atan(c.depth_mm / 92)
            box(
                f"{side}_v{j}",
                (
                    sign * (-c.depth_mm / 2000 + 0.003 * cos(a)),
                    j * (0.046 + 0.003 * sin(a)),
                    0,
                ),
                (0.003, hypot(0.046, c.depth_mm / 2000), 0.006),
                orange if sign == 1 else blue,
                False,
                f'euler="0 0 {sign * j * a}" mass=".045" solref=".006 1.2" priority="2"',
            )
        geoms.append("</body>")
    for s in [-1, 1]:
        box("track" + str(s), (0.3, s * 0.337, 0.06), (0.304, 0.011, 0.01), steel)
    if c.shield:
        for side in (-1, 1):
            box(
                f"backstop{side}",
                (side * (c.rest + 0.055), 0, 0.066),
                (0.006, 0.36, 0.106),
                ".1 .35 .43 .26",
                False,
                'group="3"',
            )
            box(
                f"guardrail{side}",
                (0, side * 0.365, 0.066),
                (c.rest + 0.061, 0.005, 0.106),
                ".1 .35 .43 .15",
                False,
                'group="3"',
            )
    world = "\n".join(geoms)
    return f"""<mujoco model="SeSAC air hockey | {c.mode}">
  <compiler angle="radian"/>
  <option timestep="{c.dt}" gravity="0 0 -9.81" integrator="implicitfast" cone="elliptic" ccd_tolerance="1e-12" ccd_iterations="100"/>
  <visual><global offwidth="1280" offheight="720" azimuth="90" elevation="-65"/>
    <headlight ambient=".48 .48 .48" diffuse=".38 .38 .38" specular="0 0 0"/>
    <map znear=".004"/></visual>
  <default><geom friction=".04 .001 .0001" solref=".006 .32" solimp=".94 .98 .001" condim="3"/></default>
  <asset>{"".join(assets)}</asset>
  <worldbody>
    <light pos="0 -.4 1.8" dir="0 .2 -1" diffuse=".52 .52 .52" specular="0 0 0"/>
    <camera name="overview" pos="0 -.68 1.14" xyaxes="1 0 0 0 1 .59" fovy="44"/>
    <camera name="top" pos="0 0 .82" fovy="48"/>
    <camera name="end" pos="1 0 .82" xyaxes=".82 0 -.8 0 1 0" fovy="48"/>
    <camera name="returns" pos=".611 0 .49" fovy="43"/>
    <camera name="side" pos=".61 -.45 .12" xyaxes="1 0 0 0 1 3.75" fovy="38"/>
    {world}
    <body name="puck" pos=".15 0 .009">
      <freejoint name="puck_free"/>
      <geom name="disc" type="cylinder" size=".020 .008" mass=".025" rgba=".045 .056 .09 1"/>
      <site name="mark" pos=".010 0 .0082" type="cylinder" size=".0025 .0002" rgba=".98 .86 .31 1"/>
    </body>
    <body name="player_paddle" pos="-.52 0 .018">
      <joint name="player_x" type="slide" axis="1 0 0" range="-.045 .485" damping=".4"/>
      <joint name="player_y" type="slide" axis="0 1 0" range="-.265 .265" damping=".4"/>
      <geom name="player" type="cylinder" size=".035 .017" mass=".12" solref=".006 {c.paddle_damping}" rgba="{blue}"/>
      <geom type="cylinder" size=".016 .015" pos="0 0 .032" mass="0" rgba="{blue}"/>
    </body>
    <body name="gantry" pos=".52 0 .1">
      <joint name="robot_x" type="slide" axis="1 0 0" range="-.485 .045" damping=".50"/>
      <geom name="beam" type="box" size=".026 .35 .012" mass=".80" group="3" rgba="{steel}"/>
      <body name="carriage">
        <joint name="robot_y" type="slide" axis="0 1 0" range="-.265 .265" damping=".25"/>
        <geom name="slider" type="box" pos="0 0 -.019" size=".025 .027 .007" mass=".18" group="3" rgba="{orange}"/>
        <geom name="stem" type="cylinder" pos="0 0 -.0455" size=".009 .0195" mass="0" group="3" rgba="{navy}"/>
        <body name="robot_paddle" pos="0 0 -.082">
          <geom name="mallet" type="cylinder" size=".035 .017" mass=".12" solref=".006 {c.paddle_damping}" rgba="{orange}"/>
        </body>
      </body>
    </body>
  </worldbody>
  <actuator>
    <motor name="drive_x" joint="robot_x" ctrlrange="-8 8"/>
    <motor name="drive_y" joint="robot_y" ctrlrange="-2.5 2.5"/>
    <motor name="pusher" joint="return" ctrlrange="-2 2"/>
    <motor name="mouse_x" joint="player_x" ctrlrange="-4 4"/>
    <motor name="mouse_y" joint="player_y" ctrlrange="-4 4"/>
    <motor name="player_pusher" joint="player_return" ctrlrange="-2 2"/>
  </actuator>
  <sensor>
    <jointpos name="encoder_x" joint="robot_x"/><jointpos name="encoder_y" joint="robot_y"/>
    <jointvel name="speed_x" joint="robot_x"/><jointvel name="speed_y" joint="robot_y"/>
    <jointpos name="blade_pos" joint="return"/><jointvel name="blade_speed" joint="return"/>
  </sensor>
</mujoco>"""


def build(config):
    return mj.MjModel.from_xml_string(xml(config))


def export(folder):
    folder = Path(folder)
    folder.mkdir(exist_ok=True, parents=True)
    for mode in "ABC":
        (folder / f"court_{mode}.xml").write_text(
            xml(Config(mode=mode)), encoding="utf-8"
        )


def restore_trace_axes(model, positions, speeds=None):
    """Add the fixed left pusher's zero column only when reading pre-0.4 logs."""
    import numpy as np

    def adapt(values, count, index):
        if values.shape[-1] == count:
            return values
        if values.shape[-1] != count - 1 or index != 0:
            raise ValueError("Incompatible recorded joint ordering")
        return np.insert(values, index, 0.0, axis=-1)

    joint = model.joint("player_return")
    q = adapt(positions, model.nq, joint.qposadr[0])
    if speeds is None:
        return q
    return q, adapt(speeds, model.nv, joint.dofadr[0])
