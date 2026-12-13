"""Read saved MORPH evidence without changing the original reports or run manifest."""
from pathlib import Path
from xml.etree import ElementTree
import hashlib
import json
import os
import re

root = Path(__file__).resolve().parents[1]
runs = root/'runs'
name = os.getenv('RUN') or (runs/'latest').read_text().strip()
run = runs/name
if not re.fullmatch(r'[a-zA-Z0-9_-]+', name) or run.resolve().parent != runs or run.is_symlink():
    raise SystemExit('Invalid run ID')
src = run/'reports'
out = src
raw = src/'raw'
logs = run/'logs/raw'
manifest = json.loads((run/'manifest.json').read_text(encoding='utf8'))
data = json.loads((src/'metrics.json').read_text(encoding='utf8'))
if manifest['run_id'] != name or data['run_id'] != name:
    raise SystemExit('Run identity mismatch')
metrics = data['metrics']
checks = []
issues = []
notes = []
full = manifest.get('status') == 'PASS' and 'lvs' in manifest.get('plan', [])


def read(f):
    return f.read_text(encoding='utf8', errors='replace') if f.is_file() else ''


def save(rel, body):
    p = out/rel
    if not p.resolve().is_relative_to(src.resolve()):
        raise SystemExit('Unsafe text output path')
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(body.replace('\r\n','\n').replace('\n','\r\n').encode('utf8'))


def check(label, good, details=''):
    line = ('OK    ' if good else 'CHECK ') + label + '  ' + details
    checks.append(line)
    if not good:
        issues.append(line)


def value(key):
    return metrics.get(key, {}).get('value')


def compare(key, actual, file):
    expected = value(key)
    if not full and expected is None and actual is None:
        return
    check(key, actual is not None and actual == expected,
          f'report={expected}  evidence={actual}  [{file.relative_to(run).as_posix()}]')


def number(file, pattern):
    matches = re.findall(pattern, read(file), re.M)
    return float(matches[-1]) if matches else None


def heading(title):
    return title + '\n' + '='*len(title) + '\nRun  ' + name + '\n'


def evidence(p):
    return p if p.exists() else p.with_suffix(".rpt")


artifacts = manifest.get('artifacts', {})
for key, expected in artifacts.items():
    path = root/key
    if not path.is_relative_to(run) or '..' in path.parts or not path.is_file():
        check(key, False, 'Missing or outside this run')
        continue
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        check(key, False, 'SHA-256 mismatch')
verified = len(artifacts) - len(issues)
integrity = f'{verified} of {len(artifacts)} recorded artifact hashes matched.' if artifacts else 'No original artifact hashes available.'
if full:
    check('Manifest hash coverage', bool(artifacts))
    check('All planned stages', len(manifest['stages']) >= len(manifest['plan']) and
          all(x.get('exit_code') == 0 and x.get('status') == 'PASS' for x in manifest['stages'].values()))

for key, file, pattern in [
    ('synthesis.cell_count','01_synthesis',r'Number of cells:\s+(\d+)'),
    ('synthesis.flip_flop_count','01_synthesis',r'^\s*DFCL11\s+(\d+)'),
    ('synthesis.cell_area','01_synthesis',r'Chip area for module .*?:\s+([\d.]+)'),
    ('cts.clock_sinks','06_cts',r'Number of sinks covered: (\d+)'),
    ('cts.clock_buffers','06_cts',r'Created (\d+) clock buffers'),
    ('routing.wirelength','07_routing',r'Total wire length = ([\d.]+) um'),
    ('routing.via_count','07_routing',r'Total number of vias = (\d+)'),
    ('routing.drt_violations','07_routing',r'Number of violations = (\d+)')]:
    f = logs/(file+'.log')
    if full or value(key) is not None:
        compare(key, number(f,pattern), f)

place = logs/'05_placement.log'
extras = {}
for key, pattern, label in [('placement.utilization',r'Util\(%\):\s*([\d.]+)','Placed utilization'),
                            ('placement.target_density',r'TargetDensity:\s*([\d.]+)','Target density')]:
    x = number(place,pattern)
    if x is not None:
        extras[key] = f'{x if key.endswith("utilization") else x*100:g}%'
        notes.append(f'{label}  {extras[key]}  [05_placement.log, {pattern.split(":")[0]}]'.replace('\\',''))
        if value(key) is None:
            notes.append('  Recovered from the placement log. Original dashboard field unavailable.')
        else:
            compare(key,x,place)

fp = logs/'03_floorplan.log'
box = re.search(r'die:\s*([\d. ]+)\s+core:\s*([\d. ]+)',read(fp))
if full and box:
    for kind, coords in zip(('die','core'),box.groups()):
        a,b,c,e = map(float,coords.split())
        compare('floorplan.'+kind+'_area',(c-a)*(e-b),fp)

corners = []
critical = []
for corner in ('min','typ','max'):
    folder = raw/'timing'/corner
    if not full and not folder.is_dir():
        continue
    row = [corner]
    for typ in ('setup','hold'):
        path = evidence(folder/f'sta_{typ}_{corner}.txt')
        slacks = re.findall(r'^\s*([+-]?[\d.]+)\s+slack \(',read(path),re.M)
        worst = min(map(float,slacks)) if slacks else None
        paths = re.findall(r'^Startpoint: ([^\n]+)\nEndpoint: ([^\n]+).*?^\s*([+-]?[\d.]+)\s+slack \(',read(path),re.M|re.S)
        if paths:
            start,end,slack = min(paths,key=lambda pair: float(pair[2]))
            critical.append(f'{corner} {typ}  {slack} ns\n    From  {start}\n    To    {end}\n    Source  {path.relative_to(run).as_posix()}')
            check(f'{corner} {typ} worst path',float(slack)==worst,path.name)
        key = 'timing.'+typ
        compare(key+'_worst_slack.'+corner, worst, path)
        summary = evidence(folder/f'sta_wns_{typ}_{corner}.txt')
        compare(key+'_worst_slack.'+corner, number(summary,r'worst slack \w+ ([+-]?[\d.]+)'),summary)
        compare(key+'_wns.'+corner, min(worst,0) if worst is not None else None,summary)
        tns = evidence(folder/f'sta_tns_{typ}_{corner}.txt')
        total = number(tns,r'tns \w+ ([+-]?[\d.]+)')
        compare(key+'_tns.'+corner,total,tns)
        row += [worst,total]
    for typ in ('recovery','removal'):
        path = evidence(folder/f'sta_{typ}_{corner}.txt')
        if 'No paths found' in read(path):
            check(f'{corner} {typ} reported as NO_PATHS',metrics.get(f'timing.{typ}_path.{corner}',{}).get('status')=='NO_PATHS')
            notes.append(f'{corner} {typ}  No paths found. This check remains unresolved.')
    corners.append(row)

for stage in ['00_rtl_sim','02_gate_sim','10_postlayout_sim','10_postlayout_sdf_min','10_postlayout_sdf_max']:
    f = logs/(stage+'.log')
    if not full and not f.exists():
        continue
    log = read(f)
    compare('sim.'+stage+'.vectors',number(f,r'(\d+) arithmetic vectors'),f)
    check(stage+' functional result', 'PASS: MORPH' in log and 'FAIL:' not in log, f.name)
    if '_sdf_' in stage:
        compare('sdf.'+stage.split('_')[-1]+'.observed_clock_to_out',number(f,r'clock-to-out = (\d+) ps'),f)
        n = log.count('INTERCONNECT not supported')
        if n:
            notes.append(f'{stage}  {n} unsupported INTERCONNECT warnings. Partial timing annotation.')

if full:
    sign = raw/'signoff'
    drc = sign/'morph_top_drc.lyrdb'
    try:
        db = ElementTree.parse(drc).getroot()
        count = len(db.findall('.//item')) if db.tag=='report-database' and db.find('items') is not None else None
    except (ElementTree.ParseError,OSError):
        count = None
    compare('drc.signoff_violations',count,drc)
    compare('drc.signoff_violations',number(logs/'12_drc.log',r'DRC violations:\s*(\d+)'),logs/'12_drc.log')
    lvs = sign/'morph_top_lvs.lvsdb'
    body = read(lvs)
    log = read(logs/'13_lvs.log')
    top = manifest['design']['silicon']
    ok = ('Congratulations! Netlists match' in log and "Netlists don't match" not in log
          and 'could not be compared' not in body+log and f'W({top})' in body
          and read(sign/'morph_top_lvs_status.txt').strip()=='PASS')
    compare('lvs.mismatches',0 if ok else None,lvs)
    for typ in ('Net','Pin'):
        f = evidence(sign/'morph_top_antenna.txt')
        compare('antenna.generic_'+typ.lower()+'_violations',number(f,typ+r' violations .*?: (\d+)'),f)

table = ['Timing in ns','Corner    Setup slack    Setup TNS    Hold slack    Hold TNS']
for row in corners:
    table.append(f'{row[0]:<8}'+''.join(f'{v:12.2f}' if v is not None else '         N/A' for v in row[1:]))
table = table if corners else []
notes.append('Check the power, foundry antenna and release reports separately. A matching record does not establish tapeout readiness.')

import runpy
engine = runpy.run_path(str(root/"scripts/13_reporting/qor.py"))
fresh, _ = engine["metrics"](run)
check("Saved metrics match freshly parsed evidence", fresh["metrics"] == metrics)
for key, content in engine["stage_text"](fresh):
    check(key, read(src/(key+".txt")) == content, "stage report vs saved evidence")
    if (runs/"latest").read_text().strip() == name and full:
        check(key+" published copy",read(root/"reports"/(key+".txt")) == content)
status = f'{len(checks)-len(issues)} of {len(checks)} evidence checks matched.'
scope = 'Checks compare selected metrics with saved tool outputs and recorded SHA-256 hashes. No EDA tools were rerun.'
verification = [heading('MORPH   Report verification'),scope,integrity,status,
                '',*table,'',*critical,'','Observations',*notes,
                '','Differences',*(issues or ['None in the checks listed below.']),'','Checks',*checks]
save('VERIFY.txt','\n'.join(verification)+'\n')
print(name,integrity,status,*issues[:8],sep='\n')
if issues:
    raise SystemExit(1)
