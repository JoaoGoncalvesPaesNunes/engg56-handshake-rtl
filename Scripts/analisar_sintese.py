#!/usr/bin/env python3
"""Resume a síntese lógica: células por categoria, flip-flops por registrador e multiplexadores.

Entradas (para cada plataforma):
  * o relatório `synth_stat.txt` do Yosys (gerado pelo ORFS);
  * as áreas unitárias da Liberty (`--areas`, arquivo "célula área"), porque o `stat` do Yosys
    imprime a coluna de área arredondada a 3 algarismos (ex.: `2.32E+03`) nas linhas grandes;
  * uma netlist mapeada (.v): a de síntese (`1_2_yosys.v`) ou a pós-física (`6_final.v`).

Área de cada categoria = soma de quantidade × área unitária da Liberty. A soma das categorias
é conferida contra o `Chip area` do Yosys; se divergir, o script termina com erro.

Saída: um Markdown com as tabelas, impresso na tela ou gravado com --saida.

Uso, a partir da raiz do repositório:
    python Scripts/analisar_sintese.py --plataforma nangate45 \
        --stat SinteseLogica/orfs_nangate45/synth_stat.txt \
        --areas SinteseLogica/orfs_nangate45/areas_liberty.txt \
        --netlist SinteseLogica/orfs_nangate45/1_2_yosys.v \
        --saida SinteseLogica/orfs_nangate45/inventario.md
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

CATEGORIAS = [
    # (categoria, regex do nome da célula sem o prefixo da biblioteca)
    ("Flip-flops", r"^(DFF|SDFF|dfr|dfs|dfx|dfb|edf|sdf)"),
    ("Multiplexadores", r"^(MUX|mux)"),
    ("Buffers e clock", r"^(BUF|CLKBUF|buf|clkbuf)"),
    ("Meio-somadores", r"^(HA|FA|ha_|fa_)"),
    ("Constantes", r"^(LOGIC0|LOGIC1|conb)"),
    ("Lógica combinacional", r".*"),
]

PREFIXO_SKY130 = "sky130_fd_sc_hd__"
SAIDAS = {"Z", "ZN", "Q", "QN", "Q_N", "X", "Y", "CO", "COUT", "SUM", "HI", "LO"}
SELECAO_MUX = {"S", "S0", "S1"}


def curto(celula: str) -> str:
    return celula.removeprefix(PREFIXO_SKY130)


def categoria(celula: str) -> str:
    nome = curto(celula)
    for nome_cat, padrao in CATEGORIAS:
        if re.match(padrao, nome):
            return nome_cat
    return "Lógica combinacional"


def ler_stat(caminho: Path) -> tuple[list[tuple[str, int, float]], float, float]:
    """Retorna (células com quantidade e área da coluna do stat, área total, área sequencial)."""
    celulas = []
    total = sequencial = 0.0
    padrao = re.compile(r"^\s*(\d+)\s+(\d[\d.Ee+-]*)\s+\d+\s+\d[\d.Ee+-]*\s+(\S+)\s*$")
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        m = padrao.match(linha)
        if m and m.group(3) != "cells":
            celulas.append((m.group(3), int(m.group(1)), float(m.group(2))))
        if "Chip area for module" in linha:
            total = float(linha.split(":")[-1])
        if "used for sequential elements" in linha:
            sequencial = float(linha.split(":")[1].split("(")[0])
    return celulas, total, sequencial


def ler_areas(caminho: Path | None) -> dict[str, float]:
    if caminho is None:
        return {}
    areas = {}
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        partes = linha.split()
        if len(partes) == 2:
            areas[partes[0]] = float(partes[1])
    return areas


# ----------------------------------------------------------------------------- netlist

def ler_instancias(caminho: Path) -> list[tuple[str, str, dict[str, str]]]:
    """Lista (célula, instância, {pino: net}) de uma netlist estrutural do Yosys/OpenROAD."""
    texto = caminho.read_text(encoding="utf-8", errors="replace")
    texto = re.sub(r"//[^\n]*", "", texto)
    resultado = []
    for m in re.finditer(r"^\s*(\S+)\s+(\\\S+|[A-Za-z_]\S*)\s*\((.*?)\)\s*;", texto, re.S | re.M):
        celula, nome, corpo = m.groups()
        if celula in ("module", "input", "output", "wire", "assign"):
            continue
        pinos = {p: n.strip().lstrip("\\").strip() for p, n in re.findall(r"\.(\w+)\(([^()]*)\)", corpo)}
        if pinos:
            resultado.append((celula, nome.lstrip("\\"), pinos))
    return resultado


def nome_registrador(instancia: str) -> str:
    nome = re.sub(r"\$_.*$", "", instancia)  # sufixo do tipo de FF criado pelo Yosys
    return re.sub(r"\[\d+\]", "[i]", nome)


def ler_registradores(instancias) -> dict[str, Counter]:
    """Agrupa as instâncias de flip-flop pelo nome do registrador no RTL."""
    grupos: dict[str, Counter] = defaultdict(Counter)
    for celula, nome, _ in instancias:
        if categoria(celula) == "Flip-flops":
            grupos[nome_registrador(nome)][curto(celula)] += 1
    return grupos


class Grafo:
    """Cargas de cada net, para seguir a saída de um mux até o que ela alimenta."""

    def __init__(self, instancias):
        self.instancias = instancias
        self.cargas: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
        for celula, nome, pinos in instancias:
            for pino, net in pinos.items():
                if pino not in SAIDAS:
                    self.cargas[net].append((celula, nome, pino))

    def destinos(self, net: str, vistos=None):
        """Cargas finais da net, atravessando buffers e inversores de distribuição."""
        vistos = vistos if vistos is not None else set()
        if net in vistos:
            return
        vistos.add(net)
        for celula, nome, pino in self.cargas.get(net, []):
            if re.match(r"^(BUF|CLKBUF|buf|clkbuf)", curto(celula)):
                saida = next((n for c, i, p in self.instancias if i == nome for pp, n in p.items() if pp in SAIDAS), None)
                if saida:
                    yield from self.destinos(saida, vistos)
                    continue
            yield celula, nome, pino


def classificar_mux(celula: str, pinos, grafo: Grafo) -> str:
    saida = next((n for p, n in pinos.items() if p in SAIDAS), None)
    classes = []
    for c, nome, pino in grafo.destinos(saida):
        cat = categoria(c)
        if cat == "Flip-flops":
            reg = nome_registrador(nome)
            if reg.endswith(".storage[i][i]"):
                classes.append("enable de escrita (D de `storage`)")
            elif reg.endswith((".DATA_LINK[i]", ".DATA_OUT[i]")):
                classes.append("carga de `DATA_LINK`/`DATA_OUT`")
            elif "count[i]" in reg:
                classes.append("enable de contador")
            else:
                classes.append("enable de controle (" + reg.split(".")[-1] + ")")
        elif cat == "Multiplexadores" and pino not in SELECAO_MUX:
            classes.append("árvore de leitura (alimenta outro mux)")
        elif cat == "Multiplexadores":
            classes.append("seleção de outro mux")
        else:
            classes.append("alimenta lógica (" + curto(c) + ")")
    return sorted(classes)[0] if classes else "sem carga"


def tabela_muxes(instancias) -> list[str]:
    grafo = Grafo(instancias)
    contagem: Counter = Counter()
    for celula, _, pinos in instancias:
        if categoria(celula) == "Multiplexadores":
            contagem[(curto(celula), classificar_mux(celula, pinos, grafo))] += 1
    if not contagem:
        return []
    saida = ["| Mux | Função (pela carga da saída) | Quantidade |", "|---|---|---:|"]
    for (cel, cls), q in sorted(contagem.items(), key=lambda kv: (kv[0][0], -kv[1])):
        saida.append(f"| `{cel}` | {cls} | {q} |")
    saida.append("")
    # Fanout de seleção dos bits dos contadores de leitura.
    saida += ["| Bit | Pinos de seleção de mux alimentados |", "|---|---:|"]
    for reg in ("u_sender.transfer_count", "u_receiver.output_count"):
        for bit in range(5):
            net = f"{reg}[{bit}]"
            n = sum(1 for c, _, p in grafo.destinos(net) if categoria(c) == "Multiplexadores" and p in SELECAO_MUX)
            if n:
                saida.append(f"| `{net}` | {n} |")
    saida.append("")
    return saida


# ----------------------------------------------------------------------------- markdown

def markdown(plataforma: str, stat: Path, netlist: Path, areas: dict[str, float], rotulo: str) -> str:
    celulas, total, sequencial = ler_stat(stat)
    por_categoria: dict[str, list[int | float]] = defaultdict(lambda: [0, 0.0])
    for nome, quantidade, area_coluna in celulas:
        if nome in areas:
            area = quantidade * areas[nome]
        elif "E" in str(area_coluna).upper() or area_coluna > 1000:
            raise SystemExit(f"sem área unitária da Liberty para {nome} e a coluna do stat está arredondada")
        else:
            area = area_coluna
        cat = categoria(nome)
        por_categoria[cat][0] += quantidade
        por_categoria[cat][1] += area
    n_total = sum(q for _, q, _ in celulas)
    soma = sum(a for _, a in por_categoria.values())
    if abs(soma - total) > 0.01:
        raise SystemExit(f"categorias somam {soma:.3f}, mas o Yosys informa {total:.3f}")
    ff_area = por_categoria["Flip-flops"][1]
    if abs(ff_area - sequencial) > 0.01:
        raise SystemExit(f"FF somam {ff_area:.3f}, mas o Yosys informa área sequencial {sequencial:.3f}")

    saida = [f"### {plataforma}: células por categoria (`{stat.as_posix()}`)", "",
             "| Categoria | Células | Área (µm²) | % da área |", "|---|---:|---:|---:|"]
    for cat, _ in CATEGORIAS:
        if cat in por_categoria:
            q, a = por_categoria[cat]
            saida.append(f"| {cat} | {q} | {a:,.1f} | {100 * a / total:.1f}% |")
    saida += [f"| **Total** | **{n_total}** | **{soma:,.1f}** | 100% |", "",
              f"Área = quantidade × área unitária da Liberty; a soma confere com o `Chip area` do Yosys "
              f"({total:,.3f} µm²). Área sequencial informada pelo Yosys: {sequencial:,.3f} µm² "
              f"({100 * sequencial / total:.2f}%), igual à linha de flip-flops.", ""]

    instancias = ler_instancias(netlist)
    grupos = ler_registradores(instancias)
    saida += [f"### {plataforma}: flip-flops por registrador do RTL ({rotulo}: `{netlist.name}`)", "",
              "| Registrador | Bits | Células |", "|---|---:|---|"]
    soma_ff = 0
    for nome, tipos in sorted(grupos.items(), key=lambda kv: (-sum(kv[1].values()), kv[0])):
        bits = sum(tipos.values())
        soma_ff += bits
        descricao = ", ".join(f"{q}× {t}" for t, q in sorted(tipos.items()))
        saida.append(f"| `{nome}` | {bits} | {descricao} |")
    saida += [f"| **Total** | **{soma_ff}** | |", ""]

    muxes = tabela_muxes(instancias)
    if muxes:
        saida += [f"### {plataforma}: multiplexadores classificados pela carga ({rotulo}: `{netlist.name}`)", ""] + muxes
    return "\n".join(saida)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--stat", type=Path, required=True)
    parser.add_argument("--netlist", type=Path, required=True)
    parser.add_argument("--plataforma", required=True)
    parser.add_argument("--areas", type=Path, help="arquivo 'célula área' extraído da Liberty")
    parser.add_argument("--rotulo", default="netlist", help="origem da netlist (ex.: síntese, pós-físico)")
    parser.add_argument("--saida", type=Path)
    args = parser.parse_args()
    texto = markdown(args.plataforma, args.stat, args.netlist, ler_areas(args.areas), args.rotulo)
    if args.saida:
        args.saida.write_text(texto, encoding="utf-8", newline="\n")
    sys.stdout.write(texto + "\n")


if __name__ == "__main__":
    main()
