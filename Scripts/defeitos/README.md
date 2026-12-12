# Defeito injetado (etapa 4b)

Prova que a regressão falha quando o circuito é defeituoso. Cada mutante é gerado por substituição de texto a partir de `SystemVerilog/*.sv` em **cópias temporárias** (padrão: um diretório temporário novo criado com `tempfile.mkdtemp`, subpasta `mutantes/<id>/`; opção `--trabalho` para fixar o diretório). O RTL do repositório nunca é escrito (hashes SHA-256 conferidos antes e depois).

## Uso

    python3 Scripts/defeitos/executar_defeitos.py [--trabalho DIR] [--saida resumo.json]

Para cada mutante: `iverilog -g2012 -s tb_handshake -o sim.vvp reset_sync.sv cdc_sync.sv sender.sv receiver.sv handshake_top.sv tb_handshake.sv` (nas cópias) e `vvp sim.vvp +CASE=<caso> +SEED=<n> +A_HALF=.. +B_HALF=.. +PHASE_A=.. +PHASE_B=.. +VCD=<arquivo>`. Configuração rápida (segundos no total): 8 casos com seed 1 (`nominal_complete`, `clk_a_faster`, `clk_b_faster`, `out_ready_long_low`, `reset_during_handshake`, `reset_during_output`, `restart_after_reset`, `reset_release_b_first`, nos clocks da regressão oficial) mais `ordering_random` (9/14 ns, fases 1/8) nas seeds 1 a 12. Um mutante é "detectado" se qualquer execução termina com `FAIL` do testbench (código de saída 1), timeout ou erro de compilação-execução; o RTL original (baseline) precisa passar em todas.

Saída: código 0 somente se o baseline passa, o RTL está inalterado e todo mutante não equivalente falha. Gera `resumo_defeitos.json` (por mutante: diff exato, comando, casos que o detectaram, primeira mensagem e código de saída; campo `detectado_com_seeds_oficiais_1_7_42`).

## Mutantes (19)

| Id | Defeito | Detectado por (1ª execução) / mensagem do TB |
|---|---|---|
| M1a | `u_req_sync` com 1 FF (saída = `sync_ff1`) | nominal_complete: "REQ funcional: esperado FF2=0 top=1" |
| M1b | `u_ack_sync` com 1 FF | nominal_complete: "ACK funcional: esperado FF2=0 top=1" |
| M1c | REQ e ACK com 1 FF (`SYNC_OUT = sync_ff1` em `cdc_sync`) | nominal_complete: idem M1a |
| M2a | Sender inverte bit de `DATA_LINK` em `S_WAIT_ACK_HIGH` (REQ=1, antes do ACK) | "DATA_LINK mudou durante ciclo completo do handshake" |
| M2b | `DATA_LINK` muda em `S_WAIT_ACK_LOW` (REQ=0, após captura) | mesma mensagem |
| M3a | Sender pula a palavra 5 | "Lancamento DATA_LINK fora de ordem" |
| M3b | Sender repete a palavra 6 na posição 7 | idem |
| M4a | Reset do Receiver não limpa `RX_DONE` (`initial` = 0) | reset_during_output: "Interfaces/flags inseguras durante reset" |
| M4b | idem para `OUT_DONE` | restart_after_reset (única a detectar): mesma mensagem |
| M4c | ambos | reset_during_output |
| M4d | ambos, sem `initial` (ficam X) | nominal_complete: "Assertion assincrona deixou interfaces inseguras" |
| M5 | ACK cai em `R_WAIT_REQ_LOW` com REQ_SYNC=1 (viola fase 4) | "ACK caiu antes de REQ baixo" |
| M6a | `OUT_VALID` alterna com `OUT_READY=0` na palavra 2 | "DATA_OUT/OUT_VALID instaveis sob backpressure" (só `ordering_random`, seeds 3, 4, 5, 8) |
| M6b | `DATA_OUT` muda com VALID=1/READY=0 na palavra 2 | idem M6a |
| M6c | como M6a, na 1ª palavra (controle) | out_ready_long_low |
| X1 | `reset_sync` libera com 1 FF (`SYNC_RESET = reset_ff1`) | "ResetB caiu: esperado 2 bordas locais, obtido=1" |
| X2 | `reset_sync` sem assertion assíncrona | "Dois FF de reset nao assertaram assincronamente" |
| X3 | Receiver entrega a palavra 3 repetida | "Saida 3: obtido 835a esperado 035b" |
| X4 | Receiver captura `DATA_LINK` um ciclo atrasado | "Armazenamento Receiver incorreto" |

Resultado da última execução: 19/19 detectados, 0 sobreviventes, baseline PASS, RTL inalterado, saída 0.

## Achados

- **M6a/M6b (backpressure no meio do bloco) só são detectados por `ordering_random`, e dependem da seed** (detectado em 3, 4, 5, 8; sobrevive em 1, 2, 6, 7, 9 a 12). Com as seeds da regressão oficial (1, 7, 42) eles **sobrevivem**. O monitor de estabilidade existe e funciona (M6c, defeito na 1ª palavra, é pego por `out_ready_long_low`); a lacuna é de estímulo: os cenários de stall prolongado só seguram a 1ª palavra e a única parada no meio do bloco vem de `OUT_READY` aleatório. Não equivalente; o testbench não foi alterado. Mitigação sem editar o TB: incluir mais seeds em `ordering_random` (o script já varre 1 a 12).
- **Mutantes de 1 FF (M1\*) são pegos pela checagem estrutural/caixa-branca** (compara FF2 com a saída do top via hierarquia), não por violação de protocolo observável nas portas; com zero atraso em simulação RTL, um sincronizador de 1 FF é funcionalmente quase equivalente e o TB o detecta só por olhar dentro do DUT. Refatorar nomes dos FFs quebraria essa detecção.
- M4a/M4b/M4c dependem de reset no meio da operação; só `reset_during_output` e `restart_after_reset` os pegam (M4b só o `restart_after_reset`). Sem `initial`, a ausência de limpeza vira X já no primeiro reset (M4d).
