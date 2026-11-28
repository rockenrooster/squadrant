"""The planner's bake of a world: packs design/ and assets/ into captures/fable/bake.sqpack and plays its contracts with
squadrant_headless (the build that is in build/desktop-dev).

    python -I -B tools/rows/bake_w.py 2 [--policy careful] [--seeds 6] [--only 3,9] [--out tools/rows/bake_w02.txt]
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
a = sys.argv


def arg(n, d):
    return a[a.index(n) + 1] if n in a else d


world = int(a[1])
pack = os.path.join(ROOT, 'captures', 'fable', 'bake.sqpack')
r = subprocess.run([sys.executable, '-I', '-B', os.path.join(ROOT, 'tools', 'content.py'), '--out', pack], capture_output=True, text=True)
if r.returncode:
    sys.exit(r.stdout)
only = [int(x) for x in arg('--only', '').split(',') if x] or range(1, 13)
out = open(arg('--out', os.devnull), 'a')
for pol in arg('--policy', 'careful').split(','):
    for n in only:
        r = subprocess.run([os.path.join(ROOT, 'build', 'desktop-dev', 'squadrant_headless.exe'), '--pack', pack, '--sim', 'bake', '--contract', '%d.%d' % (world, n),
                            '--seeds', arg('--seeds', '6'), '--level', 'auto', '--policy', pol], capture_output=True, text=True, cwd=ROOT)
        fails = [ln.split(':')[1].strip()[:28] for ln in r.stdout.splitlines() if 'FAILED' in ln]
        for ln in r.stdout.splitlines():
            if ln.startswith('SQSIM'):
                out.write(ln + '\n')
                j = json.loads(ln[6:])
                print('%-5s %-7s %2d/%-2d  %6.1f s  par %3.0f  x%.2f  downs %.1f  bled %d  peak %d  %s' % (j['contract'], pol, j['finished'], j['seeds'], j['meanSeconds'], j['par'],
                                                                                                         j['timeVsPar'], j['downs'], j['bledOut'], j['peakAlive'], '; '.join(fails)), flush=True)
