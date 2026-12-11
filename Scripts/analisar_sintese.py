#!/usr/bin/env python3
"""Resume a síntese lógica: células por categoria e registradores por nome do RTL.

Entradas (para cada plataforma):
  * o relatório `synth_stat.txt` do Yosys (gerado pelo ORFS);
  * uma netlist mapeada (.v) da mesma plataforma.

Saída: um Markdown com as tabelas, impresso na tela ou gravado com --saida.

Uso, a partir da raiz do repositório:
    python Scripts/analisar_sintese.py \
        --stat SinteseLogica/orfs_nangate45/synth_stat.txt \
        --netlist caminho/para/6_final.v --plataforma nangate45 \
        --saida SinteseLogica/orfs_nangate45/inventario.md
"""

from __future__ import annotations

import argparse
import re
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


def categoria(celula: str) -> str:
    nome = celula.removeprefix(PREFIXO_SKY130)
    for nome_cat, padrao in CATEGORIAS:
        if re.match(padrao, nome):
            return nome_cat
    return "Lógica combinacional"


def ler_stat(caminho: Path) -> tuple[list[tuple[str, int, float]], float, float]:
    """Retorna (células, área total, área sequencial) do `stat -liberty`."""
    celulas = []
    total = sequencial = 0.0
    padrao = re.compile(r"^\s*(\d+)\s+(\d[\d.Ee+-]*)\s+\d+\s+\d[\d.Ee+-]*\s+(\S+)\s*$")
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        m = padrao.match(linha)
        if m and m.group(3) not in ("cells",):
            celulas.append((m.group(3), int(m.group(1)), float(m.group(2))))
        if "Chip area for module" in linha:
            total = float(linha.split(":")[-1])
        if "used for sequential elements" in linha:
            sequencial = float(linha.split(":")[1].split("(")[0])
    return celulas, total, sequencial


def ler_registradores(caminho: Path) -> dict[str, Counter]:
    """Agrupa as instâncias de flip-flop pelo nome do registrador no RTL."""
    instancia = re.compile(r"^\s*(\S+)\s+(\\\S+|[A-Za-z_]\S*)\s*\(")
    grupos: dict[str, Counter] = defaultdict(Counter)
    for linha in caminho.read_text(encoding="utf-8", errors="replace").splitlines():
        m = instancia.match(linha)
        if not m:
            continue
        celula, nome = m.groups()
        if categoria(celula) != "Flip-flops":
            continue
        nome = nome.lstrip("\\")
        nome = re.sub(r"\$_.*$", "", nome)  # sufixo do tipo de FF criado pelo Yosys
        nome = re.sub(r"\[\d+\]", "[i]", nome)
        grupos[nome][celula.removeprefix(PREFIXO_SKY130)] += 1
    return grupos


def markdown(plataforma: str, stat: Path, netlist: Path) -> str:
    celulas, total, sequencial = ler_stat(stat)
    por_categoria: dict[str, list[int | float]] = defaultdict(lambda: [0, 0.0])
    for nome, quantidade, area in celulas:
        cat = categoria(nome)
        por_categoria[cat][0] += quantidade
        por_categoria[cat][1] += area
    n_total = sum(q for _, q, _ in celulas)

    saida = [f"### {plataforma}: células por categoria (`{stat.as_posix()}`)", "",
             "| Categoria | Células | Área (µm²) | % da área |", "|---|---:|---:|---:|"]
    for cat, _ in CATEGORIAS:
        if cat in por_categoria:
            q, a = por_categoria[cat]
            saida.append(f"| {cat} | {q} | {a:,.1f} | {100 * a / total:.1f}% |")
    saida += [f"| **Total** | **{n_total}** | **{total:,.1f}** | 100% |", "",
              f"Área sequencial informada pelo Yosys: {sequencial:,.1f} µm² ({100 * sequencial / total:.1f}%).", ""]

    grupos = ler_registradores(netlist)
    saida += [f"### {plataforma}: flip-flops por registrador do RTL (`{netlist.name}`)", "",
              "| Registrador | Bits | Células |", "|---|---:|---|"]
    soma = 0
    for nome, tipos in sorted(grupos.items(), key=lambda kv: (-sum(kv[1].values()), kv[0])):
        bits = sum(tipos.values())
        soma += bits
        descricao = ", ".join(f"{q}× {t}" for t, q in sorted(tipos.items()))
        saida.append(f"| `{nome}` | {bits} | {descricao} |")
    saida += [f"| **Total** | **{soma}** | |", ""]
    return "\n".join(saida)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--stat", type=Path, required=True)
    parser.add_argument("--netlist", type=Path, required=True)
    parser.add_argument("--plataforma", required=True)
    parser.add_argument("--saida", type=Path)
    args = parser.parse_args()
    texto = markdown(args.plataforma, args.stat, args.netlist)
    if args.saida:
        args.saida.write_text(texto, encoding="utf-8", newline="\n")
    print(texto)


if __name__ == "__main__":
    main()
