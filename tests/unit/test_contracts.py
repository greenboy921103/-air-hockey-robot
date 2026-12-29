"""Day 10 contracts derived from Day 9 U and R. Synthetic signals only."""
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
import pytest
from airhockey.config import load_settings, SETTINGS
from airhockey.decision.judge import has_fully_crossed_goal_line
from airhockey.decision.opponent import forecast
from airhockey.perception.scan import Scan
from airhockey.control.axis import axis
from airhockey.safety.recovery import Supervisor

@pytest.mark.parametrize("center,expected",[(619,False),(620,False),(621,True)])
def test_line(center,expected):
    # U-01 R-06. Contact alone has no point value.
    assert has_fully_crossed_goal_line(center_mm=center, goal_line_mm=600, radius_mm=20) is expected

def test_scan_disabled_or_empty():
    # U-07 R-05. No observation cannot turn into a (0, 0) target.
    scan = Scan(SimpleNamespace(geom=lambda name:SimpleNamespace(id=1)))
    scan.enabled=False
    assert scan.read(None,None) is None
    scan.enabled=True
    with patch.object(scan,'hits',return_value=np.empty((0,2))):
        assert scan.read(None,None) is None
    for n in (69,70):
        with patch.object(scan,'hits',side_effect=[np.ones((1,2)),np.ones((n,2))]):
            p=scan.read(None,None)
            if n==69:
                assert p is None
            else:
                assert np.array_equal(p,[1,1])

def test_forecast_direct():
    # U-08 R-03. x = 0.1 + 0.5t intersects the rectangular end at 0.6.
    event,t,_,bounces = forecast('rect',(.1,0),(.5,0))
    assert (event,bounces)==('goal',0)
    assert t==pytest.approx(1.0)

def test_no_push():
    # U-10 R-07. Blocked interlock and unknown position deny a push.
    a=SimpleNamespace(pos=(.7,0.,.009),manual_countdown=False,return_side=1,
                      can_see=True,clear=False,healthy=True,scan=SimpleNamespace(enabled=True))
    assert Supervisor().allow_push(a)=='interlock'
    a.clear=True
    a.pos=(float('nan'),0.,.009)
    assert Supervisor().allow_push(a)=='zone_lost'

def test_config_boundary(tmp_path):
    # R-03. Reject missing settings, zero timestep, nonfinite limits and bools.
    from airhockey.config import FILE
    original=FILE.read_text(encoding='utf8')
    assert SETTINGS['observation_hz']==dict(relaxed=45,standard=90,quick=120)
    for s in ('',original.replace('0.001','0'),original.replace('0.42','nan'),original.replace('90','true')):
        file=tmp_path/'invalid.toml'
        file.write_text(s,encoding='utf8')
        with pytest.raises(ValueError):
            load_settings(file)

def test_reverse_slew():
    # U-06 R-03. One millisecond of full reversal cannot jump across zero.
    raw,u,margin=axis(.56,.42,.42,.1,.035,.565,.42,1.6,.001)
    assert raw<0 and margin<0
    assert u==pytest.approx(.4184)
