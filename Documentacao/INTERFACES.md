# Interfaces, temporização digital e validade

Fonte: [Enunciado](Referencias/README.md#enunciado), p.1 §3.1, p.2 §§3.2–3.5 e p.4 §9; contrato da etapa2. O módulo de topo é `handshake_top`. Todos os barramentos de dados têm 16 bits e são tratados como vetores de bits sem operação aritmética ou interpretação de sinal.

## Portas externas

| Porta | Direção | Largura | Domínio e contrato |
|---|---|---:|---|
| CLK_A | Entrada | 1 | Clock independente do Sender; borda de subida; nominal 20 ns/50 MHz |
| CLK_B | Entrada | 1 | Clock independente do Receiver; borda de subida; nominal 30 ns/33,33 MHz |
| RESET | Entrada | 1 | Reset compartilhado ativo alto; assertion assíncrona e liberação local sincronizada |
| DATA_IN | Entrada | 16 | Palavra fornecida pelo ambiente de CLK_A |
| IN_VALID | Entrada | 1 | Ambiente informa DATA_IN válido para aceitação em CLK_A |
| IN_READY | Saída | 1 | Sender pode aceitar entrada no estado de captura, fora do reset, com menos de 16 palavras |
| OUT_READY | Entrada | 1 | Ambiente de CLK_B pode aceitar a palavra apresentada |
| RX_DONE | Saída | 1 | Bloco integral armazenado; permanece alto até reset |
| DATA_OUT | Saída | 16 | Palavra apresentada pelo Receiver; significativa quando OUT_VALID=1 |
| OUT_VALID | Saída | 1 | DATA_OUT válido, apenas após RX_DONE |
| OUT_DONE | Saída | 1 |16 saídas aceitas; permanece alto até reset por decisão do projeto |

A polaridade alta, as frequências nominais, a borda de subida e a persistência de OUT_DONE complementam o enunciado. A persistência de RX_DONE é exigida explicitamente pelo professor. Não existem portas externas REQ, ACK ou de reset individual.

## Captura da entrada

Uma aceitação de entrada é a condição `IN_VALID && IN_READY` imediatamente antes de uma borda de subida de CLK_A. A palavra DATA_IN correspondente é gravada nessa borda. Não há captura em ciclos com qualquer um desses controles baixo. O ambiente deve atender setup/hold de DATA_IN e IN_VALID em torno da borda de aceitação; os valores numéricos de I/O serão definidos na etapa de temporização.

IN_READY permanece disponível durante a coleta de 0 a 15 palavras e é desativado depois da 16ª aceitação. O produtor pode inserir lacunas em IN_VALID. Tentativas adicionais são ignoradas pela ausência de IN_READY e não reiniciam o circuito. Uma nova transação exige reset.

O protocolo do professor só define aceitação no par valid/ready. O testbench controla DATA_IN/IN_VALID longe da borda ativa, mantém a palavra oferecida até sua aceitação e não conta tentativas recusadas como dados transferidos.

## Disponibilização e aceitação da saída

Uma aceitação de saída é `OUT_VALID && OUT_READY` imediatamente antes de `posedge CLK_B`. DATA_OUT nessa borda é a palavra contabilizada pelo ambiente e pelo scoreboard. OUT_READY pode ser alto antes de OUT_VALID, mas isso não causa leitura prematura nem avanço de contador.

Quando OUT_VALID=1 e OUT_READY=0, DATA_OUT e OUT_VALID permanecem estáveis de uma borda B para a seguinte. O consumidor pode aplicar backpressure sem perda da palavra atual. Após uma aceitação, o Receiver apresenta a próxima palavra em ordem; após a 16ª, baixa OUT_VALID e ativa OUT_DONE. Depois disso, manter OUT_READY alto não produz uma 17ª saída.

RX_DONE é ativado depois da recepção integral e na borda em que o Receiver baixa ACK do último handshake. OUT_VALID só sobe na etapa seguinte `R_PREP_OUTPUT`. RX_DONE permanece alto durante a leitura e depois de OUT_DONE.

| Condição | DATA_OUT | OUT_VALID | RX_DONE | OUT_DONE |
|---|---|---|---|---|
| Reset local B ativo | Zero | 0 | 0 | 0 |
| Captura/handshakes do bloco | Sem validade externa | 0 | 0 | 0 |
| Bloco completo, preparação | Preparação de storage[0] | Ainda 0 até preparação registrada | 1 | 0 |
| Saída em progresso | Palavra corrente | 1 | 1 | 0 |
| Backpressure | Palavra corrente estável | 1 estável | 1 | 0 |
| Após 16ª aceitação | Último valor registrado, sem validade | 0 | 1 | 1 |

## Sinais internos e cruzamentos

| Sinal do topo | Origem → destino | Tratamento |
|---|---|---|
| `req` | u_sender/CLK_A → u_req_sync/CLK_B | Dois FF, depois `req_sync_b` para o Receiver |
| `ack` | u_receiver/CLK_B → u_ack_sync/CLK_A | Dois FF, depois `ack_sync_a` para o Sender |
| `data_link[15:0]` | Registrador DATA_LINK do Sender → banco do Receiver | Bundled-data; estabilidade estendida pelo handshake; sem sincronizadores por bit |
| `reset_sender` | u_reset_a → lógica e CDC do domínio A | Reset local alto, liberação por CLK_A |
| `reset_receiver` | u_reset_b → lógica e CDC do domínio B | Reset local alto, liberação por CLK_B |

Os nomes das portas internas de `sender` são CLK_A, RESET_A, DATA_IN, IN_VALID, ACK_SYNC, IN_READY, REQ e DATA_LINK. Os de `receiver` são CLK_B, RESET_B, REQ_SYNC, DATA_LINK, OUT_READY, ACK, RX_DONE, DATA_OUT, OUT_VALID e OUT_DONE.

`cdc_sync` recebe CLK, RESET_SYNC, ASYNC_IN e fornece SYNC_OUT. `reset_sync` recebe CLK, ASYNC_RESET e fornece SYNC_RESET. O primeiro estágio de CDC não faz parte da interface funcional; sua observação hierárquica no testbench serve somente à verificação.

## Reset e ausência de clocks

RESET alto cancela o bloco em qualquer fase, desativa REQ/ACK/valid/flags e zera contadores/estados independentemente dos clocks. A liberação ocorre separadamente após a propagação de zero pelos dois FF do reset em cada domínio. Como os clocks são independentes, os instantes de liberação podem diferir. Os bancos antigos continuam inválidos até uma nova carga completa.

Os dois FF locais precisam de bordas para liberar o reset; não é prometida latência fixa em tempo real se um clock parar. Um domínio liberado antes do outro não deve produzir conclusão falsa: o Sender aguarda ACK sincronizado e o Receiver aguarda REQ sincronizado. O tratamento completo está em [RESET_E_CDC.md](RESET_E_CDC.md).
