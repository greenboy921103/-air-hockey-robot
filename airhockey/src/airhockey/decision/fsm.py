"""Event-level contract shared by replay and the live supervisor.
Codes S0..S11 are semantic states. Mechanical actuator stages remain separate.
"""

from dataclasses import dataclass


# explicit mapping independent of the historical comparison oracle
FLOW = [
    ("0", "new", 1),
    ("1", "human_ready", 2),
    ("1", "robot_ready", 3),
    ("1", "fault", 10),
    ("2", "serve", 4),
    ("3", "serve", 6),
    ("3", "retry", 1),
    ("8", "new", 1),
    ("4", "attack", 5),
    ("5", "hit", 6),
    ("5", "miss", 4),
    ("6", "cross", 4),
    ("6", "reverse", 5),
    ("6", "follow", 5),
    ("6", "wait", 4),
    ("4", "lost", 7),
    ("5", "lost", 7),
    ("6", "lost", 7),
    ("7", "reacquire", 5),
    ("7", "track", 4),
    ("4567", "goal", 1),
    ("4567", "win", 8),
    ("456", "stall", 1),
    ("4567", "conflict", 10),
    ((10,), "goal", 1),
    ((10,), "win", 8),
    ((10,), "resume", 4),
    ("23", "fault", 10),
    ((10,), "prepare", 1),
    (tuple(i for i in range(12) if i != 9), "stop", 9),
    ("9", "release", 10),
    ("9", "clear", 0),
    ((10,), "inconclusive", 1),
    ("4567", "exit", 11),
    ((11,), "return", 4),
    ((11,), "capture", 1),
    ((11,), "fail", 10),
    ((11,), "prior_goal", 1),
    ((11,), "prior_win", 8),
    ((10,), "capture", 1),
    ("3", "shift", 1),
    ("9", "stop", 9),
]
EDGES = {
    (int(s), event): (i, to)
    for i, (states, event, to) in enumerate(FLOW, 1)
    for s in states
}


@dataclass
class Referee:
    state: int = 0

    def apply(self, event):
        edge = EDGES.get((self.state, event))
        if not edge:
            return None
        i, self.state = edge
        return f"T{i:02}"

    def dispatch(self, events):
        # An emergency vetoes all other pending commands on the same sample.
        for event in (
            "stop",
            "conflict",
            "prior_win",
            "prior_goal",
            "win",
            "goal",
            "exit",
            "stall",
            *events,
        ):
            if event in events and (self.state, event) in EDGES:
                return self.apply(event)
