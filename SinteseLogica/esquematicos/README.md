# Esquemáticos (view_rtl / view_mapped)

Equivalentes aos alvos `view_rtl` e `view_mapped` do Guia de Utilização (seções 4.1 e 4.2), gerados em arquivo (DOT, SVG e PNG a 100 dpi) em vez de abertos na tela. Para os diagramas grandes, prefira o SVG (zoom sem perda).

## Como regenerar

Na raiz do repositório: `bash SinteseLogica/scripts/gerar_esquematicos.sh`. O script:

1. roda o Yosys da imagem `openroad/orfs:latest` (Yosys 0.68+post) com [`../scripts/esquematicos.ys`](../scripts/esquematicos.ys), que escreve os `.dot` com `show -format dot -prefix ...`;
2. converte cada `.dot` com `dot -Tsvg` e `dot -Tpng -Gdpi=100` num contêiner `ubuntu:24.04` temporário com `apt-get install graphviz` (a imagem do ORFS não tem Graphviz).

Comandos Yosys (resumo de `esquematicos.ys`):

- **view_rtl**: `read_verilog -sv` dos 5 módulos; `hierarchy -check -top handshake_top`; `proc`; `opt`; `show` de cada módulo. Sem `flatten`, para o topo aparecer em blocos.
- **view_mapped**: `read_liberty -lib NangateOpenCellLibrary_typical.lib`; `read_verilog -sv`; `synth -top handshake_top` (sem `-flatten`); `dfflibmap -liberty`; `abc -liberty`; `opt_clean`; `show`.
- **recorte ORFS**: `read_verilog ../orfs_nangate45/1_2_yosys.v` (a netlist achatada da síntese do ORFS) e `show` de uma seleção (abaixo).

## Arquivos

| Arquivo (`.dot`/`.svg`/`.png`) | O que mostra |
|---|---|
| `rtl_handshake_top` | Topo em blocos: `u_sender`, `u_receiver`, `u_req_sync`/`u_ack_sync` (`cdc_sync`), `u_reset_a`/`u_reset_b` (`reset_sync`) e as redes `req`, `ack`, `data_link`, `req_sync_b`, `ack_sync_a`, `reset_sender`, `reset_receiver`. |
| `rtl_sender`, `rtl_receiver` | Módulo inteiro após `proc; opt` (registradores `$adffe`, banco `storage` como `$memwr_v2`/`$memrd`, contadores, FSM). Denso: usar o SVG ou o PNG com zoom. |
| `rtl_sender_fsm`, `rtl_receiver_fsm` | Recorte só da FSM: registrador `state` e o cone combinacional que calcula `next_state` (seleção `w:next_state %ci*:-$adffe[Q]:-$memrd[DATA]` mais o FF alimentado por `next_state`). Os `$eq`/`$logic_not` à direita decodificam o estado; o `$pmux` escolhe o próximo estado. A elipse `$478`/`$446` no EN é uma rede fora do recorte. |
| `rtl_cdc_sync`, `rtl_reset_sync` | Os dois sincronizadores (dois `$adff` em cadeia). |
| `mapped_nangate45_cdc_sync`, `mapped_nangate45_reset_sync` | Os mesmos sincronizadores mapeados: `DFFR_X1` (cdc_sync, reset 0) e `DFFS_X1` (reset_sync, preset 1), com `INV_X1` porque o reset das células Nangate é ativo em baixo. |
| `orfs_nangate45_sincronizadores` | Recorte da netlist do ORFS (`1_2_yosys.v`, 1956 células, achatada): só os 8 FFs `*sync_ff*`/`*reset_ff*`, as redes entre eles, o `INV_X1` de `RESET` e o `LOGIC0_X1`. Mostra as cadeias `req -> sync_ff1 -> sync_ff2` (CLK_B) e `ack -> ...` (CLK_A), e que o reset local de cada domínio sai do `QN` de `reset_ff2` (`_0008_`, `_0009_`) direto para o `RN` dos FFs. |
| `mapped_nangate45_stat.txt` | `stat` da síntese independente (por módulo). |

## Recortes e avisos

- O topo mapeado não é desenhado: só instancia os 6 submódulos e é idêntico a `rtl_handshake_top`. `sender` e `receiver` mapeados (~940 células cada) não são desenhados: ficariam ilegíveis.
- A síntese de `view_mapped` é a independente do Guia (sem os scripts do ORFS): mesmos 587 FFs, mas 1890 células contra 1956 do ORFS (o ORFS usa `abc_speed.script`, insere buffers etc.). Os números do relatório são os do ORFS (`../orfs_nangate45/`).
- Os nomes `_0008_`, `_0009_`, `_0052_`, `_1967_` do recorte ORFS são os da `1_2_yosys.v` atual; se ela for regenerada com outra numeração, atualizar `esquematicos.ys`.
