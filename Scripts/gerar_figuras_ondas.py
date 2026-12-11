#!/usr/bin/env python3
"""Gera as figuras de formas de onda do relatório a partir dos VCDs preservados.

Lê os VCDs de Simulacao/etapa2_reg_02 (não executa simulação nova) e desenha,
no estilo de um visualizador de ondas, as janelas de tempo que mostram cada
comportamento exigido pelo enunciado. Saída: Documentacao/Figuras/onda_*.png.

Uso, a partir da raiz do repositório:
    python Scripts/gerar_figuras_ondas.py

Requer Python 3.9+ e matplotlib.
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
    janela: object  # função (Vcd) -> (t0_ps, t1_ps)
    marcas: object = None  # função (Vcd) -> list[(t_ps, texto)]
    legenda: str = ""
    extras: dict = field(default_factory=dict)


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


def desenhar(vcd: Vcd, figura: Figura, destino: Path) -> None:
    t0, t1 = figura.janela(vcd)
    n = len(figura.linhas)
    altura_linha = 0.42
    fig, eixo = plt.subplots(figsize=(13, 0.9 + altura_linha * n + 0.6))
    escala = 1 / PS_POR_NS
    largura_ns = (t1 - t0) * escala

    for i, linha in enumerate(figura.linhas):
        base = (n - 1 - i) * 1.0
        baixo, alto = base + 0.15, base + 0.75
        mudancas = vcd.sinal(linha.nome)
        trechos = _trechos(mudancas, t0, t1)
        eixo.axhline(base, color="#e6e6e6", lw=0.6, zorder=0)
        if vcd.largura(linha.nome) == 1:
            transicoes = len(trechos)
            if transicoes > 600:  # clock denso demais para a janela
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
            eixo.plot(xs, ys, color=linha.cor, lw=1.3, drawstyle="default")
        else:
            inclinacao = largura_ns * 0.0025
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
                if (b - a) > largura_ns * 0.012 * max(len(texto), 2) / 2:
                    eixo.text((a + b) / 2, meio, texto, ha="center", va="center", fontsize=7, family="monospace")

    if figura.marcas:
        for t, texto in figura.marcas(vcd):
            if t0 <= t <= t1:
                eixo.axvline(t * escala, color="#d97706", lw=0.9, ls="--", zorder=1)
                eixo.text(t * escala, n - 0.05, texto, rotation=0, fontsize=7.5, color="#b45309",
                          ha="left", va="bottom")

    eixo.set_yticks([(n - 1 - i) + 0.45 for i in range(n)])
    eixo.set_yticklabels([l.rotulo for l in figura.linhas], fontsize=8, family="monospace")
    eixo.set_xlim(t0 * escala, t1 * escala)
    eixo.set_ylim(-0.1, n + 0.35)
    eixo.set_xlabel("tempo (ns)")
    eixo.grid(axis="x", color="#eeeeee", lw=0.6)
    for lado in ("top", "right", "left"):
        eixo.spines[lado].set_visible(False)
    eixo.tick_params(axis="y", length=0)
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


def janela_reset_inicial(v: Vcd):
    t_a = v.primeira(f"{DUT}.reset_sender", "0")
    t_b = v.primeira(f"{DUT}.reset_receiver", "0")
    t_rel = max(t for t, val in v.sinal(f"{TB}.RESET") if val == "0" and t <= min(t_a, t_b))
    return max(0, t_rel - _ns(120)), max(t_a, t_b) + _ns(120)


def marcas_reset_inicial(v: Vcd):
    t_a = v.primeira(f"{DUT}.reset_sender", "0")
    t_b = v.primeira(f"{DUT}.reset_receiver", "0")
    t_rel = max(t for t, val in v.sinal(f"{TB}.RESET") if val == "0" and t <= min(t_a, t_b))
    return [(t_rel, "RESET↓"), (t_a, "libera A"), (t_b, "libera B")]


def _resets_intermediarios(v: Vcd):
    """Subidas de RESET depois da primeira liberação (o reset inicial fica de fora)."""
    liberado = v.primeira(f"{DUT}.reset_sender", "0")
    return [t for t, val in v.sinal(f"{TB}.RESET") if val == "1" and t > liberado]


def janela_reset_meio(v: Vcd):
    resets = _resets_intermediarios(v)
    return resets[0] - _ns(150), resets[-1] + _ns(300)


def marcas_reset_meio(v: Vcd):
    marcas = []
    for t in _resets_intermediarios(v):
        req = v.valor_em(f"{DUT}.req", t - 1)
        ack = v.valor_em(f"{DUT}.ack", t - 1)
        marcas.append((t, f"RESET↑ com REQ={req} ACK={ack}"))
    return marcas


def janela_backpressure(v: Vcd):
    """Fim de uma espera longa com OUT_READY baixo e as aceitações seguintes."""
    inicio_valid = v.primeira(f"{TB}.OUT_VALID", "1")
    pronto = v.primeira(f"{TB}.OUT_READY", "1", depois=inicio_valid)
    fim = v.primeira(f"{TB}.OUT_VALID", "0", depois=pronto)
    return pronto - _ns(600), fim + _ns(120)


def marcas_backpressure(v: Vcd):
    inicio_valid = v.primeira(f"{TB}.OUT_VALID", "1")
    pronto = v.primeira(f"{TB}.OUT_READY", "1", depois=inicio_valid)
    espera = (pronto - inicio_valid) // PS_POR_NS
    return [(pronto, f"OUT_READY↑ após {espera} ns de espera")]


FIGURAS = [
    Figura("onda_01_nominal_visao_geral.png", "003_nominal_complete_s1_a20_b30_p0_7",
           "Visão geral: captura das 16 palavras, 16 handshakes REQ/ACK e leitura externa",
           [L_RESET, L_RST_A, L_RST_B, L_IN_VALID, L_IN_READY, L_S_STATE, L_CAP, L_TRF, L_REQ, L_ACK,
            L_R_STATE, L_RCV, L_RX_DONE, L_OUT_VALID, L_OUT_READY, L_OUTC, L_OUT_DONE],
           janela_toda,
           legenda="Transação completa nos clocks nominais (CLK_A 20 ns, CLK_B 30 ns). Mostra a ordem das fases: "
                   "captura em CLK_A (capture_count 0→16), 16 ciclos REQ/ACK (transfer_count e receive_count), "
                   "RX_DONE só depois da 16ª palavra, leitura externa (output_count) e OUT_DONE no final."),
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
                   "antes de o Sender baixar REQ. data_link permanece estável durante as quatro fases."),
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
           janela_backpressure, marcas_backpressure,
           legenda="Enquanto OUT_VALID está alto e OUT_READY baixo, DATA_OUT e OUT_VALID permanecem estáveis e "
                   "output_count não avança. A palavra só é trocada depois da borda com OUT_READY alto."),
    Figura("onda_08_reset_inicial.png", "001_reset_initial_s1_a20_b30_p0_7",
           "Reset: assertion assíncrona e liberação sincronizada separadamente em cada domínio",
           [L_CLK_A, L_CLK_B, L_RESET, L_RA1, L_RA2, L_RST_A, L_RB1, L_RB2, L_RST_B, L_IN_READY],
           janela_reset_inicial, marcas_reset_inicial,
           legenda="Depois que RESET desce, cada reset_sync desloca 0 por dois FF no próprio clock. "
                   "reset_sender e reset_receiver são liberados em instantes diferentes, cada um alinhado ao seu clock."),
    Figura("onda_09_reset_durante_handshake.png", "011_reset_during_handshake_s1_a20_b30_p0_7",
           "Reset assíncrono em cada fase do handshake REQ/ACK",
           [L_CLK_A, L_CLK_B, L_RESET, L_RST_A, L_RST_B, L_S_STATE, L_TRF, L_REQ, L_ACK, L_R_STATE, L_RCV, L_IN_READY],
           janela_reset_meio, marcas_reset_meio,
           legenda="O teste aplica RESET em cada uma das quatro fases do handshake. Em todas, RESET alto zera "
                   "reset_sender e reset_receiver na hora, sem esperar borda de clock: REQ, ACK, estados e "
                   "contadores voltam ao início, e depois da liberação o Sender volta a aceitar palavras."),
    Figura("onda_10_clk_a_rapido.png", "007_clk_a_faster_s1_a6_b38_p0_7",
           "Handshake com CLK_A muito mais rápido (6 ns) que CLK_B (38 ns)",
           HANDSHAKE, janela_handshake(2), marcas_handshake(2),
           legenda="Com o Sender rápido, ele espera vários ciclos de CLK_A por ACK sincronizado; o protocolo "
                   "não depende da relação entre os clocks."),
    Figura("onda_11_clk_b_rapido.png", "008_clk_b_faster_s1_a46_b6_p0_1",
           "Handshake com CLK_B muito mais rápido (6 ns) que CLK_A (46 ns)",
           HANDSHAKE, janela_handshake(2), marcas_handshake(2),
           legenda="Com o Receiver rápido, ele espera vários ciclos de CLK_B pela descida de REQ; data_link "
                   "continua estável durante todo o ciclo."),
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
        print(f"ok  {destino.relative_to(raiz)}")
    escrever_indice(args.saida)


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
        "Trechos vermelhos indicam valor indefinido (x) antes do reset.",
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
