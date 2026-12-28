"""Select targets from observation history."""
import math
from airhockey.control.axis import limit
from airhockey.config import ROBOT

class Guard:
    """One baseline. A stationary interception first, short push for slow pucks."""

    def __init__(self):
        self.track = []
        self.seen = None
        self.velocity = None
        self.eta = None
        self.intercept = None
        self.intent = "WAIT"
        self.raw = (0.52, 0.0)
        self.target = self.raw
        self.bounces = 0

    def update(self, t, obs, pad):
        self.seen = obs
        self.eta = self.intercept = self.velocity = None
        self.bounces = 0
        if obs is None:
            self.track.clear()
            self.intent = "BRAKE"
            self.raw = tuple(pad)
            self.target = self.raw
            return
        self.track.append((t, obs))
        self.track = self.track[-5:]
        if len(self.track) < 2:
            self.intent = "ACQUIRE"
            return
        x, y = obs
        t0, p = self.track[0]
        vx, vy = (obs - p) / (t - t0)
        self.velocity = (vx, vy)
        if vx > 0.035:
            # Time at which puck and a stationary mallet would first meet head-on.
            eta = max(0.0, (0.465 - x) / vx)
            self.eta = eta
            tleft = min(eta, 3.0)
            yp = y
            dy = vy
            for _ in range(5):
                if abs(dy) < 1e-5:
                    break
                bound = 0.280 if dy > 0 else -0.280
                dt = max(0.0, (bound - yp) / dy)
                if dt >= tleft:
                    break
                yp = bound
                tleft -= dt
                dy *= -0.72
                self.bounces += 1
            self.intercept = yp + tleft * dy
            self.raw = (0.52, self.intercept)
            self.intent = "BLOCK"
        elif x > 0.092 and x < pad[0] - 0.035 and math.hypot(vx, vy) < 0.095:
            self.raw = (
                (max(0.055, x - 0.018), y)
                if abs(pad[1] - y) < 0.022
                else (max(pad[0], x + 0.07), y)
            )
            self.intent = "NUDGE"
        else:
            self.raw = (0.52, 0.0)
            self.intent = "HOME"
        self.target = (max(0.05, min(0.55, self.raw[0])), limit(self.raw[1], 0.259))


class TempoGuard(Guard):
    """Active interception from sampled observations and paddle encoder feedback."""

    slow_in = 0.36
    slow_out = 0.27
    coast_time = 0.70
    wind_time = 0.205
    contact = 0.055

    def __init__(self):
        super().__init__()
        self.previous = None
        self.wind_end = 0.0
        self.motion = 0.0

    def aim(self, name, x, y):
        self.intent = name
        self.raw = (x, y)
        self.target = (max(0.05, min(0.55, x)), limit(y, 0.259))

    def arrival(self, gap, vx):
        # Estimate time to close the gap, allowing acceleration to the x speed cap.
        u = limit(self.motion, ROBOT["max_x_mps"])
        ramp = (ROBOT["max_x_mps"] - u) / ROBOT["ax_mps2"]
        rel = u + vx
        if gap <= 0:
            return 0.0
        if gap <= ramp * (rel + 0.5 * ROBOT["ax_mps2"] * ramp):
            return (math.sqrt(rel * rel + 2 * ROBOT["ax_mps2"] * gap) - rel) / ROBOT["ax_mps2"]
        return ramp + (gap - ramp * (rel + 0.5 * ROBOT["ax_mps2"] * ramp)) / max(0.02, ROBOT["max_x_mps"] + vx)

    def update(self, t, obs, pad):
        last = self.intent
        super().update(t, obs, pad)
        if self.previous is not None:
            dt = t - self.previous[0]
            if dt > 0:
                self.motion = (self.previous[1] - pad[0]) / dt
        self.previous = (t, pad[0])
        if obs is None or self.velocity is None:
            self.wind_end = 0.0
            return
        x, y = obs
        # Use a short window to detect reversals, and the full track for aiming.
        vx, vy = self.velocity
        if self.intent == "NUDGE":
            self.aim("HOME", 0.52, 0)
        if len(self.track) < 3:
            return
        recent = (obs[0] - self.track[-3][1][0]) / (t - self.track[-3][0])
        gap = pad[0] - self.contact - x
        if x <= 0 or gap < -0.012:
            return
        # A five-sample average can still point toward the goal after a bounce.
        # Use the latest displacement near the mallet until old samples age out.
        t1, p1 = self.track[-2]
        dx = (x - p1[0]) / (t - t1)
        if gap < 0.035 and abs(pad[1] - y) < 0.05 and dx < -0.035 and vx > recent:
            vx = recent if recent < -0.035 else dx
        speed = math.hypot(vx, vy)
        if recent < -0.025 and vx > 0:
            self.aim("HOME", 0.52, 0)
            return
        # Keep a committed stroke when very small displacements round to zero.
        # A negative sample releases the commitment as the puck leaves.
        committed = last in ("WIND", "SWING")
        incoming = vx > 0.012 and recent > 0 and dx >= 0
        if incoming or (committed and vx >= 0 and recent >= 0 and dx >= 0):
            if speed > self.slow_in + (0.035 if committed else 0):
                return  # baseline interception for fast shots
            if not committed:
                if gap < 0.029 + vx * 0.27:
                    if self.intent != "BLOCK":
                        self.aim("BLOCK", 0.52, y)
                    return  # too little room for a backswing
                self.wind_end = t + self.wind_time
            wait = max(0.0, self.wind_end - t)
            if wait > 0:
                lead = wait + self.arrival(
                    max(0.0, 0.55 - self.contact - x - vx * wait), vx
                )
                self.intercept = y + vy * lead
                self.eta = lead
                self.aim("WIND", 0.55, self.intercept)
                return
            action = "SWING"
        else:
            # A small longitudinal speed alone does not make a fast lateral shot safe.
            if (
                (recent > 0.045 and dx >= 0)
                or speed > 0.31
                or -vx > self.slow_out + (0.025 if last == "CHASE" else 0)
                or -recent > 0.32
                or -dx > 0.38
            ):
                self.aim("HOME", 0.52, 0)
                return
            if vx < -0.025 and (
                x / (-vx) < self.coast_time or self.arrival(gap, vx) + 0.08 >= x / (-vx)
            ):
                self.aim("HOME", 0.52, 0)
                return
            action = "CHASE"
        eta = min(1.6, self.arrival(gap, vx))
        yp = y + vy * eta
        if abs(yp) > 0.28:
            yp = math.copysign(0.28 - 0.72 * (abs(yp) - 0.28), yp)
        self.intercept = yp
        self.eta = eta
        # Sideways alignment first if the puck is close and off the centre of the mallet.
        if abs(yp - pad[1]) > 0.035 and gap < 0.08:
            self.aim("ALIGN_HIT", max(pad[0], x + 0.09), yp)
        else:
            self.aim(action, x + vx * eta - 0.05, yp)


class RecoveryGuard(TempoGuard):
    """Track slow drift with a committed approach. Use observations and encoders only."""

    def __init__(self):
        super().__init__()
        self.history = []
        self.pinned = False
        self.corner_drift = None
        self.anchor = None
        self.phase = None
        self.cooldown = 0.0
        self.until = 0.0
        self.destination = None

    def release(self, t, pad):
        self.phase = None
        self.retreat = (min(0.45, pad[0]), limit(pad[1], 0.15))
        self.cooldown = t + 0.46
        self.history.clear()
        self.aim("DETOUR", *self.retreat)

    def update(self, t, obs, pad):
        super().update(t, obs, pad)
        if (
            obs is None
            or obs[0] < 0.44
            or obs[0] > 0.582
            or (obs[0] > 0.543 and abs(obs[1]) < 0.112)
        ):
            self.history.clear()
            self.phase = None
            self.cooldown = 0.0
            self.pinned = False
            self.corner_drift = None
            self.anchor = None
            return
        x, y = obs
        if x < 0.45 or abs(y) < 0.20:
            self.pinned = False
        if not self.history and self.cooldown == 0 and abs(y) > 0.2786 and x > 0.5775:
            self.pinned = True

        if self.anchor is None:
            self.anchor = (t, x)
        self.history.append((t, tuple(obs)))
        while self.history and t - self.history[0][0] > 0.19:
            self.history.pop(0)
        if self.velocity is None:
            return
        speed = math.hypot(*self.velocity)
        if speed > 0.13:
            self.phase = None
            self.cooldown = 0.0
            self.history.clear()
            return
        if t < self.cooldown:
            self.aim("DETOUR", *self.retreat)
            return
        t0, p0 = self.history[0]
        dt = t - t0
        if dt < 0.12:
            return
        vx, vy = (x - p0[0]) / dt, (y - p0[1]) / dt
        if math.hypot(vx, vy) > (0.075 if self.phase else 0.047):
            self.phase = None
            return
        if not self.phase:
            if x < 0.46:
                return
            self.phase = "side"
            self.until = t + 2.45
            self.sign = 1 if y >= 0 else -1
        if t > self.until:
            self.release(t, pad)
            return
        if self.corner_drift is None and t - self.anchor[0] >= 0.32:
            mean_v = (x - self.anchor[1]) / (t - self.anchor[0])
            self.corner_drift = abs(y) > 0.278 and -0.013 < mean_v < -0.003
        sign = self.sign
        # Track the side of the puck, then hold the stroke direction until contact.
        tx = limit(x + 0.15 * vx, 0.58)
        ty = limit(y + 0.15 * vy, 0.28)
        side = ty - sign * 0.097
        if tx < 0.482:
            back = tx + 0.068
        elif tx < 0.543:
            back = min(0.55, tx + 0.041)
        else:
            # Adjust the side contact angle for a moving puck. In the last
            # millimetres next to the rail the mallet cannot reach as far.
            if abs(y) < 0.23:
                offset = 0.040
            elif self.pinned or self.corner_drift:
                offset = min(0.044, 0.043 + max(0, 0.28 - abs(ty)))
            elif tx < 0.556:
                offset = 0.039
            elif vx < -0.006:
                offset = 0.046
            else:
                offset = min(
                    0.044, 0.043 + (0.5 if tx > 0.57 else 1.0) * max(0, 0.28 - abs(ty))
                )
            back = tx - offset
        if self.phase == "side":
            if abs(pad[1] - side) < 0.018 and abs(pad[0] - back) < 0.012:
                self.phase = "hit"
                self.destination = back
            else:
                if (
                    abs(pad[1] - y) < 0.065
                    and abs(pad[0] - x) > 0.052
                    and (pad[0] - x) * (back - x) < 0
                ):
                    back = pad[0]
                self.aim("DETOUR", back, side)
                return
        if self.phase == "hit":
            if math.dist(pad, obs) < 0.056 or abs(pad[1] - ty) < 0.009:
                if x < 0.49 and pad[0] - x > 0.053:
                    self.phase = "forward"
                else:
                    self.release(t, pad)
                    return
            else:
                self.aim("SWEEP", self.destination, limit(ty + sign * 0.024, 0.259))
                return
        if self.phase == "forward":
            if pad[0] - x < 0.056:
                self.release(t, pad)
            else:
                self.aim("SWEEP", tx - 0.09, limit(ty, 0.258))
