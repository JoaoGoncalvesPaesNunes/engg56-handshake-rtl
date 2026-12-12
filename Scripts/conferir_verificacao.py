#!/usr/bin/env python3
"""Audita evidencias reais de test_all e gera matriz rastreavel, sem simular."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re

from executar_simulacao import sha, SCENARIOS
from executar_verificacao import UNIT_CASES, FOLDERS


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def requirement(bench, case):
    if 'reset' in case:
        return 'F17; enunciado p.2 §3.5 e p.3 §4/Etapa2; reinicio como decisao do grupo'
    if bench == 'sender':
        if 'capture' in case:
            return 'F01/F02; enunciado p.1 §3.1 e p.2 §3.2'
        return 'F02/F03/F04/F05/F07/F08; enunciado p.2 §§3.2–3.3; extras como decisao do grupo'
    if bench == 'receiver':
        return 'F06/F08/F11–F16; enunciado p.2 §§3.3–3.4; extras/OUT_DONE persistente como escolhas'
    return 'F01–F17; enunciado pp.1–2 §3 e p.3 §5/Etapa2; CDC p.4 §6'


def expectation(bench):
    if bench == 'sender':
        return '16 entradas aceitas e 16 handshakes completos; ordem/conteudo/estabilidade; 6 estados'
    if bench == 'receiver':
        return '16 palavras recebidas e 16 saidas aceitas; ordem/conteudo/backpressure/flags; 6 estados'
    return '16 entradas/16 capturas/16 saidas; 16 ciclos de quatro fases; CDC e resets digitais corretos'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project-dir', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--run-id', required=True)
    parser.add_argument('--output-dir', type=Path)
    args = parser.parse_args()
    require(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,95}',args.run_id), 'RUN_ID invalido')
    root = args.project_dir.resolve(strict=True)
    control = root / 'Simulacao' / 'Regressoes' / args.run_id
    suite = read(control / 'resumo.json')
    require(suite['run_id']==args.run_id, 'ID do consolidado divergente')
    require(suite['status'] == 'PASS' and suite['failed'] == 0, 'Suite nao foi aprovada')
    require(set(suite['benches']) == {'sender', 'receiver', 'integration'}, 'Falta um nivel de verificacao')
    rows, stats, all_checks = [], {}, 0
    for bench, ref in suite['benches'].items():
        expected_summary=root/'Simulacao'/FOLDERS[bench]/args.run_id/'resumo.json'
        require((root/ref['summary']).resolve()==expected_summary.resolve(), 'Referencia de execucao fora do RUN_ID: '+bench)
        run = expected_summary.parent
        summary = read(run / 'resumo.json')
        require(summary['run_id']==args.run_id, 'ID da suite divergente: '+bench)
        require(ref['status']==summary['status'] and ref['passed']==summary['passed'] and ref['failed']==summary['failed'], 'Contagens de suite divergentes: '+bench)
        require(summary['status'] == 'PASS' and summary['failed'] == 0, bench + ': resumo nao aprovado')
        require(summary['sources_preserved'], bench + ': fontes mudaram durante a simulacao')
        before = read(run / 'fontes_antes.json')
        require(before == read(run / 'fontes_depois.json'), bench + ': manifestos divergentes')
        for name, record in before.items():
            path = root / 'SystemVerilog' / name if bench == 'integration' else root / name
            require(sha(path) == record['sha256'], bench + ': fonte atual diverge do que foi simulado: ' + name)
        if bench == 'integration':
            automation = read(run / 'automacao_antes.json')
            require(automation == read(run / 'automacao_depois.json'), 'Automacao de integracao mudou')
            for name, digest in automation.items():
                require(sha(root / name) == digest, 'Automacao atual diverge: ' + name)
        tests = summary['results']
        seeds = summary['seeds']
        require(seeds and len(seeds)==len(set(seeds)), bench + ': seeds vazias/duplicadas')
        expected_cases = {c[0] for c in SCENARIOS} if bench=='integration' else set(UNIT_CASES[bench])
        require(set(summary['requested_cases'])==expected_cases, bench + ': auditoria consolidada exige suite completa')
        expected_count = (len(SCENARIOS) if bench=='integration' else len(expected_cases))*len(seeds)
        require(expected_count>0 and len(tests)==expected_count, bench + ': execucoes ausentes/extras')
        if bench=='integration':
            expected_plan=Counter((case,seed,2*ha,2*hb,pa,pb) for seed in seeds for case,ha,hb,pa,pb in SCENARIOS)
            actual_plan=Counter((t['case'],t['seed'],t['a_period_ns'],t['b_period_ns'],t['phase_a_ns'],t['phase_b_ns']) for t in tests)
        else:
            expected_plan=Counter((case,seed) for seed in seeds for case in UNIT_CASES[bench])
            actual_plan=Counter((t['case'],t['seed']) for t in tests)
        require(actual_plan==expected_plan, bench + ': plano de cenarios/seeds/configuracoes divergente')
        require(len(tests) == summary['passed'], bench + ': quantidade de PASS divergente')
        require(len({t['label'] for t in tests}) == len(tests), bench + ': execucao duplicada')
        checks = 0
        scenarios = sorted({t['case'] for t in tests})
        for index, test in enumerate(tests, 1):
            folder = run / test['label']
            require(read(folder / 'resultado.json') == test, 'JSON individual diverge do resumo: ' + test['label'])
            require(test['status'] == 'PASS' and test['execution']['exit_code'] == 0 and not test['execution']['timeout'], 'Processo nao aprovado')
            vcd = folder / 'waveform.vcd'
            require(sha(vcd) == test['vcd_sha256'], 'VCD alterado: ' + test['label'])
            require((folder / 'waveform.gtkw').is_file(), 'Config GTKWave ausente')
            lines = [line[10:] for line in (folder / 'simulation.stdout.log').read_text(encoding='utf-8').splitlines() if line.startswith('TB_RESULT ')]
            require(len(lines) == 1 and json.loads(lines[0]) == test['metrics'], 'Log nao comprova metricas: ' + test['label'])
            metrics = test['metrics']
            require(metrics['status']=='PASS' and metrics['case']==test['case'] and metrics['seed']==test['seed'], 'Identidade/status TB_RESULT divergente')
            require(metrics.get('completed_transactions',0)>=1, 'Nenhuma transacao completa')
            fields={'sender':('accepted','transferred'), 'receiver':('received','delivered'),
                    'integration':('accepted','captured','delivered','req_rises','ack_rises','handshake_cycles','sender_completed')}[bench]
            require(all(metrics.get(k)==16 for k in fields), 'Contagens terminais diferentes de 16')
            if bench!='integration':
                require(metrics.get('states_visited')==63, 'Estados obrigatorios nao foram exercitados')
            else:
                require(all(metrics.get(k,0)>0 for k in ('reset_release_events_a','reset_release_events_b','reset_release_transition_checks_a','reset_release_transition_checks_b','reset_release_falls_a','reset_release_falls_b','cdc_functional_checks','control_reset_checks','protocol_cause_checks','req_ff_disagreements','ack_ff_disagreements')), 'Metricas novas de CDC/reset nao exercitadas')
            case=test['case']
            if case=='restart_after_reset':require(metrics['completed_transactions']==2,'Reinicio nao concluiu dois blocos')
            if bench=='sender':
                required=sum(1<<(a*6+b) for a,b in [(0,1),(1,2),(2,3),(3,4),(4,1),(4,5)])
                require(metrics.get('transitions_visited',0)&required==required, 'Transicoes Sender ausentes')
                if case=='ack_delay_sweep':require(metrics.get('ack_high_delay_seen',0)&31==31 and metrics.get('ack_low_delay_seen',0)&15==15,'Sweep ACK incompleto')
                if case=='reset_during_transfer':require(metrics.get('reset_transfer_phases')==4 and metrics.get('reset_transfer_phase_mask')==15,'Reset transferencia incompleto')
            if bench=='receiver':
                if case=='req_held_high':require(metrics.get('req_high_hold_checks',0)>=128,'REQ prolongado nao exercitado')
                if case=='reset_during_handshake':require(metrics.get('handshake_reset_phases')==4,'Reset handshake incompleto')
                if case=='reset_during_output':require(metrics.get('output_reset_positions')==2,'Reset saida incompleto')
            if bench=='integration':
                if case=='reset_initial':require(metrics.get('directed_a_first_checks',0)>0,'Liberacao A primeiro nao exercitada')
                if case=='reset_release_b_first':require(metrics.get('directed_b_first_checks',0)>0,'Liberacao B primeiro nao exercitada')
                if case=='reset_during_handshake':require(metrics.get('measured_handshake_reset_phases')==4 and metrics.get('measured_handshake_reset_mask')==15,'Reset real handshake incompleto')
                if case=='reset_during_output':require(metrics.get('measured_output_reset_positions')==2,'Reset real saida incompleto')
            require(metrics['checks'] > 0, 'Nenhuma checagem executada')
            checks += metrics['checks']
            values = {k: v for k, v in metrics.items() if k in ('accepted', 'transferred', 'received', 'captured', 'delivered', 'completed_transactions', 'checks', 'states_visited', 'handshake_cycles', 'sender_completed')}
            config = {k: test[k] for k in ('a_period_ns', 'b_period_ns', 'phase_a_ns', 'phase_b_ns') if k in test}
            test_id = {'sender': 'S', 'receiver': 'R', 'integration': 'I'}[bench] + f'{index:03d}'
            rows.append([test_id, 'tb_handshake' if bench == 'integration' else 'tb_' + bench,
                         requirement(bench, test['case']), test['case'], test['seed'], json.dumps(config),
                         expectation(bench), json.dumps(values), test['status'],
                         str((folder / 'resultado.json').relative_to(root)),
                         str(vcd.relative_to(root)), str((folder / 'simulation.stdout.log').relative_to(root))])
        stats[bench] = dict(scenarios=len(scenarios), scenario_names=scenarios,
                            executions=len(tests), passed=summary['passed'], failed=summary['failed'],
                            automatic_checks=checks, summary=ref['summary'])
        all_checks += checks
    require(sum(s['passed'] for s in stats.values()) == suite['passed'], 'Total consolidado de PASS divergente')
    require(all_checks == suite['automatic_checks'], 'Total consolidado de checagens divergente')
    output = args.output_dir or root / 'Documentacao' / 'Verificacao' / args.run_id
    output.mkdir(parents=True, exist_ok=False)
    with (output / 'MATRIZ_TESTES.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.writer(stream)
        writer.writerow(['teste_id', 'testbench', 'requisito_professor', 'cenario', 'seed', 'clocks_fases_ns',
                         'resultado_esperado', 'resultado_obtido', 'status', 'resultado_json', 'vcd', 'log'])
        writer.writerows(rows)
    report = dict(status='PASS', run_id=args.run_id, benches=stats,
                  executions=len(rows), automatic_checks=all_checks,
                  source_and_vcd_hashes_verified=True, historical_results_reused=False)
    (output / 'AUDITORIA.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    text = '# Matriz consolidada de verificacao\n\n'
    text += f'Run `{args.run_id}`: **{len(rows)} execucoes PASS**, zero falhas, **{all_checks} verificacoes procedurais**.\n\n'
    text += '| Testbench | Cenarios distintos | Execucoes PASS | Verificacoes |\n|---|---:|---:|---:|\n'
    for bench, stat in stats.items():
        text += f'| {bench} | {stat["scenarios"]} | {stat["passed"]} | {stat["automatic_checks"]} |\n'
    text += '\nA matriz CSV contem uma linha por execucao, com requisito, estimulo/cenario, esperado, obtido, status e evidencias. '
    text += 'Um CASE pode ter varias seeds e configuracoes. Checagens sao avaliacoes procedurais repetidas, nao testes independentes ou percentual de cobertura. '
    text += 'Os resultados historicos de 60 execucoes nao entram nesses totais.\n\n'
    text += 'Foram confrontados resumos/JSONs/logs, codigos de saida, hashes dos fontes atuais e VCDs. '
    text += 'Isso nao comprova ausencia de metastabilidade, cobertura exaustiva, STA fisica ou signoff CDC.\n'
    (output / 'MATRIZ_TESTES.md').write_text(text, encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
