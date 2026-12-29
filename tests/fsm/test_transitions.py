"""D16, S-01..42. Expected states and IDs come from the signed-off design table.
Event names are an independent transcription of the Day 9 interface.
"""
import json
from pathlib import Path
import pytest
from airhockey.decision.fsm import EDGES, Referee

EVENTS = """new human_ready robot_ready fault serve serve retry new
attack hit miss cross reverse follow wait lost lost lost reacquire track
goal win stall conflict goal win resume fault prepare stop release clear
inconclusive exit return capture fail prior_goal prior_win capture shift stop""".split()
TABLE = json.loads((Path(__file__).resolve().parents[2] / 'config/transitions.json').read_text(encoding='utf8'))
CASES = [(row['id'], int(s[1:]), event, int(row['to'][1:]))
         for row,event in zip(TABLE,EVENTS,strict=True) for s in row['from']]

def test_complete_set():
    assert [row['id'] for row in TABLE] == [f'T{i:02}' for i in range(1,43)]
    assert len(CASES) == len(EDGES) == 67
    assert {(s,e) for _,s,e,_ in CASES} == set(EDGES)

@pytest.mark.parametrize("rule,start,event,end", CASES)
def test_rule(rule,start,event,end):
    f = Referee(start)
    assert f.dispatch([event]) == rule
    assert f.state == end

def test_no_signal():
    # U-09. Neither an empty queue nor an unknown event may trigger a drive.
    for state in range(12):
        f=Referee(state)
        assert f.dispatch([]) is None and f.apply('invalid') is None
        assert f.state==state

def test_stop_priority():
    # U-09, S-30, S-42. A goal, hold or strike must not cancel a stop.
    for i in range(12):
        f=Referee(i)
        assert f.dispatch(['hit','goal','conflict','stop']) == ('T42' if i==9 else 'T30')
        assert f.state==9
