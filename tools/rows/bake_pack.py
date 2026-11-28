"""The planner's bake helper: packs the design tables into captures/fable/bake.sqpack with the mission types that have
no rule yet swapped for their nearest (NEST as HUNT, SALVAGE and HAUL as HOLD), so squadrant_headless can play them.
    python -I -B tools/rows/bake_pack.py [--show goremaw]      (--show: captures/fable/show.sqpack, that kind in contract 1.6)"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import content
SHOW = sys.argv[sys.argv.index('--show') + 1] if '--show' in sys.argv else None
real = content.load_json
def load(rel):
    j = real(rel)
    if rel.endswith('contracts.json'):
        for c in j['contracts']:
            if c['type'] == 'nest':
                c['type'], c['marks'] = 'hunt', 4
            elif c['type'] in ('salvage', 'haul'):
                c['type'], c['objectiveSeconds'] = 'hold', 100
            if SHOW and c['id'] == '1.6':       # --show <enemy id>: one of them walks into PAYDAY, for a picture
                b = c['waves'][0]['beats'][0]
                b['mix'][SHOW], b['exactly'], b['budget'] = 200, {SHOW: 1}, 400
    return j
content.load_json = load
sys.exit(content.main(['--out', os.path.join(ROOT, 'captures', 'fable', 'show.sqpack' if SHOW else 'bake.sqpack')]))
