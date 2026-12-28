"""Load the Day 9 reference profile from a project-relative path."""
from pathlib import Path
from math import isfinite
import tomllib

FILE = Path(__file__).resolve().parents[2] / 'config/game.toml'

def load_settings(file=FILE):
    with Path(file).open('rb') as stream:
        data=tomllib.load(stream)
    # The release XML and event timings are validated only for this profile.
    required = {
        'physics': ('step_s slope_deg return_length_mm bridge_mm paddle_damping'),
        'corner_radius_m': 'rect round75 round capsule',
        'observation_hz': 'relaxed standard quick',
        'robot': 'max_x_mps max_y_mps ax_mps2 ay_mps2 brake_ratio margin_m',
        'review': 'continuous_contact_s',
    }
    if data.keys() != required.keys():
        raise ValueError('Missing or unknown configuration group')
    for group,keys in required.items():
        values=data[group]
        if not isinstance(values,dict) or set(values)!=set(keys.split()):
            raise ValueError(f'Invalid keys in {group}')
        for key,v in values.items():
            if type(v) not in (float,int) or not isfinite(v) or (v<=0 and key!='rect'):
                raise ValueError(f'Invalid {group}.{key}')
    if data['corner_radius_m'] != dict(rect=0.,round75=.075,round=.15,capsule=.3):
        raise ValueError('Geometry requires matching scene exports')
    physics=data['physics']
    if not (physics['step_s']==.001 and 1<=physics['slope_deg']<=5 and
            50<=physics['return_length_mm']<=105 and physics['bridge_mm'] in (24,36,48)
            and data['robot']['brake_ratio']<=1 and data['robot']['margin_m']<.265
            and all(type(hz) is int and hz<=1000 for hz in data['observation_hz'].values())):
        raise ValueError('Profile outside model bounds')
    return data

SETTINGS=load_settings()
PHYSICS=SETTINGS['physics']
ROBOT=SETTINGS['robot']
