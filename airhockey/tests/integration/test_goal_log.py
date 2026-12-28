"""I-03/05, R-06/08. Certified scores and conflicts must remain distinguishable."""
import csv
import pytest
from airhockey.decision.match import Match
from airhockey.safety.incident import Evidence, reconcile
from airhockey.logging.trace import Log

def records(game, folder):
    log = Log(game, folder)
    log.snapshot()
    log.close()
    with (folder/'signals.csv').open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

@pytest.mark.parametrize('side',[-1,1])
def test_normal_goal_once(tmp_path,side):
    a=Match(fixture=(side*.58,0,side*.5,0))
    for _ in range(250):
        a.step()
    rows=records(a,tmp_path/'normal')
    assert len(rows)==1
    r=rows[0]
    assert r['kind']=='certified'
    assert (r['player_end'], r['robot_end'])==(str(side<0),str(side>0))
    assert (int(r['player']),int(r['robot']))==(int(side>0),int(side<0))
    assert float(r['t'])==float(r['recorded_at'])==a.goal_t

def test_reviewed_goal_once(tmp_path):
    a=Match(fixture=(.1,0,.1,0))
    a.signal_override=(True,True)
    a.step()
    a.signal_override=None
    a.d.time=1.0
    assert a.board.player_score==a.board.robot_score==0
    e=Evidence(a.rally_number,.3,-1)
    assert reconcile(a,e) and not reconcile(a,e)
    first,last=records(a,tmp_path/'review')
    assert first['kind']=='conflict' and first['robot']==first['player']=='0'
    assert last['kind']=='reviewed' and last['robot']=='1'
    assert float(last['t'])==.3 and float(last['recorded_at'])==1.
