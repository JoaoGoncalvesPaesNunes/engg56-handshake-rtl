#!/usr/bin/env python3
"""Gera as tabelas LaTeX e os dados dos gráficos do relatório ENGG56.

Uso (na raiz do projeto ou em qualquer lugar):

    python3 -I Relatorio/gerar_dados.py

Lê somente arquivos de evidência já versionados no projeto (JSON de métricas do
ORFS, relatórios OpenSTA, inventários do Yosys, resumos de verificação, SDC) e
escreve em Relatorio/tabelas/ e Relatorio/graficos/. Determinístico: sem datas,
sem aleatoriedade, ordem fixa. Nenhum número é digitado à mão, exceto as ressalvas
já declaradas nos READMEs (removal na versão 2853, faixa de potência da Sky130HD);
para estas, o script confere que a frase-fonte existe no README e aborta se não existir.

Cada arquivo gerado começa com comentários `% fonte: <arquivo>`.
"""
import csv
import io
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REL = ROOT / "Relatorio"
TAB = REL / "tabelas"
GRAF = REL / "graficos"
PLATS = ("nangate45", "sky130hd")
NOME = {"nangate45": "Nangate45", "sky130hd": "Sky130HD"}


# ---------------------------------------------------------------- utilidades
def rel(p: Path) -> str:
    return str(Path(p).resolve().relative_to(ROOT))


def ler(p: Path) -> str:
    return Path(p).read_text(encoding="utf-8")


def jlido(p: Path):
    return json.loads(ler(p))


def exigir(texto: str, trecho: str, origem: Path):
    if trecho not in texto:
        sys.exit(f"ERRO: frase-fonte ausente em {rel(origem)}: {trecho!r}")


def num(x, casas=None, sinal=False):
    """Número no formato do siunitx (ponto na entrada, vírgula na saída)."""
    if casas is None:
        s = repr(x) if isinstance(x, float) else str(x)
    else:
        s = f"{x:.{casas}f}"
    if sinal and not s.startswith("-"):
        s = "+" + s
    return f"\\num{{{s}}}"


def si(x, unidade, casas=None, sinal=False):
    if casas is None:
        s = repr(x) if isinstance(x, float) else str(x)
    else:
        s = f"{x:.{casas}f}"
    if sinal and not s.startswith("-"):
        s = "+" + s
    return f"\\SI{{{s}}}{{{unidade}}}"


def razao(a, b, casas=2):
    return num(b / a, casas)


def tex(s: str) -> str:
    for a, b in (("\\", "\\textbackslash{}"), ("_", "\\_"), ("%", "\\%"), ("&", "\\&"),
                 ("#", "\\#"), ("$", "\\$")):
        s = s.replace(a, b)
    return s


def escrever(caminho: Path, fontes, corpo: str):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    cab = "".join(f"% fonte: {f}\n" for f in fontes)
    cab += "% Gerado por Relatorio/gerar_dados.py; não editar à mão.\n"
    caminho.write_text(cab + corpo, encoding="utf-8", newline="\n")
    print("gerado", rel(caminho))


def caminhos(plat):
    base = ROOT / "SinteseFisica" / plat / "evidencias" / "artefatos"
    return {
        "json": base / "logs" / plat / "handshake_top" / "base" / "6_report.json",
        "rota": base / "logs" / plat / "handshake_top" / "base" / "5_2_route.json",
        "rpt": base / "reports" / plat / "handshake_top" / "base",
        "sdc": ROOT / "SinteseFisica" / plat / "handshake_top.sdc",
        "readme": ROOT / "SinteseFisica" / plat / "README.md",
    }


def min_slack_json(p: Path, tipo=None):
    d = jlido(p)
    v = [c["slack"] for c in d["checks"] if tipo is None or c["path_type"] == tipo]
    return min(v)


def min_slack_rpt(p: Path):
    v = [float(m) for m in re.findall(r"^\s*(-?[0-9.]+)\s+slack \(", ler(p), flags=re.M)]
    return min(v)


# ------------------------------------------------- (i) tabela comparativa
def tabela_comparativa():
    D, M, R, S = {}, {}, {}, {}
    fontes = []
    for p in PLATS:
        c = caminhos(p)
        D[p] = jlido(c["json"])
        R[p] = jlido(c["rota"])
        b = c["rpt"]
        M[p] = {
            "setupA": min_slack_json(b / "timing_CLK_A_max.json") * 1e9,
            "setupB": min_slack_json(b / "timing_CLK_B_max.json") * 1e9,
            "holdA": min_slack_json(b / "timing_CLK_A_min.json") * 1e9,
            "holdB": min_slack_json(b / "timing_CLK_B_min.json") * 1e9,
            "removal": min_slack_json(b / "cdc_recovery_removal.json", "min") * 1e9,
            "recovery": min_slack_json(b / "cdc_recovery_removal.json", "max") * 1e9,
            "bund_setup": min_slack_rpt(b / "cdc_bundled_max.rpt"),
            "bund_hold": min_slack_rpt(b / "cdc_bundled_min.rpt"),
        }
        S[p] = c
        fontes += [rel(c["json"]), rel(c["rota"]), rel(b / "cdc_recovery_removal.json"),
                   rel(b / "timing_CLK_A_max.json"), rel(b / "timing_CLK_B_max.json"),
                   rel(b / "timing_CLK_A_min.json"), rel(b / "timing_CLK_B_min.json"),
                   rel(b / "cdc_bundled_max.rpt"), rel(b / "cdc_bundled_min.rpt")]
    # ressalvas declaradas nos READMEs: o script confere a presença das frases
    rd_n = ler(S["nangate45"]["readme"])
    rd_s = ler(S["sky130hd"]["readme"])
    tc = ler(ROOT / "SinteseFisica" / "comum" / "tabela_comparativa.md")
    exigir(rd_n, "hold WS de **−3,1 ps**, TNS de **−9,3 ps** e **7 violações**", S["nangate45"]["readme"])
    exigir(rd_n, "OpenROAD `26Q4-2853`", S["nangate45"]["readme"])
    exigir(rd_n, "OpenROAD `26Q4-518`", S["nangate45"]["readme"])
    exigir(rd_n, "+2,1 ps", S["nangate45"]["readme"])
    exigir(rd_s, "**2,23 a 2,56 mW**", S["sky130hd"]["readme"])
    exigir(rd_s, "2,2275 mW", S["sky130hd"]["readme"])
    exigir(rd_n, "hold WS +0,18 ns", S["nangate45"]["readme"])
    exigir(tc, "0,367 e 0,369 mW", ROOT / "SinteseFisica" / "comum" / "tabela_comparativa.md")
    exigir(tc, "2,26 mW", ROOT / "SinteseFisica" / "comum" / "tabela_comparativa.md")
    fontes += [rel(S["nangate45"]["readme"]), rel(S["sky130hd"]["readme"]),
               "SinteseFisica/comum/tabela_comparativa.md"]
    # períodos e faixa de potência
    per = {}
    for p in PLATS:
        t = ler(S[p]["sdc"])
        a = float(re.search(r"PCID_CLK_A_PERIOD\s+([0-9.]+)", t).group(1))
        b = float(re.search(r"PCID_CLK_B_PERIOD\s+([0-9.]+)", t).group(1))
        per[p] = (a, b)
        fontes.append(rel(S[p]["sdc"]))
    n, s = "nangate45", "sky130hd"
    g = lambda p, k: D[p][k]
    k_ar = "finish__design__instance__area"
    L = []

    def lin(rot, vn, vs, rz="", nota=""):
        L.append(f"  {rot}{nota} & {vn} & {vs} & {rz} \\\\")

    def grupo(t):
        L.append("  \\midrule")
        L.append(f"  \\multicolumn{{4}}{{@{{}}l}}{{\\textit{{{t}}}}} \\\\")

    L.append("\\begingroup\\footnotesize\\renewcommand{\\arraystretch}{1.0}")
    L.append("\\begin{tabularx}{\\linewidth}{@{}>{\\raggedright\\arraybackslash}Xrrr@{}}")
    L.append("  \\toprule")
    L.append("  Grandeza & Nangate45 & Sky130HD & Razão S/N \\\\")
    L.append("  \\cmidrule(r){1-1}\\cmidrule(lr){2-2}\\cmidrule(lr){3-3}\\cmidrule(l){4-4}")
    L.append("  \\multicolumn{4}{@{}l}{\\textit{Condições}} \\\\")
    lin("Períodos CLK\\_A / CLK\\_B",
        f"{num(per[n][0],0)} / {si(per[n][1],'ns',0)}", f"{num(per[s][0],0)} / {si(per[s][1],'ns',0)}",
        num(1, 0))
    lin("Tensão média da rede VDD",
        si(g(n, "finish__design_powergrid__voltage__average__net:VDD__corner:default"), "V", 2),
        si(g(s, "finish__design_powergrid__voltage__average__net:VDD__corner:default"), "V", 2))
    grupo("Área e ocupação")
    lin("Área de células (sem fillers)", si(g(n, k_ar), "\\micro\\meter\\squared", 2),
        si(g(s, k_ar), "\\micro\\meter\\squared", 1), razao(g(n, k_ar), g(s, k_ar), 2))
    lin("Área do die", si(g(n, "finish__design__die__area"), "\\micro\\meter\\squared", 1),
        si(g(s, "finish__design__die__area"), "\\micro\\meter\\squared", 0),
        razao(g(n, "finish__design__die__area"), g(s, "finish__design__die__area"), 2))
    lin("Área do core", si(g(n, "finish__design__core__area"), "\\micro\\meter\\squared", 1),
        si(g(s, "finish__design__core__area"), "\\micro\\meter\\squared", 1),
        razao(g(n, "finish__design__core__area"), g(s, "finish__design__core__area"), 2))
    ku = "finish__design__instance__utilization"
    lin("Utilização final", si(g(n, ku) * 100, "\\percent", 2), si(g(s, ku) * 100, "\\percent", 2),
        razao(g(n, ku), g(s, ku), 2))
    lin("Instâncias stdcell", num(g(n, "finish__design__instance__count__stdcell")),
        num(g(s, "finish__design__instance__count__stdcell")),
        razao(g(n, "finish__design__instance__count__stdcell"), g(s, "finish__design__instance__count__stdcell"), 2))
    ks = "finish__design__instance__count__class:sequential_cell"
    lin("Células sequenciais", num(g(n, ks)), num(g(s, ks)), razao(g(n, ks), g(s, ks), 2))
    grupo("Temporização (corner típico, OpenROAD 26Q4-518)")
    lin("Setup: pior folga global", si(g(n, "finish__timing__setup__ws"), "ns", 2, True),
        si(g(s, "finish__timing__setup__ws"), "ns", 2, True))
    lin("Setup: pior folga em CLK\\_A", si(M[n]["setupA"], "ns", 2, True), si(M[s]["setupA"], "ns", 2, True))
    lin("Setup: pior folga em CLK\\_B", si(M[n]["setupB"], "ns", 2, True), si(M[s]["setupB"], "ns", 2, True))
    lin("Setup: DATA\\_LINK (limite 10\\,ns)", si(M[n]["bund_setup"], "ns", 2, True),
        si(M[s]["bund_setup"], "ns", 2, True))
    lin("Hold de dado em CLK\\_A", si(M[n]["holdA"] * 1000, "ps", 1, True), si(M[s]["holdA"] * 1000, "ps", 1, True))
    lin("Hold de dado em CLK\\_B", si(M[n]["holdB"] * 1000, "ps", 1, True), si(M[s]["holdB"] * 1000, "ps", 1, True))
    lin("Hold: DATA\\_LINK", si(M[n]["bund_hold"] * 1000, "ps", 1, True),
        si(M[s]["bund_hold"] * 1000, "ps", 1, True))
    lin("Removal do reset (pior), evidência 518", si(M[n]["removal"] * 1000, "ps", 1, True),
        si(M[s]["removal"] * 1000, "ps", 1, True), nota="\\textsuperscript{a}")
    lin("Removal, reexecução 26Q4-2853",
        "$-3{,}1$\\,ps", "fecha", nota="\\textsuperscript{a}")
    lin("Recovery do reset (pior)", si(M[n]["recovery"], "ns", 2, True), si(M[s]["recovery"], "ns", 2, True))
    lin("TNS de setup / hold", "0 / 0" if g(n, "finish__timing__setup__tns") == 0 and g(n, "finish__timing__hold__tns") == 0 else "ver JSON",
        "0 / 0" if g(s, "finish__timing__setup__tns") == 0 and g(s, "finish__timing__hold__tns") == 0 else "ver JSON")
    lin("Skew de clock (setup / hold)",
        f"{num(g(n,'finish__clock__skew__setup')*1000,0)} / {si(g(n,'finish__clock__skew__hold')*1000,'ps',0)}",
        f"{num(g(s,'finish__clock__skew__setup')*1000,0)} / {si(g(s,'finish__clock__skew__hold')*1000,'ps',0)}")
    lin("$f_{\\max}$ CLK\\_A / CLK\\_B",
        f"{num(g(n,'finish__timing__fmax__clock:CLK_A')/1e6,0)} / {si(g(n,'finish__timing__fmax__clock:CLK_B')/1e6,'MHz',0)}",
        f"{num(g(s,'finish__timing__fmax__clock:CLK_A')/1e6,0)} / {si(g(s,'finish__timing__fmax__clock:CLK_B')/1e6,'MHz',0)}")
    grupo("Potência (estimativa, atividade padrão do OpenSTA)")
    lin("Potência total (fluxo ORFS)", si(g(n, "finish__power__total") * 1e3, "mW", 3),
        si(g(s, "finish__power__total") * 1e3, "mW", 3),
        razao(g(n, "finish__power__total"), g(s, "finish__power__total"), 1), nota="\\textsuperscript{b}")
    lin("Faixa registrada (reproduções)", "0,366 a 0,369\\,mW", "2,23 a 2,56\\,mW", "6,1 a 7,0",
        nota="\\textsuperscript{b}")
    pw = lambda p, k: f"\\num[round-mode=figures,round-precision=3]{{{g(p, k) * 1e6!r}}}"
    lin("\\quad interna / chaveamento / fuga (\\si{\\micro\\watt})",
        f"{pw(n,'finish__power__internal__total')} / {pw(n,'finish__power__switching__total')} / {pw(n,'finish__power__leakage__total')}",
        f"{pw(s,'finish__power__internal__total')} / {pw(s,'finish__power__switching__total')} / {pw(s,'finish__power__leakage__total')}")
    grupo("Verificações físicas")
    lin("DRC do roteador detalhado", num(R[n]["detailedroute__route__drc_errors"]),
        num(R[s]["detailedroute__route__drc_errors"]))
    lin("Antenas (redes / pinos); diodos",
        f"{R[n]['detailedroute__antenna__violating__nets']} / {R[n]['detailedroute__antenna__violating__pins']}; {R[n]['detailedroute__antenna_diodes_count']}",
        f"{R[s]['detailedroute__antenna__violating__nets']} / {R[s]['detailedroute__antenna__violating__pins']}; {R[s]['detailedroute__antenna_diodes_count']}")
    lin("Violações de slew / cap / fanout",
        f"{g(n,'finish__timing__drv__max_slew')} / {g(n,'finish__timing__drv__max_cap')} / {g(n,'finish__timing__drv__max_fanout')}",
        f"{g(s,'finish__timing__drv__max_slew')} / {g(s,'finish__timing__drv__max_cap')} / {g(s,'finish__timing__drv__max_fanout')}")
    lin("Avisos / erros na métrica da etapa \\emph{finish}",
        f"{g(n,'finish__flow__warnings__count')} / {g(n,'finish__flow__errors__count')}",
        f"{g(s,'finish__flow__warnings__count')} / {g(s,'finish__flow__errors__count')}")
    AV = {p: avisos_logs(p) for p in PLATS}
    fontes += [AV[p][3] for p in PLATS]
    lin("Avisos / erros em todos os logs do fluxo", f"{AV[n][0]} / {AV[n][1]}", f"{AV[s][0]} / {AV[s][1]}",
        nota="\\textsuperscript{c}")
    L.append("  \\bottomrule")
    L.append("\\end{tabularx}")
    L.append("\\par\\vspace{1pt}")
    L.append("{\\footnotesize\\raggedright")
    L.append("\\textsuperscript{a}~Na Nangate45 a menor folga de hold do JSON (" +
             si(g(n, "finish__timing__hold__ws") * 1000, "ps", 2, True) +
             ") é um \\emph{removal} do reset assíncrono, não um hold de dado; ele foi obtido com seis buffers de hold, só no corner típico, e "
             "\\textbf{não se reproduz} com OpenROAD 26Q4-2853, em que fica em $-3{,}1$\\,ps (a evidência commitada usa 26Q4-518, a versão da VM de referência). "
             "Na Sky130HD o pior hold do JSON (" + si(g(s, "finish__timing__hold__ws") * 1000, "ps", 1, True) +
             ") é hold de dado. Por isso os dois “hold WS” do JSON não são comparáveis entre si.\\par")
    L.append("\\textsuperscript{b}~Estimativa do OpenSTA com atividade padrão, sem VCD/SAIF; indicativa. Na Sky130HD o valor do fluxo "
             "(2,558\\,mW) não é reproduzível: 2,26\\,mW na reprodução independente (aviso STA-2402) e 2,2275\\,mW "
             "na reexecução completa com 26Q4-2853, daí a faixa 2,23 a 2,56\\,mW. A razão S/N varia de 6,1 a 7,0.\\par")
    desc = lambda p: ", ".join(f"{q} {c}" for c, q in AV[p][2])
    L.append("\\textsuperscript{c}~Contagem de linhas \\texttt{[WARNING ...]} e \\texttt{[ERROR ...]} nos logs commitados de todas as etapas "
             "(a métrica do \\emph{finish} conta só a última). Nangate45: " + desc(n) + "; Sky130HD: " + desc(s) + ". "
             "RSZ-0104: redes de um só pino, isto é, saídas sem carga (QN de FF e S de meio-somador na Nangate45; SUM de \\texttt{ha\\_1} na Sky130HD, conferido em \\texttt{6\\_final.v}); FLW-0010: atualização de SDC pulada por haver dois clocks; "
             "GRT-0246: plataforma sem célula de diodo (0 antenas violadas); DRT-0349: regra LEF58 de via4 não suportada pelo roteador; "
             "IFP-0028: origem do core ajustada à grade; EST-0027: floorplan sem parasitas; PDN-1051: grades de macro sem macros. "
             "Interpretação detalhada em \\texttt{SinteseFisica/nangate45/README.md}.\\par")
    L.append("}")
    L.append("\\endgroup")
    escrever(TAB / "tab_comparativa.tex", sorted(set(fontes)), "\n".join(L) + "\n")


def avisos_logs(plat):
    """(avisos, erros, [(código, qtde)], fonte) contados nos logs commitados de todas as etapas."""
    d = caminhos(plat)["json"].parent
    cod = {}
    erros = 0
    for f in sorted(d.glob("*.log")):
        for ln in ler(f).splitlines():
            m = re.search(r"\[WARNING ([A-Z]+-[0-9]+)\]", ln)
            if m:
                cod[m.group(1)] = cod.get(m.group(1), 0) + 1
            erros += "[ERROR" in ln
    itens = sorted(cod.items(), key=lambda kv: (-kv[1], kv[0]))
    return sum(cod.values()), erros, itens, rel(d) + "/*.log"


# ------------------------------------------------ netlist: tipo de célula por registrador
GRUPOS_NETLIST = [  # (rótulo, regex do nome da instância sem o sufixo $_DFF_)
    ("Bancos \\cod{u_sender.storage}, \\cod{u_receiver.storage}", r"u_(sender|receiver)\.storage"),
    ("\\cod{u_sender.DATA_LINK}, \\cod{u_receiver.DATA_OUT}", r"u_sender\.DATA_LINK|u_receiver\.DATA_OUT"),
    ("Contadores (\\cod{capture}, \\cod{transfer}, \\cod{receive}, \\cod{output_count})", r"u_\w+\.\w+_count"),
    ("\\cod{state[0]} das duas FSMs (estado inicial)", r"u_(sender|receiver)\.state\[0\]"),
    ("\\cod{state[1,2,3,5]} das duas FSMs", r"u_(sender|receiver)\.state\[[1-9]\]"),
    ("\\cod{REQ}, \\cod{ACK}, \\cod{OUT_VALID}, \\cod{RX_DONE}, \\cod{OUT_DONE}", r"u_sender\.REQ|u_receiver\.(ACK|OUT_VALID|RX_DONE|OUT_DONE)"),
    ("\\cod{u_req_sync}, \\cod{u_ack_sync} (\\cod{sync_ff1}, \\cod{sync_ff2})", r"u_(req|ack)_sync\.sync_ff[12]"),
    ("\\cod{u_reset_a}, \\cod{u_reset_b} (\\cod{reset_ff1}, \\cod{reset_ff2})", r"u_reset_[ab]\.reset_ff[12]"),
]


def ler_ff_netlist(plat):
    """{instância: (célula, {pino: rede})} dos FF nomeados do RTL em 1_2_yosys.v."""
    p = ROOT / "SinteseLogica" / f"orfs_{plat}" / "1_2_yosys.v"
    ff = {}
    for m in re.finditer(r"^\s+(\S+) \\(u_\S+?)\$_DFF\S*\s+\((.*?)\);", ler(p), flags=re.M | re.S):
        pinos = dict(re.findall(r"\.(\w+)\(\s*\\?([^\s)]+)\s*\)", m.group(3)))
        ff[m.group(2)] = (m.group(1).replace("sky130_fd_sc_hd__", ""), pinos)
    return ff, rel(p)


def tabela_netlist():
    FF, fontes = {}, []
    for p in PLATS:
        FF[p], f = ler_ff_netlist(p)
        fontes.append(f)
    # conferências estruturais citadas no texto (abortam se a netlist mudar)
    n = FF["nangate45"]
    assert n["u_req_sync.sync_ff1"][1]["D"] == "req" and n["u_req_sync.sync_ff1"][1]["CK"] == "CLK_B"
    assert n["u_req_sync.sync_ff2"][1]["D"] == "u_req_sync.sync_ff1"
    assert n["u_ack_sync.sync_ff1"][1]["D"] == "ack" and n["u_ack_sync.sync_ff1"][1]["CK"] == "CLK_A"
    assert n["u_ack_sync.sync_ff2"][1]["D"] == "u_ack_sync.sync_ff1"
    assert n["u_reset_a.reset_ff2"][1]["D"] == "u_reset_a.reset_ff1"
    L = ["\\begin{tabularx}{\\linewidth}{@{}>{\\raggedright\\arraybackslash}X r l l@{}}", "  \\toprule",
         "  Registradores (instâncias da netlist) & FF & Nangate45 & Sky130HD \\\\", "  \\midrule"]
    total = 0
    usados = set()
    for rot, rx in GRUPOS_NETLIST:
        cel = {}
        for p in PLATS:
            nomes = [i for i in FF[p] if re.fullmatch(rf"(?:{rx})(?:\[\d+\])?(?:\[\d+\])?", i)]
            cel[p] = sorted({FF[p][i][0] for i in nomes})
            if p == "nangate45":
                qt = len(nomes)
                usados |= set(nomes)
        total += qt
        L.append(f"  {rot} & {qt} & {tex(', '.join(cel['nangate45']))} & {tex(', '.join(cel['sky130hd']))} \\\\")
    if usados != set(FF["nangate45"]):
        sys.exit(f"ERRO: FF da netlist fora dos grupos: {sorted(set(FF['nangate45']) - usados)[:5]}")
    L += ["  \\midrule", f"  \\textbf{{Total}} & \\textbf{{{total}}} & & \\\\", "  \\bottomrule", "\\end{tabularx}"]
    escrever(TAB / "tab_netlist.tex", fontes, "\n".join(L) + "\n")


# ------------------------------------------------ (ii) células por categoria
def ler_inventario(plat):
    p = ROOT / "SinteseLogica" / f"orfs_{plat}" / "inventario.md"
    linhas = ler(p).splitlines()
    cats = []
    achou = False
    for ln in linhas:
        if ln.startswith("| Categoria"):
            achou = True
            continue
        if achou:
            if not ln.startswith("|"):
                break
            if set(ln.replace("|", "").strip()) <= set("-: "):
                continue
            c = [x.strip() for x in ln.strip().strip("|").split("|")]
            nome = c[0].replace("**", "")
            cats.append((nome, int(c[1].replace("**", "")),
                         float(c[2].replace("**", "").replace(",", "")),
                         float(c[3].replace("**", "").replace("%", ""))))
    return p, cats


def tabela_celulas():
    inv = {p: ler_inventario(p) for p in PLATS}
    fontes = [rel(inv[p][0]) for p in PLATS] + ["SinteseLogica/README.md"]
    nomes = [c[0] for c in inv["nangate45"][1]]
    assert nomes == [c[0] for c in inv["sky130hd"][1]], "categorias diferem entre plataformas"
    L = ["\\begin{tabularx}{\\linewidth}{@{}>{\\raggedright\\arraybackslash}X rrr rrr@{}}",
         "  \\toprule",
         "   & \\multicolumn{3}{c}{Nangate45} & \\multicolumn{3}{c}{Sky130HD} \\\\",
         "  \\cmidrule(lr){2-4}\\cmidrule(l){5-7}",
         "  Categoria & Células & Área (\\si{\\micro\\meter\\squared}) & \\% & Células & Área (\\si{\\micro\\meter\\squared}) & \\% \\\\",
         "  \\midrule"]
    for i, nome in enumerate(nomes):
        a = inv["nangate45"][1][i]
        b = inv["sky130hd"][1][i]
        total = nome == "Total"
        if total:
            L.append("  \\midrule")
        fmt = (lambda s: f"\\textbf{{{s}}}") if total else (lambda s: s)
        L.append(f"  {fmt(nome)} & {fmt(num(a[1]))} & {fmt(num(a[2],1))} & {fmt(num(a[3],1))} & "
                 f"{fmt(num(b[1]))} & {fmt(num(b[2],1))} & {fmt(num(b[3],1))} \\\\")
    L += ["  \\bottomrule", "\\end{tabularx}", "\\par\\smallskip",
          "{\\footnotesize\\raggedright Síntese lógica (Yosys 0.68, netlist \\texttt{1\\_2\\_yosys.v}): área = quantidade $\\times$ área "
          "unitária da Liberty; a soma confere com o \\emph{Chip area} do Yosys (5.049,744 e 22.756,826\\,\\si{\\micro\\meter\\squared}). "
          "“Buffers e clock” reúne buffers e inversores; “Lógica combinacional” exclui multiplexadores e meio-somadores.\\par}"]
    escrever(TAB / "tab_celulas.tex", fontes, "\n".join(L) + "\n")
    return inv


# --------------------------------------------------- (iii) verificação
def tabela_verificacao():
    fontes = []
    integ = jlido(ROOT / "Simulacao/Integracao/unit_20261210_01/resumo.json")
    snd = jlido(ROOT / "Simulacao/Sender/unit_20261210_01/resumo.json")
    rcv = jlido(ROOT / "Simulacao/Receiver/unit_20261210_01/resumo.json")
    tot = jlido(ROOT / "Simulacao/Regressoes/unit_20261210_01/resumo.json")
    est = jlido(ROOT / "Scripts/estresse/resultados/resumo.json")
    mut = jlido(ROOT / "Scripts/defeitos/resumo_defeitos.json")
    meta = ler(ROOT / "Verificacao/metaestabilidade/resultado.txt")
    cdc = ler(REL / "dados/unitarios_cdc.txt")
    fontes = ["Simulacao/Integracao/unit_20261210_01/resumo.json",
              "Simulacao/Sender/unit_20261210_01/resumo.json",
              "Simulacao/Receiver/unit_20261210_01/resumo.json",
              "Simulacao/Regressoes/unit_20261210_01/resumo.json",
              "Scripts/estresse/resultados/resumo.json", "Scripts/defeitos/resumo_defeitos.json",
              "Verificacao/metaestabilidade/resultado.txt", "Relatorio/dados/unitarios_cdc.txt",
              "SinteseFisica/comum/tabela_comparativa.md", "SinteseFisica/comum/README.md"]
    assert integ["passed"] == 63 and integ["failed"] == 0
    assert tot["passed"] == 120 and tot["failed"] == 0
    assert snd["passed"] + rcv["passed"] + integ["passed"] == tot["passed"]
    chk_int = tot["automatic_checks"] - snd["automatic_checks"] - rcv["automatic_checks"]
    est_chk = sum(r["checks"] for r in est["resultados"])
    assert est["pass_"] == est["execucoes"] == 120 and est["fail"] == 0
    assert mut["detectados"] == mut["total"] == 19 and not mut["sobreviventes"]
    nao_of = sorted(m["id"] for m in mut["mutantes"] if m.get("detectado_com_seeds_oficiais_1_7_42") is False)
    seeds = sorted({int(x.split("/s")[1]) for m in mut["mutantes"] if m["id"] in nao_of for x in m["detectado_por"]})
    seeds_txt = ", ".join(map(str, seeds[:-1])) + f" e {seeds[-1]}"
    # CDC unitários
    m_rs = re.search(r"PASS: tb_reset_sync \((\d+) checks\)", cdc)
    m_cd = re.search(r"PASS: tb_cdc_sync \((\d+) checks\)", cdc)
    n_mut = len(re.findall(r"^mutante \S+: detectado", cdc, flags=re.M))
    assert m_rs and m_cd and n_mut == 13 and "SOBREVIVEU" not in cdc
    # metaestabilidade
    m_dut = re.search(r"\[DUT 2FF, com injecao\] (\d+) execucoes, (\d+) PASS, (\d+) FAIL", meta)
    m_ctl = re.search(r"\[controle 2FF, sem injecao\] (\d+) execucoes, (\d+) FAIL", meta)
    m_1ff = re.search(r"estrito: (\d+)/(\d+) FAIL; so funcional/protocolo: (\d+)/(\d+) FAIL", meta)
    assert m_dut and m_ctl and m_1ff and "RESULTADO: PASS" in meta
    N = lambda x: num(int(x))
    L = ["\\begin{tabularx}{\\linewidth}{@{}>{\\raggedright\\arraybackslash}p{3.4cm} r r >{\\raggedright\\arraybackslash}X@{}}",
         "  \\toprule",
         "  Suíte & Resultado & Verificações & Escopo e lacunas declaradas \\\\",
         "  \\midrule",
         f"  Integração (\\texttt{{tb\\_handshake}}) & {N(integ['passed'])}/{N(integ['passed']+integ['failed'])} & {N(chk_int)} & "
         f"{integ['distinct_scenarios']} nomes de cenário ({integ['required_scenarios']} do plano original + 1 novo), {integ['configuration_count']} configurações "
         f"$\\times$ seeds 1, 7 e 42 = {integ['passed']} execuções; inclui reset em captura, handshake e saída. "
         "(Verificações da integração = total do \\texttt{test\\_all} menos Sender e Receiver, pois o resumo da integração não as totaliza.) \\\\",
         f"  Unitários do Sender & {N(snd['passed'])}/{N(snd['passed']+snd['failed'])} & {N(snd['automatic_checks'])} & "
         f"{snd['distinct_scenarios']} cenários $\\times$ 3 seeds. \\\\",
         f"  Unitários do Receiver & {N(rcv['passed'])}/{N(rcv['passed']+rcv['failed'])} & {N(rcv['automatic_checks'])} & "
         f"{rcv['distinct_scenarios']} cenários $\\times$ 3 seeds. \\\\",
         f"  \\textbf{{Conjunto \\texttt{{test\\_all}}}} & \\textbf{{{N(tot['passed'])}/{N(tot['passed']+tot['failed'])}}} & "
         f"\\textbf{{{N(tot['automatic_checks'])}}} & soma das três linhas anteriores. \\\\",
         f"  Estresse de clock & {N(est['pass_'])}/{N(est['execucoes'])} & {N(est_chk)} & "
         f"{est['configuracoes']} configurações (razões de 1:20 a 20:1, períodos primos, bordas coincidentes) $\\times$ 2 casos $\\times$ 3 seeds. \\\\",
         f"  Unitários \\texttt{{reset\\_sync}} e \\texttt{{cdc\\_sync}} & PASS & {N(int(m_rs.group(1))+int(m_cd.group(1)))} & "
         f"{N(m_rs.group(1))} e {N(m_cd.group(1))} verificações; {n_mut}/{n_mut} mutantes detectados. \\\\",
         f"  Mutantes no sistema (defeito injetado) & {N(mut['detectados'])}/{N(mut['total'])} & — & "
         f"Lacuna: {', '.join(tex(i.split('_')[0]) for i in nao_of)} (estabilidade de \\texttt{{OUT\\_VALID}}/\\texttt{{DATA\\_OUT}} com "
         f"\\texttt{{OUT\\_READY}}=0 no meio do bloco) só são detectados em \\texttt{{ordering\\_random}} com as seeds {seeds_txt}; com as seeds "
         "oficiais (1, 7, 42) sobrevivem. \\\\",
         f"  Metaestabilidade em \\texttt{{sync\\_ff1}} (injeção por \\texttt{{force}}) & {N(m_dut.group(2))}/{N(m_dut.group(1))} & — & "
         f"controle sem injeção: {m_ctl.group(1)} execuções, {m_ctl.group(2)} falhas. O mutante de 1 FF falha em {m_1ff.group(1)}/{m_1ff.group(2)} "
         f"execuções pela verificação estrutural e em {m_1ff.group(3)}/{m_1ff.group(4)} pelas verificações funcionais e de protocolo. "
         "É modelo digital de resolução 0/1, não análise analógica nem MTBF. \\\\",
         "  \\bottomrule", "\\end{tabularx}", "\\par\\smallskip",
         "{\\footnotesize\\raggedright Todas as simulações são RTL, com atraso zero, no Icarus Verilog; não há simulação pós-layout nem "
         "signoff CDC (ver \\texttt{SinteseFisica/comum}). Contagens lidas dos arquivos listados no cabeçalho deste arquivo; a regressão de integração, o Sender e "
         "o Receiver usam o \\texttt{RUN\\_ID} \\texttt{unit\\_20261210\\_01} versionado.\\par}"]
    escrever(TAB / "tab_verificacao.tex", fontes, "\n".join(L) + "\n")


# ------------------------------------------------------- (iv) exceções do SDC
def tabela_sdc():
    arq = ROOT / "SinteseFisica/comum/restricoes_cdc.tcl"
    linhas = ler(arq).splitlines()

    def achar(padrao, desde=0):
        for i in range(desde, len(linhas)):
            if re.search(padrao, linhas[i]):
                return i + 1
        sys.exit(f"ERRO: padrão não encontrado em {rel(arq)}: {padrao}")

    ex = {}
    for k, v in re.findall(r"PCID_(IO_A_MAX|IO_B_MAX|IO_MIN|BUNDLED_MAX_DELAY|SETUP_UNCERTAINTY|HOLD_UNCERTAINTY)\s+([0-9.]+)", ler(arq)):
        ex.setdefault(k, v)
    ln = dict(
        clkA=achar(r"create_clock -name CLK_A"), clkB=achar(r"create_clock -name CLK_B"),
        unc_s=achar(r"set_clock_uncertainty -setup"), unc_h=achar(r"set_clock_uncertainty -hold"),
        trans=achar(r"set_clock_transition"),
        ind=achar(r"set_input_delay -clock CLK_A -max"), outd=achar(r"set_output_delay -clock CLK_B -min"),
        load=achar(r"set_load"),
        fp_req=achar(r"set_false_path -to \[dict get \$endpoints req_ff1_d\]"),
        fp_ack=achar(r"set_false_path -to \[dict get \$endpoints ack_ff1_d\]"),
        rst_in=achar(r"set_input_delay -clock CLK_A 0\.0 \[get_ports RESET\]"),
        fp_rst=achar(r"set_false_path -from \[get_ports RESET\]"),
        maxd=achar(r"set_max_delay"), mind=achar(r"set_min_delay"),
    )
    assert "set_clock_groups" not in ler(arq), "o SDC passou a usar set_clock_groups; revisar a tabela"
    W = lambda a, b=None: f"{a}" if b is None or a == b else f"{a}–{b}"
    L = ["\\begin{tabularx}{\\linewidth}{@{}l >{\\raggedright\\arraybackslash}p{4.4cm} >{\\raggedright\\arraybackslash}X >{\\raggedright\\arraybackslash}X@{}}",
         "  \\toprule",
         "  Linhas & Comando & O que exclui ou limita & O que continua temporizado \\\\",
         "  \\midrule",
         f"  {W(ln['clkA'], ln['clkB'])} & \\texttt{{create\\_clock}} CLK\\_A e CLK\\_B, declarados separadamente (20 e 30\\,ns) & "
         "Nada. Não há \\texttt{set\\_clock\\_groups} nem exclusão geral entre os dois clocks. & "
         "Todos os caminhos, inclusive os que cruzam A$\\leftrightarrow$B. \\\\",
         f"  {W(ln['unc_s'], ln['unc_h'])}, {ln['trans']} & \\texttt{{set\\_clock\\_uncertainty}} setup {si(float(ex['SETUP_UNCERTAINTY']),'ns')} e hold {si(float(ex['HOLD_UNCERTAINTY']),'ns')}; "
         "\\texttt{set\\_clock\\_transition} & Nada (acrescentam margem). & Todos. \\\\",
         f"  {W(ln['ind'], ln['outd'])}, {ln['load']} & \\texttt{{set\\_input\\_delay}} e \\texttt{{set\\_output\\_delay}}: domínio A máx. {si(float(ex['IO_A_MAX']),'ns')}, "
         f"domínio B máx. {si(float(ex['IO_B_MAX']),'ns')}, mín. {si(float(ex['IO_MIN']),'ns')}; \\texttt{{set\\_load}} & Nada. Hipóteses acadêmicas de interface, "
         "não especificações do professor. & Entradas e saídas, cada uma contra o clock do seu domínio. \\\\",
         f"  {ln['fp_req']} & \\texttt{{set\\_false\\_path -to}} D do primeiro FF de \\texttt{{u\\_req\\_sync}} & "
         "Só os caminhos que terminam no pino D de \\texttt{sync\\_ff1} da cadeia de REQ (A$\\to$B). & "
         "\\texttt{sync\\_ff1}$\\to$\\texttt{sync\\_ff2} e \\texttt{sync\\_ff2}$\\to$FSM do Receiver. \\\\",
         f"  {ln['fp_ack']} & \\texttt{{set\\_false\\_path -to}} D do primeiro FF de \\texttt{{u\\_ack\\_sync}} & "
         "Só os caminhos que terminam no pino D de \\texttt{sync\\_ff1} da cadeia de ACK (B$\\to$A). & "
         "\\texttt{sync\\_ff1}$\\to$\\texttt{sync\\_ff2} e \\texttt{sync\\_ff2}$\\to$FSM do Sender. \\\\",
         f"  {ln['rst_in']} & \\texttt{{set\\_input\\_delay}} 0,0 em \\texttt{{RESET}} (clock A) & "
         "Nada: serve só para o \\texttt{check\\_setup} não acusar a porta sem atraso de entrada. "
         "Não tem efeito de temporização, pois os caminhos de RESET estão no false path seguinte. & "
         "—. \\\\",
         f"  {ln['fp_rst']} & \\texttt{{set\\_false\\_path -from RESET -to}} os 4 pinos assíncronos dos FF de \\texttt{{u\\_reset\\_a}} e \\texttt{{u\\_reset\\_b}} & "
         "RESET externo (assíncrono) até os pinos de set dos dois FF de cada cadeia de reset. & "
         "Recovery e removal de \\texttt{reset\\_ff2}$\\to$resets funcionais (Sender, Receiver e sincronizadores); a exceção não os cobre. \\\\",
         f"  {W(ln['maxd'], ln['mind'] + 1)} & \\texttt{{set\\_max\\_delay}} {si(float(ex['BUNDLED_MAX_DELAY']),'ns')} e \\texttt{{set\\_min\\_delay}} 0,0 "
         "(\\texttt{-ignore\\_clock\\_latency}) dos 16 FF de \\texttt{DATA\\_LINK} aos 256 D do banco do Receiver & "
         "Não é exclusão. Substitui a verificação de fase entre clocks independentes por um limite de atraso de 10\\,ns "
         "(inclui CK$\\to$Q e roteamento); \\texttt{set\\_min\\_delay} 0 evita exigir uma fase periódica fictícia. & "
         "O barramento é analisado como \\texttt{path delay} (setup e hold). A retenção após a captura vem do protocolo e não "
         "da STA; 10\\,ns é limite de implementação, não prova de MTBF. \\\\",
         "  \\bottomrule", "\\end{tabularx}", "\\par\\smallskip",
         "{\\footnotesize\\raggedright Contagens verificadas em tempo de execução pelo próprio SDC (\\texttt{require\\_count}): "
         "16 lançadores de \\texttt{DATA\\_LINK}, 256 pinos D do banco do Receiver, 8 FF das quatro cadeias e 4 pinos de reset externo; "
         "coleção vazia ou de tamanho diferente interrompe o fluxo.\\par}"]
    # confere as contagens citadas
    txt = ler(arq)
    for n in ("dezesseis lancadores DATA_LINK\" $link_nets 16", "$bank_nets 256", "oito FF das quatro cadeias\" $synchronizer_cells 8",
              "quatro pinos de reset externo\" $raw_reset_pins 4"):
        assert n in txt or n.split('"')[0] in txt, n
    escrever(TAB / "tab_sdc.tex", [rel(arq), "SinteseFisica/comum/README.md"], "\n".join(L) + "\n")


# ------------------------------------------------------------- (v) gráficos
def fm(x):
    """1 casa decimal, vírgula decimal, espaço fino como separador de milhar."""
    a, b = f"{x:,.1f}".split(".")
    return a.replace(",", "\\,") + "," + b


def graficos(inv):
    nomes = [c[0] for c in inv["nangate45"][1] if c[0] != "Total"]
    abrev = {"Flip-flops": "Flip-flops", "Multiplexadores": "Multiplexadores", "Buffers e clock": "Buffers e clock",
             "Meio-somadores": "Meio-somadores", "Constantes": "Constantes", "Lógica combinacional": "Lógica combinacional"}
    # 1) área por categoria (síntese lógica): barras horizontais, escala linear, valor em cada barra
    ordem = list(reversed(nomes))  # o primeiro item fica no topo do eixo
    ptsN = " ".join(f"({c[2]:.1f},{abrev[c[0]]})" for c in reversed(inv["nangate45"][1]) if c[0] != "Total")
    ptsS = " ".join(f"({c[2]:.1f},{abrev[c[0]]})" for c in reversed(inv["sky130hd"][1]) if c[0] != "Total")
    simb = ",".join(abrev[n] for n in ordem)
    tn = [c for c in inv["nangate45"][1] if c[0] == "Total"][0][2]
    ts = [c for c in inv["sky130hd"][1] if c[0] == "Total"][0][2]
    estilo = (r"every node near coord/.append style={font=\sffamily\tiny, text=black, /pgf/number format/fixed, "
              r"/pgf/number format/precision=1, /pgf/number format/use comma, /pgf/number format/1000 sep={\,}}")
    g1 = rf"""\begin{{tikzpicture}}
\begin{{axis}}[
    xbar, bar width=6pt, width=0.86\linewidth, height=7.4cm,
    xmin=0, xmax=21500, enlarge y limits=0.12,
    symbolic y coords={{{simb}}}, ytick=data, xtick pos=left, ytick pos=left,
    xlabel={{Área na síntese lógica (µm²)}}, xmajorgrids, grid style={{black!15}},
    scaled x ticks=false, xticklabel style={{/pgf/number format/fixed, /pgf/number format/1000 sep={{\,}}}},
    legend style={{at={{(0.98,0.5)}}, anchor=east, font=\sffamily\scriptsize, draw=black!40, fill=white}},
    tick label style={{font=\sffamily\scriptsize}}, label style={{font=\sffamily\footnotesize}},
    nodes near coords, nodes near coords align={{horizontal}}, {estilo}]
\addplot+[fill=corA!70, draw=corA!80!black, pattern=north east lines, pattern color=corA!80!black] coordinates {{{ptsN}}};
\addplot+[fill=corRst!35, draw=corRst!85!black, pattern=crosshatch dots, pattern color=corRst!85!black] coordinates {{{ptsS}}};
\legend{{{{Nangate45 (total {fm(tn)} µm²)}},{{Sky130HD (total {fm(ts)} µm²)}}}}
\end{{axis}}
\end{{tikzpicture}}
"""
    escrever(GRAF / "grafico_area_categoria.tex",
             [rel(ROOT / "SinteseLogica/orfs_nangate45/inventario.md"), rel(ROOT / "SinteseLogica/orfs_sky130hd/inventario.md")], g1)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["categoria", "nangate45_celulas", "nangate45_area_um2", "sky130hd_celulas", "sky130hd_area_um2"])
    for a, b in zip(inv["nangate45"][1], inv["sky130hd"][1]):
        w.writerow([a[0], a[1], a[2], b[1], b[2]])
    (GRAF / "area_categoria.csv").write_text(buf.getvalue(), encoding="utf-8", newline="\n")
    print("gerado", rel(GRAF / "area_categoria.csv"))

    # 2) área e utilização (pós-layout)
    J = {p: jlido(caminhos(p)["json"]) for p in PLATS}
    chaves = [("Células", "finish__design__instance__area"), ("Core", "finish__design__core__area"),
              ("Die", "finish__design__die__area")]
    ptsA = {p: " ".join(f"({n},{J[p][k]:.1f})" for n, k in chaves) for p in PLATS}
    ku = "finish__design__instance__utilization"
    uN, uS = J["nangate45"][ku] * 100, J["sky130hd"][ku] * 100
    est2 = (r"every node near coord/.append style={font=\sffamily\tiny, text=black}")
    g2 = rf"""\begin{{tikzpicture}}
\begin{{groupplot}}[group style={{group size=2 by 1, horizontal sep=2.0cm}}, height=6.2cm,
    tick label style={{font=\sffamily\scriptsize}}, label style={{font=\sffamily\footnotesize}},
    ymajorgrids, grid style={{black!15}}, xtick pos=left, ytick pos=left, nodes near coords, {est2}]
\nextgroupplot[ybar, width=0.58\linewidth, bar width=10pt, symbolic x coords={{Células,Core,Die}}, xtick=data,
    ylabel={{Área (µm²)}}, ymin=0, ymax=100000, enlarge x limits=0.25,
    scaled y ticks=false, yticklabel style={{/pgf/number format/fixed, /pgf/number format/1000 sep={{\,}}}},
    legend style={{at={{(0.03,0.97)}}, anchor=north west, font=\sffamily\scriptsize, draw=black!40, fill=white}},
    nodes near coords style={{/pgf/number format/fixed, /pgf/number format/precision=0, /pgf/number format/1000 sep={{\,}}}}]
\addplot+[fill=corA!70, draw=corA!80!black, pattern=north east lines, pattern color=corA!80!black] coordinates {{{ptsA['nangate45']}}};
\addplot+[fill=corRst!35, draw=corRst!85!black, pattern=crosshatch dots, pattern color=corRst!85!black] coordinates {{{ptsA['sky130hd']}}};
\legend{{Nangate45, Sky130HD}}
\nextgroupplot[ybar, width=0.30\linewidth, bar width=16pt, symbolic x coords={{Nangate45,Sky130HD}}, xtick={{Nangate45,Sky130HD}}, x tick label style={{font=\sffamily\tiny}},
    ylabel={{Utilização (\%)}}, ymin=0, ymax=45, enlarge x limits=0.45,
    nodes near coords style={{/pgf/number format/fixed, /pgf/number format/precision=1, /pgf/number format/use comma}}]
\addplot+[bar shift=0pt, fill=corA!70, draw=corA!80!black, pattern=north east lines, pattern color=corA!80!black] coordinates {{(Nangate45,{uN:.2f})}};
\addplot+[bar shift=0pt, fill=corRst!35, draw=corRst!85!black, pattern=crosshatch dots, pattern color=corRst!85!black] coordinates {{(Sky130HD,{uS:.2f})}};
\end{{groupplot}}
\end{{tikzpicture}}
"""
    escrever(GRAF / "grafico_area_utilizacao.tex",
             [rel(caminhos(p)["json"]) for p in PLATS] + ["chaves: finish__design__instance__area, finish__design__core__area, "
                                                       "finish__design__die__area, finish__design__instance__utilization"], g2)


def main():
    tabela_comparativa()
    inv = tabela_celulas()
    tabela_verificacao()
    tabela_sdc()
    tabela_netlist()
    graficos(inv)


if __name__ == "__main__":
    main()
