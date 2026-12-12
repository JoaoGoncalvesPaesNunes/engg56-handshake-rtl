#!/usr/bin/env bash
# Converte os layouts finais (webp do ORFS) para PNG sem perdas, na resolução nativa
# (1187x1187 px na Nangate45; 1145x1145 px na Sky130HD; não há reamostragem).
# Uso (a partir da raiz do projeto): bash Relatorio/converter_layouts.sh
# Requer ImageMagick com suporte a WebP (comando "magick"); alternativa em Pillow:
#   python3 -c "from PIL import Image; Image.open('in.webp').save('out.png', optimize=True)"
set -euo pipefail
cd "$(dirname "$0")/.."
for plat in nangate45 sky130hd; do
  src="SinteseFisica/$plat/evidencias/artefatos/reports/$plat/handshake_top/base"
  for img in final_all final_routing final_placement; do
    magick "$src/$img.webp" -strip -define png:compression-level=9 \
      "Relatorio/figuras/layout_${plat}_${img#final_}.png"
  done
done
ls -l Relatorio/figuras/layout_*.png
