#!/usr/bin/env bash
# Rasteriza a exportacao PostScript REAL do GTKWave; nao redesenha os sinais.
set -euo pipefail
[[ $# == 2 ]] || { printf 'Uso: bash %s WAVEFORM.ps PREFIXO_NOVO\n' "$0" >&2; exit 2; }
command -v gs >/dev/null || { printf 'Ghostscript ausente; nao sera instalado.\n' >&2; exit 3; }
command -v pdftoppm >/dev/null || { printf 'Poppler ausente; nao sera instalado.\n' >&2; exit 3; }
source_ps=$(realpath -e -- "$1")
prefix=$2
[[ -s "$source_ps" && ! -e "$prefix.png" && ! -e "$prefix.pdf" ]] || { printf 'Entrada vazia ou saida ja existe.\n' >&2; exit 2; }
gs -q -dSAFER -dBATCH -dNOPAUSE -dAutoRotatePages=/All -sDEVICE=pdfwrite -sOutputFile="$prefix.pdf" "$source_ps"
# Poppler respeita a orientacao /Rotate do PDF gerado a partir do PS.
pdftoppm -singlefile -png -r 160 "$prefix.pdf" "$prefix"
[[ -s "$prefix.png" && -s "$prefix.pdf" ]]
sha256sum -- "$source_ps" "$prefix.png" "$prefix.pdf"
