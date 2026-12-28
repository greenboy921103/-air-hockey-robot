"""T-01/07/08. Repeat Day 9 automatic trial zero. No direct score writes or human claim."""
import csv,json
from pathlib import Path
from replay import worker

def test_single_game(tmp_path):
    record=worker((0,'round','A','adaptive','standard',tmp_path,True))
    assert record['source']=='simulation'
    assert record['state']=='END' and max(record['player'],record['robot'])==3
    assert not any(record[k] for k in ('manual','hold','warnings','walls'))
    folder=tmp_path/'0'
    for name in ('events','trace','signals','transitions'):
        with (folder/(name+'.csv')).open(encoding='utf-8-sig') as f:
            assert next(csv.DictReader(f),None)
    assert json.loads((folder/'result.json').read_text(encoding='utf8'))['winner']==record['winner']
