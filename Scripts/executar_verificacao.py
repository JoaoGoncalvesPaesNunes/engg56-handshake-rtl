#!/usr/bin/env python3
"""Verificacao independente Sender/Receiver/integracao; resultados exclusivos por run."""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from executar_simulacao import command_run, sha, utc, write_json

UNIT_CASES = {
    'sender': ['reset_initial', 'capture_consecutive', 'capture_valid_gaps',
               'reject_extra_word', 'ack_delay_sweep', 'hold_ack_high',
               'reset_during_capture', 'reset_during_transfer', 'restart_after_reset'],
    'receiver': ['reset_initial', 'receive_consecutive', 'req_held_high',
                 'backpressure_varied', 'rx_done_sticky', 'out_done_sticky',
                 'reject_extra_req', 'reset_during_handshake', 'reset_during_output',
                 'restart_after_reset'],
}
FOLDERS = {'sender': 'Sender', 'receiver': 'Receiver', 'integration': 'Integracao'}
RTL = ['reset_sync.sv', 'cdc_sync.sv', 'sender.sv', 'receiver.sv', 'handshake_top.sv']


def selected_cases(bench, requested):
    cases = UNIT_CASES[bench]
    if requested == 'all':
        return cases
    chosen = requested.split(',')
    if not chosen or len(chosen) != len(set(chosen)) or set(chosen) - set(cases):
        raise ValueError('CASEs invalidos para ' + bench + ': ' + requested)
    return [case for case in cases if case in chosen]


def source_manifest(project, sources):
    return {str(path.relative_to(project)): {'bytes': path.stat().st_size, 'sha256': sha(path)}
            for path in sources}


def unit_run(args, bench, run_id):
    project = args.project_dir
    cases = selected_cases(bench, args.cases)
    root = project / 'Simulacao' / FOLDERS[bench]
    root.mkdir(parents=True, exist_ok=True)
    run = root / run_id
    run.mkdir()  # nunca sobrescrever uma execucao existente
    (run / 'bin').mkdir()
    top = 'tb_' + bench
    sources = [project / 'SystemVerilog' / (bench + '.sv'),
               project / 'SystemVerilog' / 'Testbenches' / (top + '.sv')]
    tracked = sources + [project / 'Scripts' / 'executar_verificacao.py',
                         project / 'Scripts' / 'executar_simulacao.py',
                         project / 'Makefile.simulation',
                         project / 'Configuracoes' / 'GTKWave' / (bench + '.gtkw')]
    before = source_manifest(project, tracked)
    write_json(run / 'fontes_antes.json', before)
    rtl_before = source_manifest(project, [project / 'SystemVerilog' / name for name in RTL])
    binary = run / 'bin' / (top + '.vvp')
    summary = dict(bench=bench, run_id=run_id, start_utc=utc(), seeds=args.seeds,
                   requested_cases=cases, distinct_scenarios=len(cases),
                   configuration_count=len(cases), expected_executions=len(cases) * len(args.seeds),
                   results=[], passed=0, failed=0, ignored=0, rtl_sha256=rtl_before)
    cmd = [args.iverilog, '-g2012', '-Wall', '-s', top, '-o', str(binary)] + list(map(str, sources))
    summary['compile'] = command_run(cmd, project, run / 'compile', args.timeout)
    if summary['compile']['exit_code'] != 0:
        summary.update(status='FAIL', failed=1, end_utc=utc())
        write_json(run / 'resumo.json', summary)
        print('FAIL', bench, 'compilation', run, flush=True)
        return run, summary
    template = project / 'Configuracoes' / 'GTKWave' / (bench + '.gtkw')
    for seed in args.seeds:
        for case in cases:
            label = f'{len(summary["results"]) + 1:03d}_{case}_s{seed}'
            folder = run / label
            folder.mkdir()
            shutil.copyfile(template, folder / 'waveform.gtkw')
            cmd = [args.vvp, str(binary), '+CASE=' + case, '+SEED=' + str(seed), '+VCD=waveform.vcd']
            execution = command_run(cmd, folder, folder / 'simulation', args.timeout)
            stdout = (folder / 'simulation.stdout.log').read_text(encoding='utf-8', errors='replace')
            lines = [line[10:] for line in stdout.splitlines() if line.startswith('TB_RESULT ')]
            metrics = None
            try:
                metrics = json.loads(lines[-1]) if len(lines) == 1 else None
            except ValueError:
                pass
            if not isinstance(metrics, dict):
                metrics = None
            valid = bool(isinstance(metrics, dict) and metrics.get('status') == 'PASS' and
                         metrics.get('case') == case and metrics.get('seed') == seed and
                         metrics.get('checks', 0) > 0 and metrics.get('completed_transactions', 0) >= 1 and
                         metrics.get('states_visited') == 63)
            count_fields = ('accepted', 'transferred') if bench == 'sender' else ('received', 'delivered')
            valid = valid and all(metrics.get(key) == 16 for key in count_fields)
            if case == 'restart_after_reset':
                valid = valid and metrics.get('completed_transactions') == 2
            if bench == 'sender' and valid:
                required = sum(1 << (a * 6 + b) for a, b in [(0,1),(1,2),(2,3),(3,4),(4,1),(4,5)])
                valid = metrics.get('transitions_visited', 0) & required == required
                valid = valid and metrics.get('stability_checks', 0) > 0
                if case == 'capture_valid_gaps':
                    valid = valid and metrics.get('input_gap_cycles', 0) > 0
                if case == 'ack_delay_sweep':
                    valid = valid and metrics.get('ack_high_delay_seen', 0) & 31 == 31 and metrics.get('ack_low_delay_seen', 0) & 15 == 15
                if case == 'hold_ack_high':
                    valid = valid and metrics.get('wait_ack_low_cycles', 0) >= 320
                if case == 'reset_during_transfer':
                    valid = valid and metrics.get('reset_transfer_phases') == 4 and metrics.get('reset_transfer_phase_mask') == 15
            if bench == 'receiver' and valid:
                valid = metrics.get('reset_async_checks', 0) > 0
                if case == 'req_held_high':
                    valid = valid and metrics.get('req_high_hold_checks', 0) >= 128
                if case == 'backpressure_varied':
                    valid = valid and metrics.get('stall_checks', 0) >= 40 and metrics.get('ready_transitions', 0) > 1
                if case == 'reject_extra_req':
                    valid = valid and metrics.get('extra_req_attempts') == 2
                if case == 'reset_during_handshake':
                    valid = valid and metrics.get('handshake_reset_phases') == 4
                if case == 'reset_during_output':
                    valid = valid and metrics.get('output_reset_positions') == 2
            vcd = folder / 'waveform.vcd'
            passed = execution['exit_code'] == 0 and not execution['timeout'] and valid and vcd.is_file() and vcd.stat().st_size > 0
            row = dict(bench=bench, label=label, case=case, seed=seed,
                       status='PASS' if passed else 'FAIL', execution=execution, metrics=metrics,
                       vcd=label + '/waveform.vcd', gtkw=label + '/waveform.gtkw')
            if vcd.is_file():
                row.update(vcd_bytes=vcd.stat().st_size, vcd_sha256=sha(vcd))
            write_json(folder / 'resultado.json', row)
            summary['results'].append(row)
            summary['passed' if passed else 'failed'] += 1
            write_json(run / 'resumo.json', summary)
            print(row['status'], bench, label, flush=True)
    after = source_manifest(project, tracked)
    write_json(run / 'fontes_depois.json', after)
    summary['sources_preserved'] = before == after
    summary['rtl_preserved'] = rtl_before == source_manifest(project, [project / 'SystemVerilog' / name for name in RTL])
    summary['automatic_checks'] = sum((row['metrics'] or {}).get('checks', 0) for row in summary['results'])
    summary['status'] = 'PASS' if summary['failed'] == 0 and summary['passed'] == summary['expected_executions'] and summary['sources_preserved'] and summary['rtl_preserved'] else 'FAIL'
    summary['end_utc'] = utc()
    write_json(run / 'resumo.json', summary)
    return run, summary


def integration_run(args, run_id, control):
    root = args.project_dir / 'Simulacao' / FOLDERS['integration']
    if (root / run_id).exists():
        raise FileExistsError('ID de integracao ja existe; resultados antigos nao serao reutilizados: ' + run_id)
    cmd = [sys.executable, str(args.project_dir / 'Scripts' / 'executar_simulacao.py'),
           '--project-dir', str(args.project_dir), '--output-root', str(root), '--run-id', run_id,
           '--cases', args.cases, '--seeds', ','.join(map(str, args.seeds)),
           '--iverilog', args.iverilog, '--vvp', args.vvp, '--timeout', str(args.timeout)]
    # O runner legado possui timeout por compilacao/simulacao; este limita tambem o conjunto.
    execution = command_run(cmd, args.project_dir, control / 'integration', args.timeout * (1 + 21 * len(args.seeds)))
    run = root / run_id
    path = run / 'resumo.json'
    summary = json.loads(path.read_text()) if path.is_file() else {'status': 'FAIL', 'passed': 0, 'failed': 1, 'results': []}
    if execution['exit_code'] != 0 or execution['timeout']:
        summary['status'] = 'FAIL'
    return run, summary


def wave(args):
    root = args.project_dir / 'Simulacao' / FOLDERS[args.wave]
    candidates = sorted(root.glob('*/resumo.json'), key=lambda p: p.stat().st_mtime, reverse=True)
    if args.run_id:
        candidates = [root / args.run_id / 'resumo.json']
    preferred = {'sender': 'ack_delay_sweep', 'receiver': 'backpressure_varied', 'integration': 'nominal_complete'}[args.wave]
    for path in candidates:
        summary = json.loads(path.read_text())
        rows = [r for r in summary.get('results', []) if r['status'] == 'PASS']
        rows.sort(key=lambda r: r['case'] != preferred)
        if rows:
            folder = path.parent / rows[0]['label']
            return subprocess.call([args.gtkwave, 'waveform.vcd', 'waveform.gtkw'], cwd=folder)
    raise FileNotFoundError('Nenhuma onda aprovada para ' + args.wave + '; execute test_' + args.wave)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project-dir', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--bench', choices=['sender', 'receiver', 'integration', 'all'], default='all')
    parser.add_argument('--cases', default='all')
    parser.add_argument('--run-id')
    parser.add_argument('--seeds', default='1,7,42')
    parser.add_argument('--iverilog', default='iverilog')
    parser.add_argument('--vvp', default='vvp')
    parser.add_argument('--timeout', type=int, default=120)
    parser.add_argument('--wave', choices=list(FOLDERS))
    parser.add_argument('--gtkwave', default='gtkwave')
    args = parser.parse_args()
    args.project_dir = args.project_dir.resolve(strict=True)
    if args.timeout < 1:
        parser.error('timeout precisa ser positivo')
    args.seeds = [int(seed) for seed in args.seeds.split(',')]
    if not args.seeds or len(args.seeds) != len(set(args.seeds)) or any(s < 1 or s > 2147483647 for s in args.seeds):
        parser.error('seeds distintas entre 1 e 2147483647')
    if args.run_id and not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,95}', args.run_id):
        parser.error('RUN_ID invalido')
    if args.wave:
        return wave(args)
    run_id = args.run_id or dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ') + f'_{os.getpid()}'
    control = args.project_dir / 'Simulacao' / 'Regressoes' / run_id
    control.mkdir(parents=True)  # falha se ID existente
    summary = dict(run_id=run_id, start_utc=utc(), status='RUNNING', benches={}, passed=0, failed=0, automatic_checks=0)
    write_json(control / 'resumo.json', summary)
    rows = []
    benches = list(FOLDERS) if args.bench == 'all' else [args.bench]
    for bench in benches:
        try:
            run, result = integration_run(args, run_id, control) if bench == 'integration' else unit_run(args, bench, run_id)
            summary['benches'][bench] = dict(status=result['status'], passed=result['passed'], failed=result['failed'],
                distinct_scenarios=len({r['case'] for r in result['results']}), executions=len(result['results']),
                summary=str((run / 'resumo.json').relative_to(args.project_dir)))
            summary['passed'] += result['passed']
            summary['failed'] += result['failed']
            for row in result['results']:
                checks = (row['metrics'] or {}).get('checks', 0)
                summary['automatic_checks'] += checks
                rows.append([bench, row['case'], row['seed'], row['status'], checks,
                             str((run / row['label'] / 'resultado.json').relative_to(args.project_dir)),
                             str((run / row['label'] / 'waveform.vcd').relative_to(args.project_dir))])
        except Exception as exc:
            summary['benches'][bench] = dict(status='FAIL', error=f'{type(exc).__name__}: {exc}')
            summary['failed'] += 1
        write_json(control / 'resumo.json', summary)
    summary['status'] = 'PASS' if summary['failed'] == 0 and all(b['status'] == 'PASS' for b in summary['benches'].values()) else 'FAIL'
    summary['end_utc'] = utc()
    write_json(control / 'resumo.json', summary)
    with (control / 'execucoes.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.writer(stream)
        writer.writerow(['testbench', 'cenario', 'seed', 'status', 'verificacoes', 'resultado_json', 'vcd'])
        writer.writerows(rows)
    print('CONSOLIDATED_RESULT', json.dumps(summary, ensure_ascii=False), flush=True)
    return 0 if summary['status'] == 'PASS' else 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        print(type(exc).__name__ + ': ' + str(exc), file=sys.stderr)
        sys.exit(2)
