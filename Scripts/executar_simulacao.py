#!/usr/bin/env python3
"""Compila e executa todos os cenarios solicitados, sem sobrescrever runs anteriores."""
from __future__ import annotations
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys

SCENARIOS = [
 ('reset_initial',10,15,0,7),
 ('capture_16_known',10,15,0,7),
 ('nominal_complete',10,15,0,7),
 ('input_valid_gaps',10,15,0,7),
 ('out_ready_long_low',10,15,0,7),
 ('backpressure_stability',10,15,0,7),
 ('clk_a_faster',3,19,0,7),
 ('clk_b_faster',23,3,0,1),
 ('ratio_phase_sweep',7,11,3,5),
 ('reset_during_capture',10,15,0,7),
 ('reset_during_handshake',10,15,0,7),
 ('reset_during_output',10,15,0,7),
 ('counter_boundaries',10,15,0,7),
 ('rx_done_sticky',10,15,0,7),
 ('out_done_sticky',10,15,0,7),
 ('reject_extra_words',10,15,0,7),
 ('ordering_random',9,14,1,8),
 ('restart_after_reset',10,15,0,7),
 ('ratio_phase_sweep',11,7,5,1),
 ('ratio_phase_sweep',10,15,0,0),
 ('reset_release_b_first',10,15,0,7),
]
RTL = ('reset_sync.sv','cdc_sync.sv','sender.sv','receiver.sv','handshake_top.sv','tb_handshake.sv')


def utc():return dt.datetime.now(dt.timezone.utc).isoformat()
def sha(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def write_json(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def command_run(command,cwd,prefix,timeout):
    write_json(prefix.with_suffix('.command.json'),dict(argv=command,cwd=str(cwd),utc=utc()))
    prefix.with_suffix('.command.txt').write_text(shlex.join(command)+'\n',encoding='utf-8')
    start=utc()
    try:
        with prefix.with_suffix('.stdout.log').open('w',encoding='utf-8') as out,prefix.with_suffix('.stderr.log').open('w',encoding='utf-8') as err:
            result=subprocess.run(command,cwd=cwd,stdin=subprocess.DEVNULL,stdout=out,stderr=err,timeout=timeout,check=False)
        return dict(start_utc=start,end_utc=utc(),exit_code=result.returncode,timeout=False)
    except subprocess.TimeoutExpired:
        return dict(start_utc=start,end_utc=utc(),exit_code=None,timeout=True)
    except OSError as exc:
        return dict(start_utc=start,end_utc=utc(),exit_code=None,timeout=False,error=str(exc))


def gtkw(path):
    lines=['[*] ENGG56 - handshake quatro fases','[dumpfile] "waveform.vcd"','[timestart] 0','[size] 1500 900']
    groups=[
      ('Clocks e reset',28,['CLK_A','CLK_B','RESET','dut.reset_sender','dut.reset_receiver']),
      ('Entrada e conclusao',28,['IN_VALID','IN_READY','RX_DONE','OUT_DONE']),
      ('Dados de entrada',22,['DATA_IN[15:0]']),
      ('Handshake CDC',28,['dut.req','dut.req_sync_b','dut.ack','dut.ack_sync_a','dut.u_req_sync.sync_ff1','dut.u_req_sync.sync_ff2','dut.u_ack_sync.sync_ff1','dut.u_ack_sync.sync_ff2']),
      ('Bundled data',22,['dut.data_link[15:0]']),
      ('Saida externa',28,['OUT_VALID','OUT_READY']),
      ('Dados de saida',22,['DATA_OUT[15:0]']),
      ('Sender estados e contadores',22,['dut.u_sender.state[2:0]','dut.u_sender.capture_count[4:0]','dut.u_sender.transfer_count[4:0]']),
      ('Receiver estados e contadores',22,['dut.u_receiver.state[2:0]','dut.u_receiver.receive_count[4:0]','dut.u_receiver.output_count[4:0]']),
    ]
    for title,flags,signals in groups:
        lines+=['@200','-'+title,'@'+str(flags)]
        lines+=['tb_handshake.'+s for s in signals]
    path.write_text('\n'.join(lines)+'\n',encoding='utf-8')


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--project-dir',type=Path,default=Path(__file__).resolve().parents[1])
    ap.add_argument('--run-id')
    ap.add_argument('--cases',default='all')
    ap.add_argument('--seeds',default='1,7,42')
    ap.add_argument('--seed',type=int)
    ap.add_argument('--iverilog',default='iverilog')
    ap.add_argument('--vvp',default='vvp')
    ap.add_argument('--timeout',type=int,default=120)
    ap.add_argument('--compile-only',action='store_true')
    ap.add_argument('--output-root',type=Path,help='Raiz opcional; o modo legado continua em Simulacao/<RUN_ID>.')
    args=ap.parse_args()
    project=args.project_dir.resolve(strict=True)
    run_id=args.run_id or dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ')+f'_{os.getpid()}'
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,95}',run_id):ap.error('RUN_ID invalido.')
    if args.timeout<=0:ap.error('timeout precisa ser positivo.')
    requested={s[0] for s in SCENARIOS} if args.cases=='all' else set(args.cases.split(','))
    unknown=requested-{s[0] for s in SCENARIOS}
    if unknown or not requested:ap.error('CASE desconhecido/vazio: '+','.join(sorted(unknown)))
    seeds=[args.seed] if args.seed is not None else [int(s) for s in args.seeds.split(',')]
    if not seeds or len(set(seeds))!=len(seeds) or any(s<1 or s>2147483647 for s in seeds):ap.error('Use seeds distintas entre1e2147483647.')
    for name in RTL:
        if not (project/'SystemVerilog'/name).is_file():raise FileNotFoundError(name)
    sim=args.output_root.resolve() if args.output_root else project/'Simulacao'
    sim.mkdir(parents=True,exist_ok=True)
    run=sim/run_id
    run.mkdir()  # Exclusivo: nunca sobrescrever resultado de execucao anterior.
    (run/'bin').mkdir()
    binary=run/'bin'/'simulacao.vvp'
    manifest={name:dict(bytes=(project/'SystemVerilog'/name).stat().st_size,sha256=sha(project/'SystemVerilog'/name)) for name in RTL}
    write_json(run/'fontes_antes.json',manifest)
    automation_paths=[project/'Scripts/executar_simulacao.py',project/'Makefile.simulation']
    automation_before={str(p.relative_to(project)):sha(p) for p in automation_paths}
    write_json(run/'automacao_antes.json',automation_before)
    summary=dict(run_id=run_id,project_dir=str(project),start_utc=utc(),requested_cases=sorted(requested),seeds=seeds,
        required_scenarios=18,distinct_scenarios=len(requested),configuration_count=sum(s[0] in requested for s in SCENARIOS),compile_only=args.compile_only,results=[],passed=0,failed=0,ignored=0)
    compile_cmd=[args.iverilog,'-g2012','-Wall','-s','tb_handshake','-o',str(binary)]+[str(project/'SystemVerilog'/name) for name in RTL]
    summary['compile']=command_run(compile_cmd,project,run/'compile',args.timeout)
    write_json(run/'resumo.json',summary)
    if summary['compile']['exit_code']!=0:
        summary.update(status='FAIL',failed=1,end_utc=utc())
        write_json(run/'resumo.json',summary)
        print('FAIL compilation',run,flush=True)
        return 1
    if args.compile_only:
        summary.update(status='COMPILE_PASS',end_utc=utc())
        write_json(run/'resumo.json',summary)
        print('COMPILE_PASS',binary,flush=True)
        return 0
    index=0
    for seed in seeds:
        for case,ha,hb,pa,pb in SCENARIOS:
            if case not in requested:continue
            index+=1
            label=f'{index:03d}_{case}_s{seed}_a{ha*2}_b{hb*2}_p{pa}_{pb}'
            folder=run/label
            folder.mkdir()
            gtkw(folder/'waveform.gtkw')
            cmd=[args.vvp,str(binary),f'+CASE={case}',f'+SEED={seed}','+VCD=waveform.vcd',f'+A_HALF={ha}',f'+B_HALF={hb}',f'+PHASE_A={pa}',f'+PHASE_B={pb}']
            execution=command_run(cmd,folder,folder/'simulation',args.timeout)
            stdout=(folder/'simulation.stdout.log').read_text(encoding='utf-8',errors='replace')
            result_lines=[line[len('TB_RESULT '):] for line in stdout.splitlines() if line.startswith('TB_RESULT ')]
            metrics=None
            try:metrics=json.loads(result_lines[-1]) if len(result_lines)==1 else None
            except ValueError:pass
            if not isinstance(metrics,dict):metrics=None
            valid=bool(isinstance(metrics,dict) and metrics.get('status')=='PASS' and metrics.get('case')==case and metrics.get('seed')==seed)
            if valid:
                valid=all(metrics.get(key)==16 for key in ('accepted','captured','delivered','req_rises','ack_rises','handshake_cycles','sender_completed'))
                valid=valid and metrics.get('completed_transactions',0)>=1 and metrics.get('checks',0)>0
                valid=valid and metrics.get('a_period_ns')==2*ha and metrics.get('b_period_ns')==2*hb and metrics.get('phase_a_ns')==pa and metrics.get('phase_b_ns')==pb
            if case=='reset_during_handshake':valid=valid and metrics is not None and metrics.get('handshake_reset_phases')==4
            if case=='reset_during_output':valid=valid and metrics is not None and metrics.get('output_reset_positions')==2
            if case=='restart_after_reset':valid=valid and metrics is not None and metrics.get('completed_transactions')==2
            if case in ('out_ready_long_low','backpressure_stability','rx_done_sticky'):valid=valid and metrics is not None and metrics.get('stall_checks',0)>=90
            if valid:
                valid=all(metrics.get(key,0)>0 for key in ('reset_release_events_a','reset_release_events_b','reset_release_transition_checks_a','reset_release_transition_checks_b','reset_release_falls_a','reset_release_falls_b','cdc_functional_checks','control_reset_checks','protocol_cause_checks','req_ff_disagreements','ack_ff_disagreements'))
            if case=='reset_initial':valid=valid and metrics is not None and metrics.get('directed_a_first_checks',0)>0
            if case=='reset_release_b_first':valid=valid and metrics is not None and metrics.get('directed_b_first_checks',0)>0
            if case=='reset_during_handshake':valid=valid and metrics is not None and metrics.get('measured_handshake_reset_phases')==4 and metrics.get('measured_handshake_reset_mask')==15
            if case=='reset_during_output':valid=valid and metrics is not None and metrics.get('measured_output_reset_positions')==2
            vcd=folder/'waveform.vcd'
            passed=execution['exit_code']==0 and not execution['timeout'] and valid and vcd.is_file() and vcd.stat().st_size>0
            result=dict(label=label,case=case,seed=seed,a_period_ns=2*ha,b_period_ns=2*hb,phase_a_ns=pa,phase_b_ns=pb,
                status='PASS' if passed else 'FAIL',execution=execution,metrics=metrics,vcd=str(vcd.relative_to(run)),gtkw=str((folder/'waveform.gtkw').relative_to(run)))
            if vcd.is_file():result.update(vcd_bytes=vcd.stat().st_size,vcd_sha256=sha(vcd))
            write_json(folder/'resultado.json',result)
            summary['results'].append(result)
            summary['passed' if passed else 'failed']+=1
            write_json(run/'resumo.json',summary)
            print(result['status'],label,flush=True)
    after={name:dict(bytes=(project/'SystemVerilog'/name).stat().st_size,sha256=sha(project/'SystemVerilog'/name)) for name in RTL}
    write_json(run/'fontes_depois.json',after)
    summary['sources_preserved']=manifest==after
    automation_after={str(p.relative_to(project)):sha(p) for p in automation_paths}
    write_json(run/'automacao_depois.json',automation_after)
    summary['automation_preserved']=automation_before==automation_after
    covered={r['case'] for r in summary['results'] if r['status']=='PASS'}
    summary['covered_cases']=sorted(covered)
    summary['all_requested_cases_passed']=requested<=covered
    summary['all_18_scenarios_passed']={s[0] for s in SCENARIOS if s[0]!='reset_release_b_first'}<=covered
    summary['status']='PASS' if summary['failed']==0 and requested<=covered and manifest==after and summary['automation_preserved'] else 'FAIL'
    summary['end_utc']=utc()
    write_json(run/'resumo.json',summary)
    print('REGRESSION_RESULT',json.dumps({k:summary[k] for k in ('run_id','status','passed','failed','ignored','all_18_scenarios_passed','sources_preserved')}),flush=True)
    print('RESULTS',run,flush=True)
    return 0 if summary['status']=='PASS' else 1


if __name__=='__main__':
    try:sys.exit(main())
    except Exception as exc:
        print(type(exc).__name__+': '+str(exc),file=sys.stderr)
        sys.exit(2)
