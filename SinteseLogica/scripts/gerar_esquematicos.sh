#!/usr/bin/env bash
# Gera os esquemáticos view_rtl / view_mapped (Guia de Utilização, seções 4.1 e 4.2) em SVG e PNG:
#   1. Yosys (Docker openroad/orfs:latest) escreve os .dot (SinteseLogica/scripts/esquematicos.ys);
#   2. Graphviz (instalado num contêiner ubuntu:24.04 temporário; a imagem do ORFS não tem `dot`)
#      converte cada .dot em .svg e .png (100 dpi).
# Saídas em SinteseLogica/esquematicos/. Requer Docker, as imagens openroad/orfs:latest e
# ubuntu:24.04, e rede para o apt-get do graphviz (~30 MB).
# Uso, na raiz do repositório:  bash SinteseLogica/scripts/gerar_esquematicos.sh
set -euo pipefail

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
IMAGEM="${IMAGEM:-openroad/orfs:latest}"
YOSYS=/OpenROAD-flow-scripts/tools/install/yosys/bin/yosys
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
chmod 777 "$TMP"  # o contêiner ubuntu roda como root mas escreve em arquivos já criados pelo usuário

# 1. DOT (repositório montado somente para leitura).
docker run --rm -u "$(id -u):$(id -g)" -v "$RAIZ:/work:ro" -v "$TMP:/out" -w /work "$IMAGEM" \
  "$YOSYS" -q -l /out/esquematicos.log -s SinteseLogica/scripts/esquematicos.ys

# 2. SVG + PNG.
docker run --rm -v "$TMP:/out" ubuntu:24.04 bash -c '
  apt-get update -qq > /dev/null && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq graphviz > /dev/null
  cd /out && for f in *.dot; do dot -Tsvg "$f" -o "${f%.dot}.svg"; dot -Tpng -Gdpi=100 "$f" -o "${f%.dot}.png"; done
  chown -R '"$(id -u):$(id -g)"' /out'

D="$RAIZ/SinteseLogica/esquematicos"; mkdir -p "$D"
cp "$TMP"/*.dot "$TMP"/*.svg "$TMP"/*.png "$TMP/mapped_nangate45_stat.txt" "$D/"
echo "Concluído. Saídas em SinteseLogica/esquematicos/."
