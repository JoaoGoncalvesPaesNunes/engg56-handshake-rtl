# Máquina de estados do Sender

O módulo `sender`, instanciado como `u_sender`, pertence ao domínio CLK_A. Sua função é capturar o bloco completo antes de iniciar qualquer requisição e manter uma palavra estável até concluir as quatro fases do handshake. Fontes: [Enunciado](Referencias/README.md#enunciado), p.2 §§3.2–3.3 e p.3 §§4–5; contrato da etapa2.

## Estados e ações

Os estados são codificados em `typedef enum logic [2:0]`. Todas as ações sequenciais ocorrem em `posedge CLK_A`, exceto a assertion assíncrona de RESET_A. As condições da tabela são os valores observados antes da borda; os registradores são atualizados por atribuições não bloqueantes.

| Estado | Código | Ação e permanência | Próximo estado |
|---|---:|---|---|
| S_CAPTURE | 0 | IN_READY permite aceitações enquanto capture_count<16. Sob IN_VALID&&IN_READY, gravar storage[capture_count], incrementar capture_count | S_LOAD após 16ª aceitação; senão permanece |
| S_LOAD | 1 | Com REQ=0, registrar DATA_LINK=storage[transfer_count] | S_ASSERT_REQ |
| S_ASSERT_REQ | 2 | Ativar REQ; DATA_LINK já está registrado há um ciclo A | S_WAIT_ACK_HIGH |
| S_WAIT_ACK_HIGH | 3 | Manter REQ e DATA_LINK enquanto ACK_SYNC=0 | Quando ACK_SYNC=1, baixar REQ e ir a S_WAIT_ACK_LOW |
| S_WAIT_ACK_LOW | 4 | Manter REQ=0 e DATA_LINK estável enquanto ACK_SYNC=1 | Com ACK_SYNC=0, contar o handshake; S_LOAD para palavra seguinte ou S_DONE após 16ª |
| S_DONE | 5 | REQ=0, sem novas capturas ou requisições | Permanece até reset |

RESET_A leva a S_CAPTURE com capture_count=0, transfer_count=0, REQ=0 e DATA_LINK=0. O banco não é apagado; o novo contador de captura invalida o conteúdo anterior.

```mermaid
stateDiagram-v2
  [*] --> S_CAPTURE
  S_CAPTURE --> S_CAPTURE: sem entrada aceita ou menos de16
  S_CAPTURE --> S_LOAD:16a entrada aceita
  S_LOAD --> S_ASSERT_REQ: DATA_LINK recebe storage[idx]
  S_ASSERT_REQ --> S_WAIT_ACK_HIGH: REQ recebe1
  S_WAIT_ACK_HIGH --> S_WAIT_ACK_HIGH: ACK_SYNC=0
  S_WAIT_ACK_HIGH --> S_WAIT_ACK_LOW: ACK_SYNC=1 / REQ recebe0
  S_WAIT_ACK_LOW --> S_WAIT_ACK_LOW: ACK_SYNC=1
  S_WAIT_ACK_LOW --> S_LOAD: ACK_SYNC=0 e menos de16 completas
  S_WAIT_ACK_LOW --> S_DONE: ACK_SYNC=0 e16 completas
  S_DONE --> S_DONE: aguarda reset
  note right of S_CAPTURE
    RESET_A leva qualquer estado a S_CAPTURE.
    Contadores e controles sao reinicializados.
  end note
```

Fonte editável: [Diagramas/fsm_sender.mmd](Diagramas/fsm_sender.mmd).

## Contadores e limites

`capture_count[4:0]` contabiliza entradas aceitas, de 0 a 16. A gravação do banco ocorre apenas para valores0..15. Na16ª aceitação, o valor anterior é15 e o novo valor é16; a FSM deixa S_CAPTURE. Não há caminho normal que retorne à coleta sem reset.

`transfer_count[4:0]` contabiliza handshakes completos, incluindo o retorno sincronizado de ACK a zero. Em S_LOAD, seu valor é0..15. O índice físico usa os 4 bits inferiores somente sob esse limite. Na conclusão da palavra de índice15, o contador chega a 16 e a FSM vai a S_DONE, sem executar outra carga.

Essa distinção impede o estouro de um contador de 4 bits de 15 para 0 e a confusão entre “palavra apresentada” e “palavra reconhecida”. O teste deve conferir que transfer_count não incrementa apenas por REQ alto ou ACK alto.

## Invariantes e janela de dados

- Não há REQ antes da 16ª entrada aceita.
- DATA_LINK só muda numa carga em S_LOAD ou por reset; permanece estável durante REQ alto, durante a espera de ACK baixo e até a próxima carga.
- REQ só sobe em S_ASSERT_REQ, quando o canal anterior já retornou ao repouso e a palavra foi lançada na borda A anterior.
- A FSM usa ACK_SYNC, ligado ao segundo FF de u_ack_sync; não usa ACK bruto nem sync_ff1.
- Cada requisição corresponde a uma única posição do banco. A próxima posição só é preparada após ACK_SYNC=0 em S_WAIT_ACK_LOW.
- Não há17ª captura de entrada nem17ª requisição numa transação.

Os estados S_LOAD e S_ASSERT_REQ são separados para criar margem digital entre o lançamento dos dados e a requisição. O atraso físico admissível desse caminho ainda deve ser analisado; a presença dos estados não substitui STA/CDC. Ver [RESET_E_CDC.md](RESET_E_CDC.md).

## Reset e progresso

Reset durante captura, REQ alto ou espera de ACK cancela o bloco e coloca REQ baixo. O Receiver também recebe reset assíncrono pela entrada externa compartilhada; ambos recomeçam com contadores zero após as liberações locais. Nenhuma parte do bloco anterior é retomada.

Com clocks ativos e Receiver operacional, o Sender termina a transferência mesmo que o consumidor externo aplique backpressure, pois o Receiver armazena o bloco completo antes de escoá-lo. A coleta inicial pode esperar indefinidamente se o produtor não fornecer16 palavras; isso não é deadlock interno.
