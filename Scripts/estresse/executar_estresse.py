#!/usr/bin/env python3
"""Estresse de clock do handshake: razoes extremas, periodos quase coprimos, fases e bordas coincidentes.

Chama vvp direto sobre o tb_handshake existente (sem alterar RTL/TB). Unidades: ns (half = meio periodo).
Determinístico: lista fixa de configuracoes + seeds fixas. Saidas grandes (binario, VCD, logs por run)
ficam em --workdir (fora do repo); em --out vao so resumo.json e resumo.log.
"""
from __future__ import annotations
import argparse, json, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RTL = ('reset_sync.sv', 'cdc_sync.sv', 'sender.sv', 'receiver.sv', 'handshake_top.sv', 'tb_handshake.sv')
CASES = ('nominal_complete', 'ordering_random')
SEEDS = (1, 7, 42)
TB_GLOBAL_NS = 2_000_000  # watchdog interno do tb (#2000000), em ns simulados

# (nome, half_a, half_b, phase_a, phase_b)   half = meio periodo em ns
CONFIGS = [
    ('A_rapido_1_20', 1, 20, 0, 0),
    ('B_rapido_20_1', 20, 1, 0, 0),
    ('A_rapido_1_20_fases', 1, 20, 0, 13),
    ('B_rapido_20_1_fases', 20, 1, 17, 0),
    ('A_rapido_2_40_borda_coincidente', 2, 40, 40, 40),
    ('B_rapido_40_2_borda_coincidente', 40, 2, 40, 40),
    ('razao_3_59_primos', 3, 59, 5, 11),
    ('razao_59_3_primos', 59, 3, 11, 5),
    ('quase_iguais_13_14', 13, 14, 0, 0),
    ('quase_iguais_14_13_fase', 14, 13, 7, 3),
    ('iguais_fase_oposta', 10, 10, 0, 10),
    ('iguais_mesma_fase', 10, 10, 0, 0),
    ('iguais_fase_1ns', 10, 10, 0, 1),
    ('multiplo_exato_5_10_alinhado', 5, 10, 0, 0),
    ('multiplo_exato_5_10_meia_borda', 5, 10, 5, 0),
    ('coprimos_7_11', 7, 11, 3, 5),
    ('coprimos_17_19_fase_grande', 17, 19, 100, 3),
    ('coprimos_97_101', 97, 101, 0, 50),
    ('rapido_1_1_borda_1ns', 1, 1, 0, 1),
    ('extremo_1_20_B_fase_longa', 1, 20, 0, 400),
]


def sh(cmd, **kw):
    return subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, **kw)


def run_one(job):
    vvp, binary, work, timeout, (name, ha, hb, pa, pb), case, seed = job
    tag = f'{name}__{case}__s{seed}'
    vcd = work / f'{tag}.vcd'
    cmd = [vvp, str(binary), f'+CASE={case}', f'+SEED={seed}', f'+VCD={vcd}',
           f'+A_HALF={ha}', f'+B_HALF={hb}', f'+PHASE_A={pa}', f'+PHASE_B={pb}']
    t0 = time.time()
    try:
        r = sh(cmd, timeout=timeout)
        out, rc, to = r.stdout + r.stderr, r.returncode, False
    except subprocess.TimeoutExpired as e:
        out, rc, to = ((e.stdout or b'').decode(errors='replace') if isinstance(e.stdout, bytes) else (e.stdout or '')), None, True
    (work / f'{tag}.log').write_text(out, encoding='utf-8')
    lines = out.splitlines()
    status = 'PASS' if (rc == 0 and not to and any(l.startswith('PASS CASE=') for l in lines)
                        and not any(l.startswith('FAIL') for l in lines)) else 'FAIL'
    detail = ''
    if status == 'FAIL':
        detail = next((l for l in lines if l.startswith('FAIL')), 'TIMEOUT de parede' if to else f'sem PASS (rc={rc})')
    res = next((json.loads(l.split(' ', 1)[1]) for l in lines if l.startswith('TB_RESULT ')), {})
    if status == 'PASS':
        vcd.unlink(missing_ok=True)  # VCD preservado no workdir apenas em falha
    return dict(config=name, case=case, seed=seed, a_half=ha, b_half=hb, phase_a=pa, phase_b=pb,
                status=status, detail=detail, exit_code=rc, wall_timeout=to, wall_s=round(time.time() - t0, 2),
                delivered=res.get('delivered'), checks=res.get('checks'))


def main():
    here = Path(__file__).resolve()
    proj = here.parents[2]
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--project-dir', type=Path, default=proj)
    ap.add_argument('--workdir', type=Path, required=True, help='copia/compilacao/VCD/logs (fora do repo)')
    ap.add_argument('--out', type=Path, default=here.parent / 'resultados', help='resumo.json e resumo.log')
    ap.add_argument('--seeds', default=','.join(map(str, SEEDS)))
    ap.add_argument('--cases', default=','.join(CASES))
    ap.add_argument('--jobs', type=int, default=4)
    ap.add_argument('--iverilog', default='iverilog')
    ap.add_argument('--vvp', default='vvp')
    ap.add_argument('--timeout-min', type=float, default=60.0, help='piso do timeout de parede (s)')
    ap.add_argument('--wall-per-sim-us', type=float, default=2.0,
                    help='segundos de parede por microssegundo simulado do periodo mais lento (margem)')
    a = ap.parse_args()
    seeds = [int(s) for s in a.seeds.split(',') if s]
    cases = [c for c in a.cases.split(',') if c]
    a.workdir.mkdir(parents=True, exist_ok=True)
    a.out.mkdir(parents=True, exist_ok=True)
    src = a.workdir / 'src'
    src.mkdir(exist_ok=True)
    for f in RTL:
        (src / f).write_bytes((a.project_dir / 'SystemVerilog' / f).read_bytes())
    binary = a.workdir / 'estresse.vvp'
    c = sh([a.iverilog, '-g2012', '-Wall', '-s', 'tb_handshake', '-o', str(binary)] + [str(src / f) for f in RTL])
    if c.returncode != 0:
        print('FALHA de compilacao:\n' + c.stderr, file=sys.stderr)
        return 2
    jobs = []
    for cfg in CONFIGS:
        # timeout de parede escalado pelo periodo mais lento (2*max(half) ns); o tb tem watchdog interno de 2 ms simulados
        slow_ns = 2 * max(cfg[1], cfg[2]) + max(cfg[3], cfg[4])
        timeout = max(a.timeout_min, a.wall_per_sim_us * slow_ns / 1000 * 100)
        for case in cases:
            for seed in seeds:
                jobs.append((a.vvp, binary, a.workdir, timeout, cfg, case, seed))
    with ThreadPoolExecutor(max_workers=a.jobs) as ex:
        results = list(ex.map(run_one, jobs))  # ordem de submissao preservada

    by_cfg = {}
    for r in results:
        by_cfg.setdefault(r['config'], []).append(r)
    lines = [f'{"configuracao":38s} {"A_HALF":>6s} {"B_HALF":>6s} {"PH_A":>5s} {"PH_B":>5s} {"runs":>5s} status']
    for name, rs in by_cfg.items():
        ok = all(r['status'] == 'PASS' for r in rs)
        r0 = rs[0]
        lines.append(f'{name:38s} {r0["a_half"]:6d} {r0["b_half"]:6d} {r0["phase_a"]:5d} {r0["phase_b"]:5d} '
                     f'{sum(r["status"] == "PASS" for r in rs):2d}/{len(rs):<2d} {"PASS" if ok else "FAIL"}')
    fails = [r for r in results if r['status'] != 'PASS']
    for r in fails:
        lines.append(f'FAIL {r["config"]} CASE={r["case"]} SEED={r["seed"]} A_HALF={r["a_half"]} B_HALF={r["b_half"]} '
                     f'PHASE_A={r["phase_a"]} PHASE_B={r["phase_b"]} :: {r["detail"]}')
    lines.append(f'TOTAL configuracoes={len(by_cfg)} execucoes={len(results)} pass={len(results) - len(fails)} fail={len(fails)}')
    (a.out / 'resumo.log').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    (a.out / 'resumo.json').write_text(json.dumps(dict(
        configuracoes=len(by_cfg), execucoes=len(results), pass_=len(results) - len(fails), fail=len(fails),
        seeds=seeds, cases=cases, tb_watchdog_global_ns=TB_GLOBAL_NS, resultados=results),
        ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print('\n'.join(lines))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
