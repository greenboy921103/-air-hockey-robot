"""6일차 모델에서 패들 중심의 직선 타격 위치를 확인한다."""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import mujoco
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
model = mujoco.MjModel.from_xml_path(str(ROOT / "models/air_hockey_v1.xml"))
data = mujoco.MjData(model)
mujoco.mj_forward(model, data)
origin = data.site("robot_center").xpos[:2].copy()
joints = [model.joint(name) for name in ("robot_x", "robot_y")]
bounds = np.array([joint.range for joint in joints]) + origin[:, None]
radii = sum(
    model.geom_size[model.body(name).geomadr[0], 0] for name in ("robot_paddle", "puck")
)

# 첫 경기의 사람 서브 배치와 양쪽 패들의 초기 위치를 검사한다.
np.testing.assert_allclose(origin, [0.520, 0])
player = data.body("player_paddle").xpos[:2]
puck_start = data.body("puck").xpos[:2]
np.testing.assert_allclose(player, [-0.520, 0])
np.testing.assert_allclose(puck_start, [-0.450, 0])
gap = np.linalg.norm(player - puck_start) - radii
np.testing.assert_allclose(gap, 0.015)
np.testing.assert_allclose(bounds, [[0.035, 0.565], [-0.265, 0.265]])
print(f"First serve: initial edge clearance {gap * 1000:.1f} mm")

fig, ax = plt.subplots(figsize=(8, 6))
(xmin, xmax), (ymin, ymax) = bounds * 1000
ax.add_patch(
    Rectangle(
        (xmin, ymin),
        xmax - xmin,
        ymax - ymin,
        facecolor="#e3f2ef",
        edgecolor="#27776b",
        label="Paddle-center workspace",
    )
)
for i, puck in enumerate([(300, -150), (300, 0), (300, 150), (540, 0)], 1):
    target = np.array(puck) / 1000 + [radii, 0]
    reachable = np.clip(target, bounds[:, 0], bounds[:, 1])
    for joint, displacement in zip(joints, reachable - origin):
        data.qpos[joint.qposadr[0]] = displacement
    mujoco.mj_forward(model, data)
    actual = data.site("robot_center").xpos[:2]
    deficit = np.linalg.norm(target - actual) * 1000
    print(
        f"P{i}: puck {puck}, target {np.round(target * 1000)}, deficit {deficit:.1f} mm"
    )
    ax.plot(*puck, "ko", label="Puck center" if i == 1 else None)
    ax.plot(
        *(target * 1000),
        marker="x",
        color="#ab4221",
        label="Required paddle center" if i == 1 else None,
    )
    ax.annotate(f"P{i}", puck, xytext=(-12, 10), textcoords="offset points")
    if deficit > 0.1:
        ax.plot(*zip(actual * 1000, target * 1000), "r--")
        ax.annotate(
            f"{deficit:.0f} mm",
            target * 1000,
            xytext=(-13, -22),
            textcoords="offset points",
        )
ax.set(
    xlim=(-10, 625),
    ylim=(-310, 310),
    aspect="equal",
    xlabel="x (mm)",
    ylabel="y (mm)",
    title="Straight return toward player (negative x)",
)
ax.grid(alpha=0.2)
ax.legend(loc="upper left", fontsize=8)
fig.tight_layout()
fig.savefig(ROOT / "docs/images/reach-v1.png", dpi=170)
