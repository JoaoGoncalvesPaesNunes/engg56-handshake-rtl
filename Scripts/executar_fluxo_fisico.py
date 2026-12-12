"""Executa as etapas ORFS em ordem, preservando comandos, logs e hashes."""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys

STAGES = ('synth', 'floorplan', 'place', 'cts', 'grt', 'route', 'finish')


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project-dir', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--platform', choices=('nangate45', 'sky130hd'), required=True)
    parser.add_argument('--run-id', required=True)
    parser.add_argument('--work-root', type=Path, default=Path.home() / 'ENGG56_FISICA_JOAO')
    parser.add_argument('--through', choices=STAGES, default='finish')
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--stage-timeout', type=int, default=3600)
    args = parser.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,95}', args.run_id):
        parser.error('RUN_ID inválido')
    if not 1 <= args.jobs <= 32 or args.stage_timeout <= 0:
        parser.error('jobs/timeout inválidos')
    project = args.project_dir.resolve(strict=True)
    controls = args.work_root.resolve() / 'controles' / args.run_id / args.platform
    controls.mkdir(parents=True, exist_ok=False)
    environment = os.environ.copy()
    orfs = Path(environment.get('ORFS_HOME', str(Path.home() / 'OpenROAD-flow-scripts')))
    environment['PATH'] = ':'.join(str(orfs / 'tools/install' / item / 'bin')
                                  for item in ('OpenROAD', 'yosys', 'kepler-formal')) + ':' + environment['PATH']
    environment['QT_QPA_PLATFORM'] = 'offscreen'
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    environment['NUM_CORES'] = str(args.jobs)
    for name in ('MAKEFLAGS', 'MFLAGS', 'MAKEFILES', 'GNUMAKEFLAGS', 'MAKEOVERRIDES'):
        environment.pop(name, None)
    inputs = [project / 'Makefile.physical', *sorted((project / 'SystemVerilog').glob('*.sv')),
              *sorted((project / 'SinteseFisica/comum').glob('*.tcl')),
              *[project / 'SinteseFisica' / args.platform / name
                for name in ('config.mk', 'handshake_top.sdc', 'io_constraints.tcl')]]
    hashes = lambda: {str(p.relative_to(project)): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    report = dict(platform=args.platform, run_id=args.run_id, project_dir=str(project),
                  work_home=str(args.work_root.resolve() / args.run_id / args.platform),
                  start_utc=now(), inputs_before=hashes(), stages=[], status='RUNNING')
    write(controls / 'execucao.json', report)
    for stage in STAGES[:STAGES.index(args.through) + 1]:
        command = ['make', '--no-print-directory', '-j1', '-f', 'Makefile.physical', stage,
                   'PLATAFORMA=' + args.platform, 'RUN_ID=' + args.run_id,
                   'PHYSICAL_WORK_ROOT=' + str(args.work_root.resolve()), 'NUM_CORES=' + str(args.jobs)]
        record = dict(stage=stage, argv=command, cwd=str(project), start_utc=now())
        print(f'{now()} START {args.platform} {stage}', flush=True)
        try:
            with (controls / (stage + '.stdout.log')).open('xb') as out, (controls / (stage + '.stderr.log')).open('xb') as err:
                result = subprocess.run(command, cwd=project, env=environment, stdin=subprocess.DEVNULL,
                                        stdout=out, stderr=err, timeout=args.stage_timeout, check=False)
            record.update(exit_code=result.returncode, timeout=False)
        except subprocess.TimeoutExpired:
            record.update(exit_code=None, timeout=True)
        record['end_utc'] = now()
        report['stages'].append(record)
        write(controls / 'execucao.json', report)
        print(f'{now()} END {args.platform} {stage} exit={record["exit_code"]} timeout={record["timeout"]}', flush=True)
        if record['exit_code'] != 0 or record['timeout']:
            report['status'] = 'FAIL'
            break
    else:
        report['status'] = 'PASS' if args.through == 'finish' else 'PARTIAL_PASS'
    report.update(inputs_after=hashes(), end_utc=now())
    report['inputs_preserved'] = report['inputs_before'] == report['inputs_after']
    if not report['inputs_preserved']:
        report['status'] = 'FAIL'
    write(controls / 'execucao.json', report)
    print('PHYSICAL_RESULT ' + json.dumps({k: report[k] for k in ('status', 'platform', 'run_id', 'work_home', 'inputs_preserved')}), flush=True)
    return 0 if report['status'] in ('PASS', 'PARTIAL_PASS') else 1


if __name__ == '__main__':
    sys.exit(main())
