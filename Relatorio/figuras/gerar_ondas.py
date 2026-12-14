#!/usr/bin/env python3
"""Versões das formas de onda dimensionadas para a página do relatório.

Reusa o leitor de VCD, as janelas e o desenho de Scripts/gerar_figuras_ondas.py
(mesmos VCDs de Simulacao/etapa2_reg_02, nenhuma simulação nova), mas com menos
sinais por painel, sem título interno e largura de 7 polegadas, para que o texto
fique com cerca de 6-7 pt quando a figura ocupa a largura do texto.
Saída: Relatorio/figuras/ondas/*.png (300 dpi; PDF é ignorado pelo .gitignore).

Uso (na raiz do repositório):  python3 Relatorio/figuras/gerar_ondas.py
Requer matplotlib (como o script original).
"""
import importlib.util
import sys

sys.dont_write_bytecode = True  # não gravar __pycache__ em Scripts/
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SIM = ROOT / "Simulacao" / "etapa2_reg_02"
SAIDA = Path(__file__).resolve().parent / "ondas"

spec = importlib.util.spec_from_file_location("gfo", ROOT / "Scripts" / "gerar_figuras_ondas.py")
g = importlib.util.module_from_spec(spec)
sys.modules["gfo"] = g
spec.loader.exec_module(g)
plt = g.plt
from matplotlib.ticker import MaxNLocator  # noqa: E402

LARGURA = 7.0      # polegadas; a figura é incluída com a largura do texto (~6,4 pol)
ALT_LINHA = 0.19   # polegadas por sinal


def desenhar(caso, nome, linhas, grade, marcas=(), faixas=(), ratios=None):
    """grade: lista de linhas de painéis (t0, t1, subtítulo, tipo); rótulos só na 1.ª coluna."""
    vcd = g.Vcd(SIM / caso / "waveform.vcd")
    grade = grade(vcd) if callable(grade) else grade
    marcas = marcas(vcd) if callable(marcas) else list(marcas)
    faixas = faixas(vcd) if callable(faixas) else list(faixas)
    ncol = max(len(r) for r in grade)
    alt = sum(0.55 + ALT_LINHA * (len(linhas) + 1.0) for _ in grade)
    fig = plt.figure(figsize=(LARGURA, alt), layout="constrained")
    gs = fig.add_gridspec(len(grade), ncol, width_ratios=ratios)
    for r, row in enumerate(grade):
        for c, (t0, t1, sub, tipo) in enumerate(row):
            eixo = fig.add_subplot(gs[r, c:] if len(row) == 1 else gs[r, c])
            g._desenhar_eixo(vcd, eixo, linhas, t0, t1, marcas, faixas, tipo, c == 0, ALT_LINHA)
            eixo.xaxis.set_major_locator(MaxNLocator(nbins=7 if len(row) == 1 else 4))
            if sub:
                eixo.set_title(sub, fontsize=8, loc="left", color="#333333")
    SAIDA.mkdir(exist_ok=True)
    fig.savefig(SAIDA / nome, dpi=300)
    plt.close(fig)
    print("gerado", (SAIDA / nome).relative_to(ROOT))


def janela(f):
    return lambda v: [[(*f(v), None, None)]]


def zooms_reset_hs(v):
    """Só os painéis de zoom (ps) das quatro fases de 011_reset_during_handshake, em grade 2x2."""
    z = [row[1] for row in g.paineis_reset_handshake(v)]
    z = [(t0, t1, f"Fase {k + 1}: {sub}", tipo) for k, (t0, t1, sub, tipo) in enumerate(z)]
    return [z[0:2], z[2:4]]


def reset_inicial(v):
    (a, b), = g.paineis_reset_inicial(v)
    return [[(a[0], a[1], "Liberação do reset em cada domínio (ns)", a[3]),
             (b[0], b[1], "Zoom 0–300 ps: assertion assíncrona", b[3])]]


def faixa_curta(v):
    return [(t0, t1, "") for t0, t1, _ in g.faixa_clk_b_parado(v)]


def main():
    nominal = "003_nominal_complete_s1_a20_b30_p0_7"
    desenhar(nominal, "onda_handshake.png",
             [g.L_CLK_A, g.L_CLK_B, g.L_S_STATE, g.L_LINK, g.L_REQ, g.L_REQ_FF1, g.L_REQ_FF2,
              g.L_R_STATE, g.L_ACK, g.L_ACK_FF1, g.L_ACK_FF2],
             janela(g.janela_handshake(2)), g.marcas_handshake(2))
    desenhar("006_backpressure_stability_s1_a20_b30_p0_7", "onda_backpressure.png",
             [g.L_CLK_B, g.L_OUT_VALID, g.L_OUT_READY, g.L_DATA_OUT, g.L_OUTC],
             g.paineis_backpressure, g.marcas_backpressure)
    desenhar("001_reset_initial_s1_a20_b30_p0_7", "onda_reset_inicial.png",
             [g.L_CLK_A, g.L_CLK_B, g.L_RESET, g.L_RA1, g.L_RST_A, g.L_RB1, g.L_RST_B, g.L_IN_READY],
             reset_inicial, g.marcas_reset_inicial, faixa_curta, ratios=[3, 2])
    desenhar(nominal, "onda_visao_geral.png",
             [g.L_RESET, g.L_IN_VALID, g.L_IN_READY, g.L_CAP, g.L_TRF, g.L_REQ, g.L_ACK, g.L_RCV,
              g.L_RX_DONE, g.L_OUT_VALID, g.L_OUTC, g.L_OUT_DONE],
             janela(g.janela_toda), lambda v: g.marcas_visao_geral(v)[:3])
    desenhar("011_reset_during_handshake_s1_a20_b30_p0_7", "onda_reset_handshake.png",
             [g.L_RESET, g.L_RST_A, g.L_RST_B, g.L_S_STATE, g.L_REQ, g.L_REQ_FF2,
              g.L_R_STATE, g.L_ACK, g.L_ACK_FF2],
             zooms_reset_hs, g.marcas_reset_handshake)


if __name__ == "__main__":
    main()
