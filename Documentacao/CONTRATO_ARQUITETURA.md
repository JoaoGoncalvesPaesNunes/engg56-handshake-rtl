# Contrato de integração — etapa 2

Escolhas iniciais aprovadas no pedido da etapa 2: dois clocks de subida independentes (nominais A=20 ns/B=30 ns), RESET ativo alto, assertion assíncrona/deassertion por dois FF em cada domínio, sincronização REQ/ACK por dois FF, bundled-data e uma transação de 16×16 bits por reset. RX_DONE e OUT_DONE persistem até reset. Fonte de prioridade: enunciado original.

Este contrato fixa nomes para permitir RTL e testbench independentes. Os documentos finais descrevem o código efetivamente compilado/testado. Nenhum resultado está presumido aqui.

## Topo e hierarquia

`handshake_top` tem portas maiúsculas exatas: entradas CLK_A, CLK_B, RESET, DATA_IN[15:0], IN_VALID, OUT_READY; saídas IN_READY, RX_DONE, DATA_OUT[15:0], OUT_VALID, OUT_DONE.

Instâncias: `u_sender`, `u_receiver`, `u_req_sync`, `u_ack_sync`, `u_reset_a`, `u_reset_b`.
Sinais internos do topo: `req`, `ack`, `data_link[15:0]`, `req_sync_b`, `ack_sync_a`, `reset_sender`, `reset_receiver`.

Sender: portas CLK_A, RESET_A, DATA_IN[15:0], IN_VALID, ACK_SYNC; saídas IN_READY, REQ, DATA_LINK[15:0]. Internos `capture_count[4:0]`, `transfer_count[4:0]`, `state`, `storage[0:15]` de 16 bits.

Receiver: portas CLK_B, RESET_B, REQ_SYNC, DATA_LINK[15:0], OUT_READY; saídas ACK, RX_DONE, DATA_OUT[15:0], OUT_VALID, OUT_DONE. Internos `receive_count[4:0]`, `output_count[4:0]`, `state`, `storage[0:15]` de 16 bits.

cdc_sync: portas CLK, RESET_SYNC, ASYNC_IN, SYNC_OUT; dois FF `sync_ff1`, `sync_ff2`, somente o segundo fornece SYNC_OUT. reset_sync: CLK, ASYNC_RESET, SYNC_RESET; dois FF `reset_ff1`, `reset_ff2` que assertam 1 assíncronamente e deslocam zero na liberação. Atributo ASYNC_REG nos estágios apropriados. As instâncias são específicas por clock.

## FSM Sender

Enum de três bits: S_CAPTURE=0, S_LOAD=1, S_ASSERT_REQ=2, S_WAIT_ACK_HIGH=3, S_WAIT_ACK_LOW=4, S_DONE=5. Contadores contam 0..16; índices usam [3:0] apenas sob limites válidos.

S_CAPTURE: IN_READY somente fora de reset e enquanto capture_count<16. Captura exclusivamente valid&ready; após a 16ª, capture_count=16 e passa a S_LOAD. Não volta a capturar sem reset.
S_LOAD: registra DATA_LINK=storage[transfer_count[3:0]], mantendo REQ=0, e passa a S_ASSERT_REQ.
S_ASSERT_REQ: somente na borda seguinte ativa REQ=1, passa a S_WAIT_ACK_HIGH.
S_WAIT_ACK_HIGH: ao observar ACK_SYNC=1, desativa REQ e passa a S_WAIT_ACK_LOW.
S_WAIT_ACK_LOW: mantém dados estáveis; só ao observar ACK_SYNC=0 incrementa transfer_count e volta a S_LOAD ou entra em S_DONE ao completar a 16ª.
S_DONE: repouso até reset, sem 17ª captura/requisição. DATA_LINK permanece estável até nova carga ou reset.

## FSM Receiver

Enum de três bits: R_WAIT_REQ=0, R_CAPTURE=1, R_WAIT_REQ_LOW=2, R_PREP_OUTPUT=3, R_OUTPUT=4, R_DONE=5.

R_WAIT_REQ: ACK=0; ao observar REQ_SYNC=1 e receive_count<16, passa a R_CAPTURE sem capturar ainda.
R_CAPTURE: registra exatamente uma palavra em storage[receive_count[3:0]], incrementa receive_count e ativa ACK, passando a R_WAIT_REQ_LOW.
R_WAIT_REQ_LOW: aguarda REQ_SYNC=0, desativa ACK. Se receive_count=16, ativa RX_DONE e passa a R_PREP_OUTPUT; senão retorna a R_WAIT_REQ. Assim a fase final ACK baixo ocorre antes da saída externa.
R_PREP_OUTPUT: com RX_DONE já alto, registra DATA_OUT=storage[0], ativa OUT_VALID e passa a R_OUTPUT.
R_OUTPUT: só avança sob OUT_VALID&OUT_READY; mantém DATA_OUT/OUT_VALID estáveis em backpressure. output_count conta aceitações; após a 16ª desativa OUT_VALID, ativa OUT_DONE e passa a R_DONE.
R_DONE: sem 17ª saída, flags persistentes até reset.

## Reset, validade e CDC

REQ, ACK, dados de interface registrados, flags, estados e contadores têm condição segura de reset. Os bancos storage podem não ter reset: seu conteúdo é inválido até nova carga e não pode ser oferecido como válido antes do bloco completo. As FSMs usam apenas resets locais; controles síncronos usam somente a segunda etapa dos sincronizadores.

O lançamento DATA_LINK antecede REQ por um ciclo A. A captura no Receiver ocorre depois dos dois FF de REQ e de um estado R_CAPTURE separado. Atrasos físicos/skew/setup/hold e metastabilidade não são simulados por este modelo; a implementação física posterior deve verificar o caminho do registrador DATA_LINK para os FF do storage receptor e preservar/analisar controles CDC. Não sincronizar cada bit do barramento de forma independente.

## Verificação esperada

Testbench usa `timescale 1ns/1ps`, estímulos em bordas opostas e amostragem separada de NBA. Casos em execuções separadas com identificador, seed determinística, frequências/fases, scoreboard, VCD e PASS/FAIL por cenário. Verificar 16 entradas/capturas/saídas, protocolo completo, limites e bloqueio da 17ª, dados estáveis, flags persistentes, resets intermediários e liberação desigual. Não enfraquecer checagens para aprovar. Não rodar físico nesta etapa.
