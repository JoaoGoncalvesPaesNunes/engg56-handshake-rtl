#!/usr/bin/env bash
# Compila (iverilog -g2012) numa copia em $WORK e roda os TBs unitarios.
# Uso: ./run.sh            -> roda os TBs contra o RTL real
#      ./run.sh --mutantes -> alem disso, injeta mutantes (copia) e exige FAIL
# Sai com codigo != 0 se algum TB falhar (ou se algum mutante sobreviver).
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
SV="$HERE/../../SystemVerilog"
if [ -z "${WORK:-}" ]; then WORK="$(mktemp -d "${TMPDIR:-/tmp}/unitarios_cdc.XXXXXX")"; fi
rm -rf "$WORK"; mkdir -p "$WORK"

rodar() { # $1=tb $2=dut_dir -> imprime saida, retorna status
  local tb="$1" dir="$2"
  iverilog -g2012 -o "$dir/$tb.vvp" "$HERE/$tb.sv" "$dir/${tb#tb_}.sv" 2>"$dir/$tb.cerr" \
    || { cat "$dir/$tb.cerr"; return 2; }
  local out; out="$(cd "$dir" && vvp "$tb.vvp" 2>&1)"; local rc=$?
  echo "$out" | grep -E "PASS|FAIL" | head -2
  [ $rc -eq 0 ] && echo "$out" | grep -q "^PASS" && return 0 || return 1
}

fail=0
mkdir -p "$WORK/real"; cp "$SV/reset_sync.sv" "$SV/cdc_sync.sv" "$WORK/real/"
for tb in tb_reset_sync tb_cdc_sync; do
  rodar "$tb" "$WORK/real" || { echo "==> $tb: FALHOU"; fail=1; }
done
[ $fail -eq 0 ] && echo "==> RTL real: PASS" || echo "==> RTL real: FAIL"

if [ "${1:-}" = "--mutantes" ]; then
  mut() { # nome tb arquivo sed-expr
    local d="$WORK/mut_$1"; mkdir -p "$d"; cp "$SV/reset_sync.sv" "$SV/cdc_sync.sv" "$d/"
    sed -i "$4" "$d/$3"
    if cmp -s "$d/$3" "$SV/$3"; then echo "mutante $1: SED NAO APLICOU"; fail=1; return; fi
    if rodar "$2" "$d" >/dev/null 2>&1; then echo "mutante $1: SOBREVIVEU (ruim)"; fail=1
    else echo "mutante $1: detectado (FAIL)"; fi
  }
  R=reset_sync.sv; C=cdc_sync.sv
  mut r1_um_ff       tb_reset_sync $R 's/assign SYNC_RESET = reset_ff2;/assign SYNC_RESET = reset_ff1;/'
  mut r2_reset_sinc  tb_reset_sync $R 's/posedge CLK or posedge ASYNC_RESET/posedge CLK/'
  mut r3_libera_1clk tb_reset_sync $R "s/reset_ff2 <= reset_ff1;/reset_ff2 <= 1'b0;/"
  mut r4_ff1_nao_set tb_reset_sync $R "0,/reset_ff1 <= 1'b1;/s//reset_ff1 <= 1'b0;/"
  mut r5_ff2_nao_set tb_reset_sync $R "0,/reset_ff2 <= 1'b1;/s//reset_ff2 <= 1'b0;/"
  mut r6_libera_asinc tb_reset_sync $R 's/assign SYNC_RESET = reset_ff2;/assign SYNC_RESET = reset_ff2 \& ASYNC_RESET;/'
  mut c1_um_ff       tb_cdc_sync $C 's/assign SYNC_OUT = sync_ff2;/assign SYNC_OUT = sync_ff1;/'
  mut c2_reset_sinc  tb_cdc_sync $C 's/posedge CLK or posedge RESET_SYNC/posedge CLK/'
  mut c3_bypass_ff1  tb_cdc_sync $C 's/sync_ff2 <= sync_ff1;/sync_ff2 <= ASYNC_IN;/'
  mut c4_ff1_sem_rst tb_cdc_sync $C "0,/sync_ff1 <= 1'b0;/s//sync_ff1 <= sync_ff1;/"
  mut c5_ff2_sem_rst tb_cdc_sync $C "0,/sync_ff2 <= 1'b0;/s//sync_ff2 <= sync_ff2;/"
  mut c6_reset_em_1  tb_cdc_sync $C "0,/sync_ff2 <= 1'b0;/s//sync_ff2 <= 1'b1;/"
  mut c7_saida_direta tb_cdc_sync $C 's/assign SYNC_OUT = sync_ff2;/assign SYNC_OUT = ASYNC_IN;/'
fi
exit $fail
