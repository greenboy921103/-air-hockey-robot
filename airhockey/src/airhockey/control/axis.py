"""K05 feedback-limited axis control."""
import math
from airhockey.config import ROBOT

def limit(v, m):
    return min(m, max(-m, v))


def stopdist(v, a):
    return abs(v) * 0.012 + 0.5 * v * v / a


def speed_for(gap, a):
    return max(0.0, math.sqrt((0.012 * a) ** 2 + 2 * a * max(0, gap)) - 0.012 * a)


def axis(p, v, u, target, lo, hi, cap, acc, dt, gain=18):
    # Use a lower deceleration in planning than the command slew limit.
    dec = ROBOT["brake_ratio"] * acc
    free = hi - p if v >= 0 else p - lo
    brake = free - stopdist(v, dec)
    raw = gain * (target - p)
    wish = limit(raw, min(cap, speed_for(abs(target - p), dec)))
    wish = min(wish, speed_for(hi - p - ROBOT["margin_m"], dec))
    wish = max(wish, -speed_for(p - lo - ROBOT["margin_m"], dec))
    if brake <= ROBOT["margin_m"] and abs(v) > 0.01:
        wish = 0.0
    return raw, u + limit(wish - u, dt * acc), brake
