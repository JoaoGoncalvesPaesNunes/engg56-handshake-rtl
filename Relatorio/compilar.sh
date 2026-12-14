#!/usr/bin/env bash
# Compila Relatorio/relatorio.tex -> Relatorio/relatorio.pdf com xelatex.
#
# Contorno de ambiente: em alguns hosts (ex.: Arch/CachyOS) o formato
# xelatex.fmt não está registrado e o xelatex falha com
# "I can't find the format file `xelatex.fmt'". Se isso ocorrer, o script gera
# o formato num diretório temporário (xetex -ini, sem tocar no sistema) e o
# usa via TEXFORMATS. Onde o xelatex funciona normalmente (ex.: VM da
# disciplina), nada é gerado.
#
# Uso (de qualquer diretório):  bash Relatorio/compilar.sh
# Opcional: REGERAR_DADOS=1 roda antes `python3 -I Relatorio/gerar_dados.py`.
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

if [[ "${REGERAR_DADOS:-0}" == "1" ]]; then
    python3 -I "$DIR/gerar_dados.py"
fi

FMTDIR=""
limpar() { [[ -n "$FMTDIR" ]] && rm -rf "$FMTDIR"; true; }
trap limpar EXIT

probe="$(mktemp -d)"
printf '\\documentclass{article}\\begin{document}x\\end{document}\n' > "$probe/p.tex"
if ! (cd "$probe" && xelatex -interaction=batchmode -halt-on-error p.tex >/dev/null 2>&1); then
    echo "xelatex.fmt indisponível: gerando formato temporário" >&2
    FMTDIR="$(mktemp -d)"
    (cd "$FMTDIR" && xetex -ini -etex -interaction=batchmode -jobname=xelatex '*xelatex.ini' >/dev/null 2>&1) || {
        echo "falha ao gerar xelatex.fmt; veja $FMTDIR/xelatex.log" >&2; trap - EXIT; exit 2; }
    export TEXFORMATS="$FMTDIR:"
fi
rm -rf "$probe"

# Três passagens: sumário, referências cruzadas e contagem de páginas estáveis.
for i in 1 2 3; do
    xelatex -interaction=nonstopmode -halt-on-error relatorio.tex >/dev/null || {
        echo "erro na passagem $i; ver $DIR/relatorio.log" >&2; exit 1; }
done

# Resumo de avisos relevantes.
grep -E "Overfull|Underfull|undefined|Rerun|multiply defined" relatorio.log || true
echo "gerado: $DIR/relatorio.pdf"
