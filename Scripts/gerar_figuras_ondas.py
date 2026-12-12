#!/usr/bin/env python3
"""Gera as figuras de formas de onda do relatório a partir dos VCDs preservados.

Lê os VCDs de Simulacao/etapa2_reg_02 (não executa simulação nova) e desenha,
no estilo de um visualizador de ondas, as janelas de tempo que mostram cada
comportamento exigido pelo enunciado. Saída: Documentacao/Figuras/onda_*.png.

Uso, a partir da raiz do repositório:
    python Scripts/gerar_figuras_ondas.py [--sim DIR] [--saida DIR]

Requer Python 3.9+ e matplotlib (testado com Python 3.14 e matplotlib 3.11.2;
`pip install matplotlib`).

As figuras são renderizadas por este script a partir dos VCDs, não são capturas
do GTKWave. O parser registra só o último valor de cada sinal em cada instante;
glitches de atraso zero dentro do mesmo timestamp (deltas) não aparecem.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Polygon  # noqa: E402

PS_POR_NS = 1000

ESTADOS_SENDER = {0: "CAPTURE", 1: "LOAD", 2: "ASSERT_REQ", 3: "WAIT_ACK_H", 4: "WAIT_ACK_L", 5: "DONE"}
ESTADOS_RECEIVER = {0: "WAIT_REQ", 1: "CAPTURE", 2: "WAIT_REQ_L", 3: "PREP_OUT", 4: "OUTPUT", 5: "DONE"}

TB = "tb_handshake"
DUT = "tb_handshake.dut"


# --------------------------------------------------------------------------- VCD
class Vcd:
    """Leitor mínimo de VCD: guarda as mudanças de cada sinal em picossegundos."""

    def __init__(self, caminho: Path):
        self.caminho = caminho
        self.ids: dict[str, str] = {}  # nome hierárquico -> código
        self.larguras: dict[str, int] = {}
        self.mudancas: dict[str, list[tuple[int, str]]] = {}
        self.fim = 0
        self._ler()

    def _ler(self) -> None:
        escopo: list[str] = []
        tempo = 0
        no_cabecalho = True
        with self.caminho.open(encoding="utf-8", errors="replace") as arquivo:
            for linha in arquivo:
                linha = linha.strip()
                if not linha:
                    continue
                if no_cabecalho:
                    partes = linha.split()
                    if partes[0] == "$scope":
                        escopo.append(partes[2])
                    elif partes[0] == "$upscope":
                        escopo.pop()
                    elif partes[0] == "$var":
                        largura, codigo, nome = int(partes[2]), partes[3], partes[4]
                        completo = ".".join(escopo + [nome])
                        self.ids[completo] = codigo
                        self.larguras[codigo] = largura
                        self.mudancas.setdefault(codigo, [])
                    elif partes[0] == "$enddefinitions":
                        no_cabecalho = False
                    continue
                if linha[0] == "#":
                    tempo = int(linha[1:])
                    self.fim = max(self.fim, tempo)
                elif linha[0] in "bBrR":
                    valor, codigo = linha[1:].split()
                    self._registrar(codigo, tempo, valor)
                elif linha[0] in "01xXzZ":
                    self._registrar(linha[1:], tempo, linha[0])

    def _registrar(self, codigo: str, tempo: int, valor: str) -> None:
        lista = self.mudancas.get(codigo)
        if lista is None:
            return
        if lista and lista[-1][0] == tempo:
            lista[-1] = (tempo, valor)
        elif not lista or lista[-1][1] != valor:
            lista.append((tempo, valor))

    def sinal(self, nome: str) -> list[tuple[int, str]]:
        if nome not in self.ids:
            raise KeyError(f"{self.caminho.name}: sinal {nome} não existe")
        return self.mudancas[self.ids[nome]]

    def largura(self, nome: str) -> int:
        return self.larguras[self.ids[nome]]

    # Consultas usadas para escolher as janelas de tempo -----------------------
    def subidas(self, nome: str, valor: str = "1") -> list[int]:
        return [t for t, v in self.sinal(nome) if _valor_int(v) == _valor_int(valor)]

    def primeira(self, nome: str, valor: str = "1", depois: int = 0) -> int:
        for t in self.subidas(nome, valor):
            if t >= depois:
                return t
        raise ValueError(f"{nome} nunca vale {valor} depois de {depois} ps")

    def valor_em(self, nome: str, tempo: int) -> str:
        atual = "x"
        for t, v in self.sinal(nome):
            if t > tempo:
                break
            atual = v
        return atual


def _valor_int(valor: str) -> int | None:
    try:
        return int(valor, 2)
    except ValueError:
        return None


# ----------------------------------------------------------------------- desenho
@dataclass
class Linha:
    nome: str
    rotulo: str
    formato: str = "hex"  # hex, dec, sender, receiver
    cor: str = "#1b7f3b"


@dataclass
class Figura:
    arquivo: str
    caso: str
    titulo: str
    linhas: list[Linha]
    janela: object  # função (Vcd) -> (t0_ps, t1_ps); ignorada se houver `paineis`
    marcas: object = None  # função (Vcd) -> list[(t_ps, texto)]
    legenda: str = ""
    extras: dict = field(default_factory=dict)
    paineis: object = None  # função (Vcd) -> lista de linhas de painéis (t0, t1, subtítulo, tipo)


def _texto(valor: str, formato: str) -> str:
    numero = _valor_int(valor)
    if numero is None:
        return valor.lower()
    if formato == "sender":
        return ESTADOS_SENDER.get(numero, str(numero))
    if formato == "receiver":
        return ESTADOS_RECEIVER.get(numero, str(numero))
    if formato == "dec":
        return str(numero)
    return f"{numero:04X}"


def _trechos(mudancas, t0, t1):
    """Divide o sinal em trechos (início, fim, valor) dentro da janela."""
    valor = "x"
    trechos = []
    inicio = t0
    for t, v in mudancas:
        if t <= t0:
            valor = v
            continue
        if t >= t1:
            break
        trechos.append((inicio, t, valor))
        inicio, valor = t, v
    trechos.append((inicio, t1, valor))
    return trechos


def _desenhar_eixo(vcd: Vcd, eixo, linhas, t0, t1, marcas, faixas, tipo, mostrar_rotulos, altura_linha):
    """Desenha uma janela [t0, t1] (ps) em um eixo; janelas < 5 ns usam ps no eixo x."""
    n = len(linhas)
    em_ps = (t1 - t0) < 5 * PS_POR_NS
    escala = 1.0 if em_ps else 1 / PS_POR_NS
    largura = (t1 - t0) * escala

    for t_ini, t_fim, texto in faixas:
        if t_fim >= t0 and t_ini <= t1:
            eixo.axvspan(max(t_ini, t0) * escala, min(t_fim, t1) * escala, color="#fde68a", alpha=0.45, lw=0, zorder=0)
            eixo.text((max(t_ini, t0) + min(t_fim, t1)) / 2 * escala, n + 0.85, texto, fontsize=7.5, color="#92400e",
                      ha="center", va="top")

    for i, linha in enumerate(linhas):
        base = (n - 1 - i) * 1.0
        baixo, alto = base + 0.15, base + 0.75
        trechos = _trechos(vcd.sinal(linha.nome), t0, t1)
        eixo.axhline(base, color="#e6e6e6", lw=0.6, zorder=0)
        if vcd.largura(linha.nome) == 1:
            if len(trechos) > 600:  # clock denso demais para a janela
                eixo.fill_between([t0 * escala, t1 * escala], baixo, alto, color=linha.cor, alpha=0.25, lw=0)
                eixo.text((t0 + t1) / 2 * escala, base + 0.45, "clock (denso nesta escala)",
                          ha="center", va="center", fontsize=7, color="#333333")
                continue
            xs, ys = [], []
            for ini, fim, v in trechos:
                nivel = {"1": alto, "0": baixo}.get(v.lower())
                if nivel is None:
                    eixo.fill_between([ini * escala, fim * escala], baixo, alto, color="#d33", alpha=0.3, lw=0)
                    nivel = (baixo + alto) / 2
                xs += [ini * escala, fim * escala]
                ys += [nivel, nivel]
            eixo.plot(xs, ys, color=linha.cor, lw=1.3)
        else:
            inclinacao = largura * 0.0025
            for ini, fim, v in trechos:
                a, b = ini * escala, fim * escala
                d = min(inclinacao, (b - a) / 2)
                meio = (baixo + alto) / 2
                indefinido = _valor_int(v) is None
                pontos = [(a, meio), (a + d, alto), (b - d, alto), (b, meio), (b - d, baixo), (a + d, baixo)]
                eixo.add_patch(Polygon(pontos, closed=True, fill=True,
                                       facecolor="#f3d2d2" if indefinido else "#eef6ee",
                                       edgecolor="#d33" if indefinido else linha.cor, lw=1.0))
                texto = _texto(v, linha.formato)
                if (b - a) > largura * 0.012 * max(len(texto), 2) / 2:
                    eixo.text((a + b) / 2, meio, texto, ha="center", va="center", fontsize=7, family="monospace")

    visiveis = [m for m in marcas if t0 <= m[0] <= t1 and (len(m) < 3 or m[2] in (None, tipo))]
    for k, m in enumerate(visiveis):
        t, texto = m[0], m[1]
        eixo.axvline(t * escala, color="#d97706", lw=0.9, ls="--", zorder=1)
        eixo.text(t * escala, n - 0.05 + 0.45 * (k % 2), texto, fontsize=7.5, color="#b45309",
                  ha="right" if (t - t0) > 0.8 * (t1 - t0) else "left", va="bottom")

    eixo.set_yticks([(n - 1 - i) + 0.45 for i in range(n)])
    eixo.set_yticklabels([l.rotulo for l in linhas] if mostrar_rotulos else [], fontsize=8, family="monospace")
    eixo.set_xlim(t0 * escala, t1 * escala)
    eixo.set_ylim(-0.1, n + 1.0)
    eixo.set_xlabel("tempo (ps)" if em_ps else "tempo (ns)", fontsize=8)
    eixo.ticklabel_format(axis="x", useOffset=False, style="plain")
    eixo.tick_params(axis="x", labelsize=7)
    eixo.grid(axis="x", color="#eeeeee", lw=0.6)
    for lado in ("top", "right", "left"):
        eixo.spines[lado].set_visible(False)
    eixo.tick_params(axis="y", length=0)


def desenhar(vcd: Vcd, figura: Figura, destino: Path) -> None:
    """Uma janela única (`janela`) ou uma grade de painéis (`paineis`: linhas de (t0, t1, subtítulo, tipo))."""
    marcas = figura.marcas(vcd) if figura.marcas else []
    faixas = figura.extras["faixas"](vcd) if "faixas" in figura.extras else []
    n = len(figura.linhas)
    altura_linha = figura.extras.get("altura_linha", 0.42)
    if figura.paineis:
        grade = figura.paineis(vcd)
        altura_painel = 1.3 + altura_linha * (n + 1.3)
        fig = plt.figure(figsize=(16, altura_painel * len(grade) + 0.6))
        gs = fig.add_gridspec(len(grade), 2, width_ratios=[3, 2], hspace=0.5, wspace=0.04)
        for r, linha_painel in enumerate(grade):
            for c, (t0, t1, sub, tipo) in enumerate(linha_painel):
                eixo = fig.add_subplot(gs[r, c:] if len(linha_painel) == 1 else gs[r, c])
                _desenhar_eixo(vcd, eixo, figura.linhas, t0, t1, marcas, faixas, tipo, c == 0, altura_linha)
                eixo.set_title(sub, fontsize=8.5, loc="left", color="#333333")
        altura_total = altura_painel * len(grade) + 0.6
        fig.suptitle(f"{figura.titulo}  |  caso {figura.caso}", fontsize=10, x=0.01, y=1 - 0.1 / altura_total, ha="left", va="top")
        fig.subplots_adjust(left=0.1, right=0.99, top=1 - 0.85 / altura_total, bottom=0.55 / altura_total)
    else:
        t0, t1 = figura.janela(vcd)
        fig, eixo = plt.subplots(figsize=(13, 0.9 + altura_linha * (n + 1.3) + 0.6))
        _desenhar_eixo(vcd, eixo, figura.linhas, t0, t1, marcas, faixas, None, True, altura_linha)
        eixo.set_title(f"{figura.titulo}\ncaso {figura.caso}", fontsize=10, loc="left")
        fig.tight_layout()
    destino.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(destino, dpi=150)
    plt.close(fig)


# ----------------------------------------------------------------- figuras
def _l(nome, rotulo, formato="hex", cor="#1b7f3b"):
    return Linha(nome, rotulo, formato, cor)


AZUL, VERDE, ROXO, CINZA, VERMELHO = "#1d4ed8", "#1b7f3b", "#7c3aed", "#555555", "#b91c1c"

L_CLK_A = _l(f"{TB}.CLK_A", "CLK_A", cor=CINZA)
L_CLK_B = _l(f"{TB}.CLK_B", "CLK_B", cor=CINZA)
L_RESET = _l(f"{TB}.RESET", "RESET", cor=VERMELHO)
L_RST_A = _l(f"{DUT}.reset_sender", "reset_sender", cor=VERMELHO)
L_RST_B = _l(f"{DUT}.reset_receiver", "reset_receiver", cor=VERMELHO)
L_IN_VALID = _l(f"{TB}.IN_VALID", "IN_VALID", cor=AZUL)
L_IN_READY = _l(f"{TB}.IN_READY", "IN_READY", cor=AZUL)
L_DATA_IN = _l(f"{TB}.DATA_IN", "DATA_IN", cor=AZUL)
L_S_STATE = _l(f"{DUT}.u_sender.state", "sender.state", "sender", ROXO)
L_CAP = _l(f"{DUT}.u_sender.capture_count", "capture_count", "dec", ROXO)
L_TRF = _l(f"{DUT}.u_sender.transfer_count", "transfer_count", "dec", ROXO)
L_LINK = _l(f"{DUT}.data_link", "data_link", cor=VERDE)
L_REQ = _l(f"{DUT}.req", "req (A)", cor=VERDE)
L_REQ_FF1 = _l(f"{DUT}.u_req_sync.sync_ff1", "req_sync.ff1 (B)", cor=VERDE)
L_REQ_FF2 = _l(f"{DUT}.u_req_sync.sync_ff2", "req_sync.ff2 (B)", cor=VERDE)
L_ACK = _l(f"{DUT}.ack", "ack (B)", cor=VERDE)
L_ACK_FF1 = _l(f"{DUT}.u_ack_sync.sync_ff1", "ack_sync.ff1 (A)", cor=VERDE)
L_ACK_FF2 = _l(f"{DUT}.u_ack_sync.sync_ff2", "ack_sync.ff2 (A)", cor=VERDE)
L_R_STATE = _l(f"{DUT}.u_receiver.state", "receiver.state", "receiver", ROXO)
L_RCV = _l(f"{DUT}.u_receiver.receive_count", "receive_count", "dec", ROXO)
L_OUTC = _l(f"{DUT}.u_receiver.output_count", "output_count", "dec", ROXO)
L_RX_DONE = _l(f"{TB}.RX_DONE", "RX_DONE", cor=AZUL)
L_OUT_VALID = _l(f"{TB}.OUT_VALID", "OUT_VALID", cor=AZUL)
L_OUT_READY = _l(f"{TB}.OUT_READY", "OUT_READY", cor=AZUL)
L_DATA_OUT = _l(f"{TB}.DATA_OUT", "DATA_OUT", cor=AZUL)
L_OUT_DONE = _l(f"{TB}.OUT_DONE", "OUT_DONE", cor=AZUL)
L_RA1 = _l(f"{DUT}.u_reset_a.reset_ff1", "reset_a.ff1", cor=VERMELHO)
L_RA2 = _l(f"{DUT}.u_reset_a.reset_ff2", "reset_a.ff2", cor=VERMELHO)
L_RB1 = _l(f"{DUT}.u_reset_b.reset_ff1", "reset_b.ff1", cor=VERMELHO)
L_RB2 = _l(f"{DUT}.u_reset_b.reset_ff2", "reset_b.ff2", cor=VERMELHO)

HANDSHAKE = [L_CLK_A, L_CLK_B, L_S_STATE, L_TRF, L_LINK, L_REQ, L_REQ_FF1, L_REQ_FF2,
             L_R_STATE, L_RCV, L_ACK, L_ACK_FF1, L_ACK_FF2]


def _ns(x):
    return int(x * PS_POR_NS)


def janela_handshake(indice):
    """Do LOAD da palavra `indice` até o Sender ver ACK sincronizado baixo."""
    def janela(v: Vcd):
        reqs = v.subidas(f"{DUT}.req", "1")
        inicio = reqs[indice]
        fim_ack = v.primeira(f"{DUT}.u_ack_sync.sync_ff2", "0", depois=v.primeira(f"{DUT}.u_ack_sync.sync_ff2", "1", inicio))
        return inicio - _ns(60), fim_ack + _ns(60)
    return janela


def marcas_handshake(indice):
    def marcas(v: Vcd):
        t_req = v.subidas(f"{DUT}.req", "1")[indice]
        t_ack = v.primeira(f"{DUT}.ack", "1", t_req)
        t_req0 = v.primeira(f"{DUT}.req", "0", t_ack)
        t_ack0 = v.primeira(f"{DUT}.ack", "0", t_req0)
        return [(t_req, "1: REQ↑"), (t_ack, "2: ACK↑"), (t_req0, "3: REQ↓"), (t_ack0, "4: ACK↓")]
    return marcas


def janela_toda(v: Vcd):
    return 0, v.fim


def janela_captura(v: Vcd):
    inicio = v.primeira(f"{DUT}.reset_sender", "0")
    fim = v.primeira(f"{DUT}.u_sender.state", "001")
    return inicio - _ns(80), fim + _ns(60)


def janela_rx_done(v: Vcd):
    t = v.primeira(f"{TB}.RX_DONE", "1")
    return t - _ns(500), t + _ns(400)


def janela_out_done(v: Vcd):
    t = v.primeira(f"{TB}.OUT_DONE", "1")
    return t - _ns(700), t + _ns(150)


def janela_saida(v: Vcd):
    inicio = v.primeira(f"{TB}.RX_DONE", "1")
    fim = v.primeira(f"{TB}.OUT_DONE", "1")
    return inicio - _ns(100), fim + _ns(150)


def _resets_intermediarios(v: Vcd):
    """Subidas de RESET depois da primeira liberação (o reset inicial fica de fora)."""
    liberado = v.primeira(f"{DUT}.reset_sender", "0")
    return [t for t, val in v.sinal(f"{TB}.RESET") if val == "1" and t > liberado]


def _descida_reset(v: Vcd, t_subida: int) -> int:
    """Próxima descida de RESET depois de uma subida."""
    return v.primeira(f"{TB}.RESET", "0", depois=t_subida)


def _evento_anterior(v: Vcd, t_reset: int) -> tuple[int, str]:
    """Última transição de REQ ou ACK antes do RESET (define 'em que fase' o reset caiu)."""
    candidatos = []
    for nome, rotulo in (("req", "REQ"), ("ack", "ACK")):
        for t, val in v.sinal(f"{DUT}.{nome}"):
            if 1 < t < t_reset:
                candidatos.append((t, f"{rotulo}{'↑' if val == '1' else '↓'}"))
    return max(candidatos)


def paineis_reset_handshake(v: Vcd):
    """Para cada RESET intermediário: visão de contexto e zoom de ±400 ps ao redor da subida."""
    linhas = []
    for k, t in enumerate(_resets_intermediarios(v), 1):
        t_ev, nome_ev = _evento_anterior(v, t)
        req = v.valor_em(f"{DUT}.req", t_ev)
        ack = v.valor_em(f"{DUT}.ack", t_ev)
        sub = f"Fase {k}: RESET sobe {t - t_ev} ps depois de {nome_ev} (REQ={req}, ACK={ack})"
        linhas.append([(t - _ns(100), t + _ns(250), f"{sub} - contexto (ns)", "contexto"),
                       (t - 400, t + 400, "zoom do instante do RESET (ps)", "zoom")])
    return linhas


def marcas_reset_handshake(v: Vcd):
    marcas = []
    for t in _resets_intermediarios(v):
        t_ev, nome_ev = _evento_anterior(v, t)
        marcas.append((t, "RESET↑", "contexto"))
        marcas.append((t, "RESET↑", "zoom"))
        marcas.append((t_ev, nome_ev, "zoom"))
    return marcas


def paineis_reset_simples(v: Vcd, antes_ns=300, depois_ns=450):
    """Contexto + zoom para cada RESET intermediário."""
    linhas = []
    for k, t in enumerate(_resets_intermediarios(v), 1):
        linhas.append([(t - _ns(antes_ns), t + _ns(depois_ns), f"RESET intermediário {k}: contexto (ns)", "contexto"),
                       (t - 400, t + 400, "zoom do instante do RESET (ps)", "zoom")])
    return linhas


def marcas_reset_simples(v: Vcd):
    return [(t, f"RESET↑ ({t / PS_POR_NS:.3f} ns)") for t in _resets_intermediarios(v)]


def paineis_restart(v: Vcd):
    """Reset depois de OUT_DONE e a transação seguinte completa."""
    t = _resets_intermediarios(v)[0]
    fim = v.primeira(f"{TB}.OUT_DONE", "1", depois=t)
    return [[(t - _ns(300), t + _ns(450), "RESET depois de OUT_DONE: contexto (ns)", "contexto"),
             (t - 400, t + 400, "zoom do instante do RESET (ps)", "zoom")],
            [(t - _ns(100), fim + _ns(150), "Recomeço: nova captura, 16 handshakes e nova leitura até OUT_DONE (ns)", "contexto")]]


def marcas_restart(v: Vcd):
    t = _resets_intermediarios(v)[0]
    out1 = v.primeira(f"{TB}.OUT_DONE", "1")
    rx2 = v.primeira(f"{TB}.RX_DONE", "1", depois=t)
    out2 = v.primeira(f"{TB}.OUT_DONE", "1", depois=t)
    return [(out1, "OUT_DONE=1", "contexto"), (t, "RESET↑", "contexto"), (t, "RESET↑", "zoom"),
            (rx2, "RX_DONE=1 (2ª transação)", "contexto"), (out2, "OUT_DONE=1 (2ª)", "contexto")]


def paineis_reset_inicial(v: Vcd):
    t_a = v.primeira(f"{DUT}.reset_sender", "0")
    t_b = v.primeira(f"{DUT}.reset_receiver", "0")
    return [[(0, max(t_a, t_b) + _ns(120), "Reset inicial até a liberação nos dois domínios (ns)", "contexto"),
             (0, 300, "zoom de t = 0 a 300 ps: assertion assíncrona do RESET (ps)", "zoom")]]


def marcas_reset_inicial(v: Vcd):
    t_a = v.primeira(f"{DUT}.reset_sender", "0")
    t_b = v.primeira(f"{DUT}.reset_receiver", "0")
    t_rel = max(t for t, val in v.sinal(f"{TB}.RESET") if val == "0" and t <= min(t_a, t_b))
    return [(t_rel, "RESET↓", "contexto"), (t_a, "libera A", "contexto"), (t_b, "libera B", "contexto"),
            (v.primeira(f"{TB}.RESET", "1"), "RESET↑ (1 ps)", "zoom")]


def faixa_clk_b_parado(v: Vcd):
    """Intervalo em que CLK_B fica parado (>100 ns sem transição)."""
    ant = v.sinal(f"{TB}.CLK_B")
    return [(a[0], b[0], "CLK_B parado de propósito (TB: liberação desigual)")
            for a, b in zip(ant, ant[1:]) if b[0] - a[0] > _ns(100)]


def janela_backpressure(v: Vcd):
    """Espera inteira com OUT_READY baixo: de OUT_VALID↑ até a aceitação da palavra."""
    inicio_valid = v.primeira(f"{TB}.OUT_VALID", "1")
    pronto = v.primeira(f"{TB}.OUT_READY", "1", depois=inicio_valid)
    fim = v.primeira(f"{TB}.OUT_VALID", "0", depois=pronto)
    return inicio_valid - _ns(150), fim + _ns(120)


def paineis_backpressure(v: Vcd):
    """Espera inteira (estabilidade) e zoom na aceitação (troca de palavra)."""
    t0, t1 = janela_backpressure(v)
    inicio_valid = v.primeira(f"{TB}.OUT_VALID", "1")
    pronto = v.primeira(f"{TB}.OUT_READY", "1", depois=inicio_valid)
    return [[(t0, t1, "Espera inteira com OUT_READY baixo, até a aceitação (ns)", None)],
            [(pronto - _ns(100), pronto + _ns(300), "Zoom na aceitação: OUT_READY↑ e troca da palavra (ns)", None)]]


def marcas_backpressure(v: Vcd):
    inicio_valid = v.primeira(f"{TB}.OUT_VALID", "1")
    pronto = v.primeira(f"{TB}.OUT_READY", "1", depois=inicio_valid)
    espera = (pronto - inicio_valid) // PS_POR_NS
    return [(inicio_valid, "OUT_VALID↑"), (pronto, f"OUT_READY↑ após {espera} ns de espera")]


def marcas_visao_geral(v: Vcd):
    out1 = v.primeira(f"{TB}.OUT_DONE", "1")
    marcas = [(v.primeira(f"{DUT}.u_sender.state", "001"), "16ª captura -> LOAD"),
              (v.primeira(f"{TB}.RX_DONE", "1"), "RX_DONE↑"), (out1, "OUT_DONE↑")]
    extra = v.primeira(f"{TB}.IN_VALID", "1", depois=out1)
    marcas.append((extra, "IN_VALID↑ extra (IN_READY=0: ignorado)"))
    return marcas


FIGURAS = [
    Figura("onda_01_nominal_visao_geral.png", "003_nominal_complete_s1_a20_b30_p0_7",
           "Visão geral: captura das 16 palavras, 16 handshakes REQ/ACK e leitura externa",
           [L_RESET, L_RST_A, L_RST_B, L_IN_VALID, L_IN_READY, L_CAP, L_TRF, L_REQ, L_ACK,
            L_RCV, L_RX_DONE, L_OUT_VALID, L_OUT_READY, L_OUTC, L_OUT_DONE],
           janela_toda, marcas_visao_geral,
           legenda="Transação completa nos clocks nominais (CLK_A 20 ns, CLK_B 30 ns). Mostra a ordem das fases: "
                   "captura em CLK_A (capture_count 0→16), 16 ciclos REQ/ACK (transfer_count e receive_count), "
                   "RX_DONE só depois da 16ª palavra, leitura externa (output_count) e OUT_DONE no final. Os estados das FSMs "
                   "ficam de fora desta visão geral (são fatias ilegíveis nesta escala; aparecem nas figuras 2 a 5). "
                   "Perto do fim, IN_VALID sobe de novo com IN_READY=0: é uma oferta extra do testbench depois de "
                   "OUT_DONE, que não é aceita (capture_count permanece 16)."),
    Figura("onda_02_captura_entrada.png", "003_nominal_complete_s1_a20_b30_p0_7",
           "Captura das palavras de entrada (IN_VALID && IN_READY na borda de CLK_A)",
           [L_CLK_A, L_RESET, L_RST_A, L_IN_VALID, L_IN_READY, L_DATA_IN, L_CAP, L_S_STATE],
           janela_captura,
           legenda="Após a liberação sincronizada de reset_sender, IN_READY sobe e cada borda de CLK_A com "
                   "IN_VALID e IN_READY altos captura uma palavra e incrementa capture_count. Na 16ª captura "
                   "IN_READY cai e o Sender passa para LOAD."),
    Figura("onda_03_handshake_quatro_fases.png", "003_nominal_complete_s1_a20_b30_p0_7",
           "Um handshake REQ/ACK de quatro fases com sincronizadores de 2 FF (palavra 3)",
           HANDSHAKE, janela_handshake(2), marcas_handshake(2),
           legenda="data_link é carregado em LOAD e só depois REQ sobe (bundled-data). REQ passa por "
                   "ff1→ff2 em CLK_B antes de o Receiver capturar e subir ACK; ACK passa por ff1→ff2 em CLK_A "
                   "antes de o Sender baixar REQ. data_link permanece estável durante as quatro fases. A figura mostra só o "
                   "handshake da palavra 3; a estabilidade de data_link nas 16 palavras foi checada no testbench e "
                   "nos VCDs (16 subidas de REQ, sem mudança de data_link com REQ=1), não é visível aqui."),
    Figura("onda_04_rx_done.png", "003_nominal_complete_s1_a20_b30_p0_7",
           "Último handshake, RX_DONE e início da leitura externa",
           [L_CLK_B, L_REQ, L_ACK, L_R_STATE, L_RCV, L_RX_DONE, L_OUT_VALID, L_OUT_READY, L_DATA_OUT, L_OUTC],
           janela_rx_done,
           legenda="RX_DONE só sobe depois que a 16ª palavra é recebida (receive_count=16). Em seguida o "
                   "Receiver apresenta a primeira palavra em DATA_OUT com OUT_VALID."),
    Figura("onda_05_out_done.png", "003_nominal_complete_s1_a20_b30_p0_7",
           "Fim da leitura externa e OUT_DONE",
           [L_CLK_B, L_OUT_VALID, L_OUT_READY, L_DATA_OUT, L_OUTC, L_R_STATE, L_RX_DONE, L_OUT_DONE],
           janela_out_done,
           legenda="Cada borda de CLK_B com OUT_VALID e OUT_READY altos entrega uma palavra. OUT_DONE sobe após "
                   "a aceitação da 16ª palavra e permanece alto; RX_DONE continua alto até o reset."),
    Figura("onda_06_in_valid_inativo.png", "004_input_valid_gaps_s1_a20_b30_p0_7",
           "Espera na entrada: IN_VALID inativo entre palavras",
           [L_CLK_A, L_IN_VALID, L_IN_READY, L_DATA_IN, L_CAP, L_S_STATE],
           janela_captura,
           legenda="Com IN_VALID baixo nenhuma palavra é capturada e capture_count não avança, mesmo com "
                   "IN_READY alto. A captura só ocorre nas bordas com IN_VALID && IN_READY."),
    Figura("onda_07_out_ready_inativo.png", "006_backpressure_stability_s1_a20_b30_p0_7",
           "Espera na saída: OUT_READY inativo (backpressure)",
           [L_CLK_B, L_OUT_VALID, L_OUT_READY, L_DATA_OUT, L_OUTC, L_R_STATE],
           None, marcas_backpressure,
           legenda="A janela mostra a espera inteira, de OUT_VALID↑ até a aceitação: enquanto OUT_VALID está alto e "
                   "OUT_READY baixo, DATA_OUT e OUT_VALID permanecem estáveis e output_count não avança. A palavra "
                   "só é trocada depois da borda com OUT_READY alto. Painel de baixo: zoom na aceitação, onde se vê a troca de palavra e o avanço de output_count. "
                   "Lacuna declarada: nos VCDs preservados (casos 005/006, 025/026, 045/046) OUT_READY tem sempre o mesmo "
                   "padrão, uma única espera dirigida de 3015 ns; a seed só muda os dados (figura 15, seed 7), então "
                   "não há VCD com outro padrão de OUT_READY.",
           paineis=paineis_backpressure),
    Figura("onda_08_reset_inicial.png", "001_reset_initial_s1_a20_b30_p0_7",
           "Reset: assertion assíncrona (zoom em t = 0) e liberação sincronizada separada em cada domínio",
           [L_CLK_A, L_CLK_B, L_RESET, L_RA1, L_RA2, L_RST_A, L_RB1, L_RB2, L_RST_B, L_IN_READY],
           None, marcas_reset_inicial,
           legenda="Painel da esquerda: depois que RESET desce, cada reset_sync desloca 0 por dois FF no próprio "
                   "clock; reset_sender e reset_receiver são liberados em instantes diferentes, cada um alinhado ao "
                   "seu clock. A faixa amarela é intencional: neste cenário o testbench para CLK_B de propósito "
                   "(`unequal_release`, `run_b=0` em `reset_epoch` de `tb_handshake.sv`) para provar a liberação "
                   "desigual; não é defeito de clock. Painel da direita (zoom em 0 a 300 ps): RESET sobe em 1 ps, "
                   "antes de qualquer borda de clock, e os FF e reset_sender/reset_receiver vão a 1 no mesmo "
                   "instante, o que mostra a assertion assíncrona.",
           extras={"faixas": faixa_clk_b_parado}, paineis=paineis_reset_inicial),
    Figura("onda_09_reset_durante_handshake.png", "011_reset_during_handshake_s1_a20_b30_p0_7",
           "Reset assíncrono durante o handshake REQ/ACK (4 pontos, com zoom e sincronizadores)",
           [L_CLK_A, L_CLK_B, L_RESET, L_RST_A, L_RST_B, L_S_STATE, L_TRF, L_REQ, L_REQ_FF1, L_REQ_FF2,
            L_R_STATE, L_RCV, L_ACK, L_ACK_FF1, L_ACK_FF2],
           None, marcas_reset_handshake,
           legenda="O testbench sobe RESET 123 ps depois de cada evento do handshake (fase 1: REQ↑; fase 2: ACK↑ com "
                   "REQ=1; fase 3: REQ↓ com ACK=1; fase 4: ACK↓, com REQ=0, ou seja, o handshake já terminou e o "
                   "reset cai na fronteira entre dois handshakes). Como 123 ps é minúsculo frente ao período dos "
                   "clocks, cada fase tem um painel de contexto (centenas de ns) e um zoom de ±400 ps em que se vê "
                   "o evento, o RESET↑ e, no mesmo instante, REQ, ACK, os FF dos sincronizadores (req_sync e "
                   "ack_sync), estados e contadores indo a 0, sem esperar borda de clock. Depois da liberação o "
                   "Sender volta a aceitar palavras (ver `restart_after_reset`, figura 13).",
           extras={"altura_linha": 0.3}, paineis=paineis_reset_handshake),
    Figura("onda_10_clk_a_rapido.png", "007_clk_a_faster_s1_a6_b38_p0_7",
           "Handshake com CLK_A muito mais rápido (6 ns) que CLK_B (38 ns)",
           HANDSHAKE, janela_handshake(2), marcas_handshake(2),
           legenda="Com o Sender rápido, ele espera vários ciclos de CLK_A por ACK sincronizado; o protocolo "
                   "não depende da relação entre os clocks. Mostra só a palavra 3; as demais 15 palavras estão no VCD e "
                   "nas checagens do testbench."),
    Figura("onda_11_clk_b_rapido.png", "008_clk_b_faster_s1_a46_b6_p0_1",
           "Handshake com CLK_B muito mais rápido (6 ns) que CLK_A (46 ns)",
           HANDSHAKE, janela_handshake(2), marcas_handshake(2),
           legenda="Com o Receiver rápido, ele espera vários ciclos de CLK_B pela descida de REQ; data_link "
                   "continua estável durante todo o ciclo. Mostra só a palavra 3; as demais 15 palavras estão no VCD e "
                   "nas checagens do testbench."),
    Figura("onda_12_reset_durante_saida.png", "012_reset_during_output_s1_a20_b30_p0_7",
           "Reset durante a leitura externa: RX_DONE, OUT_VALID e contadores limpos pelo RESET",
           [L_CLK_A, L_CLK_B, L_RESET, L_RST_A, L_RST_B, L_RX_DONE, L_OUT_VALID, L_OUT_READY, L_DATA_OUT, L_OUT_DONE,
            L_R_STATE, L_RCV, L_OUTC, L_S_STATE, L_CAP, L_TRF, L_REQ, L_ACK, L_IN_READY],
           None, marcas_reset_simples,
           legenda="Dois resets intermediários do cenário `reset_during_output`, aplicados com RX_DONE=1 e OUT_VALID=1 "
                   "(saída em andamento, OUT_DONE ainda 0; no 1º reset nenhuma palavra foi aceita, output_count=0, "
                   "no 2º já foram aceitas 7). Em cada um, no instante do RESET (zoom de ±400 ps), "
                   "RX_DONE e OUT_VALID caem, receiver/sender voltam ao estado inicial e receive_count, "
                   "output_count, capture_count e transfer_count voltam a 0. O RESET sobe 123 ps depois de uma "
                   "borda de descida de CLK_A; a limpeza é assíncrona.",
           extras={"altura_linha": 0.3}, paineis=paineis_reset_simples),
    Figura("onda_13_restart_apos_reset.png", "018_restart_after_reset_s1_a20_b30_p0_7",
           "Reset depois do fim: RX_DONE e OUT_DONE persistem até o RESET, que os limpa; nova transação completa",
           [L_RESET, L_RST_A, L_RST_B, L_IN_VALID, L_IN_READY, L_CAP, L_TRF, L_RCV, L_RX_DONE, L_OUT_VALID,
            L_OUT_READY, L_OUTC, L_OUT_DONE],
           None, marcas_restart,
           legenda="Cenário `restart_after_reset`. Painel de cima: RX_DONE e OUT_DONE ficaram em 1 desde o fim da "
                   "primeira transação e só caem no RESET (a persistência até o reset, afirmada nas figuras 4 e 5, "
                   "fica demonstrada aqui). Painel de baixo: depois do reset o sistema refaz captura, 16 "
                   "handshakes e leitura, e RX_DONE/OUT_DONE sobem de novo.",
           extras={"altura_linha": 0.3}, paineis=paineis_restart),
    Figura("onda_14_reset_durante_captura.png", "010_reset_during_capture_s1_a20_b30_p0_7",
           "Reset durante a captura das palavras de entrada: capture_count volta a zero",
           [L_CLK_A, L_RESET, L_RST_A, L_RST_B, L_IN_VALID, L_IN_READY, L_DATA_IN, L_CAP, L_S_STATE],
           None, marcas_reset_simples,
           legenda="RESET aplicado no meio da captura (capture_count=7): no instante do RESET (zoom), IN_READY cai e "
                   "capture_count volta a 0; o Sender já estava em CAPTURE e permanece nele. Depois da liberação "
                   "sincronizada IN_READY sobe e a captura recomeça do zero.",
           paineis=paineis_reset_simples),
    Figura("onda_15_out_ready_inativo_seed7.png", "026_backpressure_stability_s7_a20_b30_p0_7",
           "Espera na saída (backpressure) com outros dados (seed 7)",
           [L_CLK_B, L_OUT_VALID, L_OUT_READY, L_DATA_OUT, L_OUTC, L_R_STATE],
           None, marcas_backpressure,
           legenda="Mesma verificação da figura 7 com os dados da seed 7 (caso 026). O padrão de OUT_READY é o mesmo "
                   "(espera dirigida de 3015 ns): a seed muda os dados, não este padrão. Janela da espera "
                   "inteira, de OUT_VALID↑ até a aceitação, e zoom na aceitação. DATA_OUT e OUT_VALID ficam estáveis "
                   "enquanto OUT_READY está baixo.",
           paineis=paineis_backpressure),
]


def main() -> None:
    raiz = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sim", type=Path, default=raiz / "Simulacao" / "etapa2_reg_02")
    parser.add_argument("--saida", type=Path, default=raiz / "Documentacao" / "Figuras")
    args = parser.parse_args()

    cache: dict[str, Vcd] = {}
    for figura in FIGURAS:
        if figura.caso not in cache:
            cache[figura.caso] = Vcd(args.sim / figura.caso / "waveform.vcd")
        destino = args.saida / figura.arquivo
        desenhar(cache[figura.caso], figura, destino)
        print(f"ok  {_mostrar(destino, raiz)}")
    escrever_indice(args.saida)


def _mostrar(destino: Path, raiz: Path) -> Path:
    """Caminho relativo à raiz quando possível; absoluto se a saída estiver fora do repositório."""
    try:
        return destino.resolve().relative_to(raiz)
    except ValueError:
        return destino.resolve()


def escrever_indice(saida: Path) -> None:
    linhas = [
        "# Figuras das formas de onda",
        "",
        "Geradas por `Scripts/gerar_figuras_ondas.py` a partir dos VCDs preservados em "
        "`Simulacao/etapa2_reg_02/` (nenhuma simulação nova). Para gerar de novo:",
        "",
        "```bash",
        "python Scripts/gerar_figuras_ondas.py",
        "```",
        "",
        "Cada janela de tempo é escolhida pelo próprio script a partir dos eventos do VCD "
        "(subida de REQ, RX_DONE, RESET etc.). As linhas tracejadas laranja marcam esses eventos. "
        "Trechos vermelhos indicam valor indefinido (x) antes do reset. Nos painéis de zoom o eixo está em ps.",
        "",
        "**Dependência:** Python 3.9+ e matplotlib (`pip install matplotlib`; testado com Python 3.14 e "
        "matplotlib 3.11.2).",
        "",
        "**Natureza da evidência.** As figuras são renderizadas por este script a partir dos VCDs; não são "
        "capturas do GTKWave. O GTKWave abre os mesmos VCDs (cada caso tem `waveform.vcd` e `.gtkw` em "
        "`Simulacao/etapa2_reg_02/`) e é a ferramenta indicada para inspeção interativa. O leitor de VCD do "
        "script guarda só o último valor de cada sinal por instante, então glitches de atraso zero no mesmo "
        "timestamp não aparecem. Os valores das figuras foram conferidos contra os VCDs.",
        "",
        "**Limites.** Todas as figuras vêm da seed 1 e de simulação RTL com atraso zero. Elas ilustram o "
        "comportamento funcional e a ordem dos eventos; não substituem análise de CDC/temporização e não provam "
        "ausência de metaestabilidade. Não há figura do cenário `ratio_phase_sweep` (fases relativas dos clocks "
        "com bordas quase coincidentes); ele é coberto só pelo regressivo.",
        "",
        "Este arquivo é gerado pelo script; não edite à mão.",
        "",
    ]
    for i, figura in enumerate(FIGURAS, 1):
        linhas += [
            f"## {i}. {figura.titulo}",
            "",
            f"![{figura.titulo}]({figura.arquivo})",
            "",
            f"**Caso:** `{figura.caso}`",
            "",
            figura.legenda,
            "",
        ]
    (saida / "README.md").write_text("\n".join(linhas), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
