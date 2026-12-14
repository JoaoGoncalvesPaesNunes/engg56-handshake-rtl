#!/usr/bin/env bash
# Reproduz a síntese lógica do handshake_top (Etapa 3), sem rodar o ORFS completo:
#   1. síntese GENÉRICA (sem biblioteca), com e sem o passo fsm  -> SinteseLogica/generica/
#   2. mapeamento tecnológico (etapa `synth` do ORFS) nas duas plataformas -> SinteseLogica/orfs_<plataforma>/
#   3. inventários (Scripts/analisar_sintese.py) a partir da netlist de síntese e da netlist final.
# Requer Docker e a imagem openroad/orfs:latest (Yosys 0.68+post, sha1 a5af9d690).
# Uso, na raiz do repositório:  bash SinteseLogica/scripts/sintese_logica.sh
set -euo pipefail

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
IMAGEM="${IMAGEM:-openroad/orfs:latest}"
YOSYS=/OpenROAD-flow-scripts/tools/install/yosys/bin/yosys
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/generica" "$TMP/orfs"

docker_orfs() { docker run --rm -u "$(id -u):$(id -g)" -v "$RAIZ:/work:ro" -v "$TMP:/out" -w /work "$IMAGEM" "$@"; }

# 1. Síntese genérica (o repositório é montado somente para leitura; saídas vão para /out).
docker_orfs "$YOSYS" -l /out/generica/generica_completa.log -s SinteseLogica/scripts/sintese_generica.ys > /dev/null
# `fsm_recode` + `fsm_info` do log da execução COM fsm (seção A1, a primeira em que o passo aparece).
awk '/Executing FSM_RECODE pass/ && !fim {p=1} p {print} /Executing FSM_MAP pass/ && p {p=0; fim=1}' \
  "$TMP/generica/generica_completa.log" > "$TMP/generica/fsm_info.txt"
# Bits de estado que sobraram na netlist genérica (a recodificação cria 6; o de DONE é removido).
{ grep -oE 'u_(sender|receiver)\.state_reg\[[0-9]\]' "$TMP/generica/generica_com_fsm.v" || true; } | sort -u \
  > "$TMP/generica/bits_de_estado.txt"

# 2. Mapeamento tecnológico: só a etapa synth do ORFS, com o mesmo config.mk da síntese física.
for p in nangate45 sky130hd; do
  docker_orfs bash -c "cd /OpenROAD-flow-scripts/flow && make DESIGN_CONFIG=/work/SinteseFisica/$p/config.mk \
    PLATFORM=$p WORK_HOME=/out/orfs/$p FLOW_VARIANT=base NUM_CORES=4 synth > /out/orfs/make_$p.log 2>&1"
  B="$TMP/orfs/$p"
  D="$RAIZ/SinteseLogica/orfs_$p"; mkdir -p "$D"
  cp "$B/reports/$p/handshake_top/base/synth_stat.txt"  "$D/synth_stat.txt"
  cp "$B/reports/$p/handshake_top/base/synth_check.txt" "$D/synth_check.txt"
  cp "$B/logs/$p/handshake_top/base/1_2_yosys.log"      "$D/1_2_yosys.log"
  cp "$B/objects/$p/handshake_top/base/abc.constr"      "$D/abc.constr"
  cp "$B/results/$p/handshake_top/base/1_2_yosys.v"     "$D/1_2_yosys.v"
  # Áreas unitárias da Liberty (o `stat` do Yosys arredonda a coluna de área das linhas grandes).
  LIB=$(sed -n 's/.*-liberty \([^ ]*\.lib\).*/\1/p' "$B/logs/$p/handshake_top/base/1_2_yosys.log" | head -1)
  docker_orfs awk '/^[ \t]*cell[ \t]*\(/ {n=$0; sub(/^[^(]*\(/,"",n); sub(/\).*/,"",n); gsub(/"/,"",n); w=1}
    w && /^[ \t]*area[ \t]*:/ {a=$0; sub(/^[^:]*:[ \t]*/,"",a); sub(/[ \t]*;.*/,"",a); print n, a; w=0}' "$LIB" \
    > "$D/areas_liberty.txt"
done
rm -rf "$RAIZ/SinteseLogica/generica"; mkdir -p "$RAIZ/SinteseLogica/generica"
cp "$TMP"/generica/* "$RAIZ/SinteseLogica/generica/"

# 3. Inventários: netlist de síntese (1_2_yosys.v) e netlist pós-física (6_final.v, só para comparação).
for p in nangate45 sky130hd; do
  D="SinteseLogica/orfs_$p"
  FINAL="SinteseFisica/$p/evidencias/artefatos/results/$p/handshake_top/base/6_final.v"
  (cd "$RAIZ" && python3 -I Scripts/analisar_sintese.py --plataforma "$p" --stat "$D/synth_stat.txt" --areas "$D/areas_liberty.txt" --rotulo "netlist de síntese" \
     --netlist "$D/1_2_yosys.v" --saida "$D/inventario.md" > /dev/null
   python3 -I Scripts/analisar_sintese.py --plataforma "$p" --stat "$D/synth_stat.txt" --areas "$D/areas_liberty.txt" --rotulo "pós-físico" \
     --netlist "$FINAL" --saida "$D/inventario_pos_fisico.md" > /dev/null)
done
echo "Concluído. Saídas em SinteseLogica/generica e SinteseLogica/orfs_*."
