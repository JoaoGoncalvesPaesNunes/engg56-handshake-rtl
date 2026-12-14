#!/usr/bin/env python3
"""Etapa 4e: emulacao de metaestabilidade em sync_ff1 (ver README.md).

Compila o RTL (copiado, sem alteracao) + tb_metaestabilidade.sv numa pasta de
trabalho, roda a matriz determinística e sai com codigo != 0 se algo falhar.
Tambem roda o autoteste com um mutante de 1 FF (copia temporaria de cdc_sync.sv).

Uso: python3 run.py [--work DIR] [--iverilog iverilog] [--vvp vvp]
"""
import argparse, os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
RTL = ["cdc_sync.sv", "reset_sync.sv", "sender.sv", "receiver.sv", "handshake_top.sv"]

# (nome, periodo A ps, periodo B ps, fase A ps, fase B ps)
# Bordas de subida: A em PHA+TA/2+k*TA, B em PHB+TB/2+k*TB.
CLOCKS = [
    ("1:1_coincidentes",  10000, 10000,    0,    0),  # todas as bordas coincidem
    ("1:1_defasados",     10000, 10000,    0, 2500),
    ("1:2_coincidentes",  10000, 20000, 5000,    0),  # toda borda B coincide com A
    ("2:1_coincidentes",  20000, 10000,    0, 5000),
    ("14:22_coinc",       14000, 22000, 4000,    0),  # coincidem a cada 154 ns
    ("22:14_coinc",       22000, 14000,    0, 4000),
    ("18:28_coinc",       18000, 28000, 5000,    0),
    ("10:15_coinc",       10000, 15000, 2500,    0),
    ("7:13_coinc",         7000, 13000, 3000,    0),
    ("10:10.3_deriva",    10000, 10300,    0,    0),  # varre a janela lentamente
    ("37.1:10_deriva",    37100, 10000,    0,    0),
    ("10:37.1_deriva",    10000, 37100,    0,    0),
]
WINDOWS = [10, 25, 45]      # meia-janela em % do periodo destino
P_NEW = [0, 50, 100]        # prob. (%) de resolver para o valor novo
SEEDS = [1, 2, 3, 4]        # RDY aleatorio em seeds impares, sempre pronto nas pares

STAT_RE = re.compile(r"TB_STATS (req|ack): (.*)")


def sh(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=120)


def build(work, name, mutate, iverilog):
    d = os.path.join(work, name)
    os.makedirs(d, exist_ok=True)
    for f in RTL:
        shutil.copy(os.path.join(ROOT, "SystemVerilog", f), d)
    shutil.copy(os.path.join(HERE, "tb_metaestabilidade.sv"), d)
    if mutate:
        p = os.path.join(d, "cdc_sync.sv")
        src = open(p).read()
        assert src.count("assign SYNC_OUT = sync_ff2;") == 1
        open(p, "w").write(src.replace("assign SYNC_OUT = sync_ff2;",
                                       "assign SYNC_OUT = sync_ff1; // MUTANTE 1 FF"))
    r = sh([iverilog, "-g2012", "-o", "sim.vvp", "tb_metaestabilidade.sv"] + RTL, d)
    if r.returncode != 0:
        print(r.stdout + r.stderr)
        sys.exit(f"ERRO: compilacao {name} falhou")
    return d


def run_one(vvp, d, ck, win, pnew, seed, strict):
    name, ta, tb, pha, phb = ck
    args = [f"+SEED={seed}", f"+TA_PS={ta}", f"+TB_PS={tb}", f"+PHA_PS={pha}",
            f"+PHB_PS={phb}", f"+WIN_PCT={win}", f"+P_NEW={pnew}",
            f"+RDY={seed % 2}", f"+STRICT_SYNC={strict}"]
    r = sh([vvp, "-n", "sim.vvp"] + args, d)
    out = r.stdout + r.stderr
    ok = r.returncode == 0 and "TB_RESULT status=PASS" in out
    stats = {}
    for m in STAT_RE.finditer(out):
        for kv in m.group(2).split():
            k, v = kv.split("=")
            stats[k] = stats.get(k, 0) + int(v)
    fail = next((l for l in out.splitlines() if l.startswith("FAIL")), "" if ok else out[-400:])
    return dict(clock=name, win=win, pnew=pnew, seed=seed, ok=ok, stats=stats, fail=fail,
                cmd=" ".join(args))


def matrix(vvp, d, strict, jobs):
    cases = [(ck, w, p, s) for ck in CLOCKS for w in WINDOWS for p in P_NEW for s in SEEDS]
    with ThreadPoolExecutor(jobs) as ex:
        return list(ex.map(lambda c: run_one(vvp, d, *c, strict), cases))


def total(results):
    t = {}
    for r in results:
        for k, v in r["stats"].items():
            t[k] = t.get(k, 0) + v
    return t


def fmt(t):
    keys = ["setup_ev", "setup_old", "hold_ev", "hold_new", "coinc",
            "lat0", "lat1", "lat2", "lat3", "latx", "meta_to_fsm"]
    return " ".join(f"{k}={t.get(k, 0)}" for k in keys)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default=None)
    ap.add_argument("--iverilog", default="iverilog")
    ap.add_argument("--vvp", default="vvp")
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 4)
    a = ap.parse_args()
    work = a.work or tempfile.mkdtemp(prefix="e4e_")
    os.makedirs(work, exist_ok=True)
    errors = []

    d2 = build(work, "dut_2ff", False, a.iverilog)
    d1 = build(work, "mutante_1ff", True, a.iverilog)

    # 0) Controle sem injecao: latencia deve ser exatamente 2 bordas.
    ctrl = [run_one(a.vvp, d2, ck, 0, 50, 1, 1) for ck in CLOCKS]
    tc = total(ctrl)
    nfail = sum(not r["ok"] for r in ctrl)
    print(f"[controle 2FF, sem injecao] {len(ctrl)} execucoes, {nfail} FAIL; {fmt(tc)}")
    if nfail or tc.get("lat1", 0) or tc.get("lat3", 0) or tc.get("setup_ev", 0) or tc.get("hold_ev", 0):
        errors.append("controle sem injecao nao deu latencia fixa de 2 bordas")

    # 1) DUT real com injecao.
    res2 = matrix(a.vvp, d2, 1, a.jobs)
    t2 = total(res2)
    f2 = [r for r in res2 if not r["ok"]]
    print(f"[DUT 2FF, com injecao] {len(res2)} execucoes, {len(res2) - len(f2)} PASS, {len(f2)} FAIL")
    print(f"  totais: {fmt(t2)}")
    for r in f2[:20]:
        print(f"  FAIL {r['clock']} win={r['win']} p_new={r['pnew']} seed={r['seed']}: {r['fail']}")
        print(f"    reproduzir: vvp -n sim.vvp {r['cmd']}")
    if f2:
        errors.append(f"{len(f2)} execucoes do DUT falharam")
    # Cobertura minima da propria emulacao (senao o teste seria vazio).
    for k in ["setup_old", "hold_new", "coinc", "lat1", "lat3"]:
        if t2.get(k, 0) == 0:
            errors.append(f"cobertura da emulacao: {k}=0")

    # 2) Autoteste: mutante de 1 FF, mesma matriz.
    res1s = matrix(a.vvp, d1, 1, a.jobs)    # com a propriedade de resolucao
    res1f = matrix(a.vvp, d1, 0, a.jobs)    # so checagens funcionais/protocolo
    t1 = total(res1f)
    n1s = sum(not r["ok"] for r in res1s)
    n1f = sum(not r["ok"] for r in res1f)
    print(f"[autoteste mutante 1FF] estrito: {n1s}/{len(res1s)} FAIL; "
          f"so funcional/protocolo: {n1f}/{len(res1f)} FAIL")
    print(f"  totais (funcional): {fmt(t1)}")
    for r in [r for r in res1f if not r["ok"]][:5]:
        print(f"  FAIL funcional {r['clock']} win={r['win']} p_new={r['pnew']} seed={r['seed']}: {r['fail']}")
    if n1s == 0:
        errors.append("autoteste: a emulacao NAO distinguiu o mutante de 1 FF")

    print("RESULTADO:", "PASS" if not errors else "FAIL")
    for e in errors:
        print("  -", e)
    print(f"(pasta de trabalho: {work})", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
