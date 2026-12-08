# Máquina de estados do Receiver

O módulo `receiver`, instanciado como `u_receiver`, opera em CLK_B. Ele recebe um bloco completo, conclui a fase de ACK baixo do último handshake e só depois oferece palavras ao ambiente externo. Fontes: [Enunciado](Referencias/README.md#enunciado), p.2 §§3.3–3.5, p.3 §§4–5 e p.4 §9; contrato da etapa2.

## Estados e ações

Enumeração `logic [2:0]`. Ações na borda de subida de CLK_B, com RESET_B assíncrono ativo alto. As condições são avaliadas com os valores anteriores à borda.

| Estado | Código | Ação/condição | Próximo estado |
|---|---:|---|---|
| R_WAIT_REQ | 0 | ACK=0. Aguardar REQ_SYNC=1 e receive_count<16 | R_CAPTURE quando há requisição válida |
| R_CAPTURE | 1 | Gravar DATA_LINK em storage[receive_count], incrementar receive_count e ativar ACK | R_WAIT_REQ_LOW |
| R_WAIT_REQ_LOW | 2 | Manter ACK=1 até REQ_SYNC=0. Então baixar ACK | R_WAIT_REQ se há menos de 16; após 16, ativar RX_DONE e ir a R_PREP_OUTPUT |
| R_PREP_OUTPUT | 3 | RX_DONE já alto; registrar storage[0] em DATA_OUT e ativar OUT_VALID | R_OUTPUT |
| R_OUTPUT | 4 | Manter palavra/valid sem aceitação. Sob OUT_VALID&&OUT_READY, contar uma saída e preparar a seguinte | R_OUTPUT até 15 aceitações; após 16ª, baixar OUT_VALID, ativar OUT_DONE e ir a R_DONE |
| R_DONE | 5 | ACK=0, OUT_VALID=0, RX_DONE=1, OUT_DONE=1 | Permanece até reset |

RESET_B leva a R_WAIT_REQ, contadores zero, ACK=0, DATA_OUT=0, OUT_VALID=0, RX_DONE=0 e OUT_DONE=0. Não é necessário apagar storage.

```mermaid
stateDiagram-v2
  [*] --> R_WAIT_REQ
  R_WAIT_REQ --> R_WAIT_REQ: REQ_SYNC=0
  R_WAIT_REQ --> R_CAPTURE: REQ_SYNC=1 e receive_count menor que16
  R_CAPTURE --> R_WAIT_REQ_LOW: captura unica / ACK recebe1
  R_WAIT_REQ_LOW --> R_WAIT_REQ_LOW: REQ_SYNC=1
  R_WAIT_REQ_LOW --> R_WAIT_REQ: REQ_SYNC=0 e menos de16 recebidas / ACK recebe0
  R_WAIT_REQ_LOW --> R_PREP_OUTPUT: REQ_SYNC=0 e16 recebidas / ACK recebe0 e RX_DONE recebe1
  R_PREP_OUTPUT --> R_OUTPUT: DATA_OUT recebe storage[0] / OUT_VALID recebe1
  R_OUTPUT --> R_OUTPUT: sem aceitacao / dados e valid estaveis
  R_OUTPUT --> R_OUTPUT: aceitacao antes da16a / proxima palavra
  R_OUTPUT --> R_DONE:16a aceitacao / OUT_VALID recebe0 e OUT_DONE recebe1
  R_DONE --> R_DONE: aguarda reset
  note right of R_WAIT_REQ
    RESET_B leva qualquer estado a R_WAIT_REQ.
    Banco antigo fica invalido.
  end note
```

Fonte editável: [Diagramas/fsm_receiver.mmd](Diagramas/fsm_receiver.mmd).

## Captura única e handshake final

REQ_SYNC pode permanecer alto durante várias bordas B. Isso não repete a gravação: somente R_CAPTURE escreve uma palavra, e a FSM permanece em R_WAIT_REQ_LOW até observar REQ_SYNC baixo. O retorno a R_WAIT_REQ só acontece após baixar ACK. A próxima requisição depende de o Sender também observar esse retorno.

A 16ª captura faz receive_count chegar a 16, mas RX_DONE ainda não sobe nessa borda. O Receiver espera a queda de REQ sincronizado, baixa ACK e então ativa RX_DONE. Essa escolha permite concluir a quarta fase antes de disponibilizar a saída externa. Não é necessário aguardar o estado S_DONE do Sender: o reconhecimento de ACK baixo no domínio A ainda pode estar em trânsito.

## Contadores, leitura e backpressure

`receive_count[4:0]` contabiliza gravações internas de 0 a 16. Somente valores anteriores0..15 podem indexar o banco em R_CAPTURE. O estado adicional entre detectar REQ e capturar os dados amplia a janela nominal de estabilização do enlace.

`output_count[4:0]` contabiliza aceitações externas de 0 a 16. R_PREP_OUTPUT apresenta a primeira palavra sem contar uma saída. Em R_OUTPUT, uma aceitação com contador anterior k<15 faz o próximo valor apresentado ser storage[k+1]. Com contador anterior15, a aceitação corresponde à16ª palavra: o contador chega a 16, OUT_VALID desce e OUT_DONE sobe. Não ocorre leitura de storage[16].

Durante OUT_VALID=1 e OUT_READY=0, DATA_OUT, OUT_VALID e output_count permanecem estáveis. OUT_READY alto antes de R_OUTPUT ou depois de R_DONE não incrementa o contador.

## Invariantes de verificação

- Cada ciclo completo de REQ/ACK gera exatamente uma captura interna.
- receive_count só muda na captura de R_CAPTURE e por reset.
- Não há OUT_VALID antes de RX_DONE; a primeira palavra não é oferecida no mesmo instante da captura interna final.
- RX_DONE permanece alto até reset, inclusive depois de todas as saídas.
- OUT_DONE só sobe depois da 16ª aceitação e permanece alto até reset.
- A ordem de saída é storage[0]..storage[15], igual à ordem de captura.
- Não há17ª captura ou17ª saída numa transação.
- Toda lógica funcional observa REQ_SYNC do segundo FF; sync_ff1 não alimenta a FSM.

O reset cancela a transação mesmo em backpressure. O próximo bloco começa do índice0, com flags baixas e sem disponibilizar dados antigos. O Receiver pode esperar indefinidamente por REQ ou OUT_READY quando o ambiente não permite progresso; o timeout do teste deve distinguir essa espera permitida de bloqueio inesperado.
