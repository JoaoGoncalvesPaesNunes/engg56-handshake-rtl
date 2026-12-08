# Arquitetura do sistema de comunicação

O circuito `handshake_top` recebe um bloco de 16 palavras de 16 bits, transfere-o entre dois domínios de clock independentes por handshake de quatro fases e disponibiliza o bloco completo por uma segunda interface valid/ready. Sender e Receiver pertencem ao mesmo die. Cada bloco é síncrono ao próprio clock; a comunicação entre os domínios usa controles sincronizados e dados agrupados, ou bundled-data.

Esta descrição segue o contrato local `CONTRATO_ARQUITETURA.md`. Os resultados de execução são registrados separadamente em `RESULTADOS_TESTES.md`; uma decisão arquitetural ou um teste planejado não constitui resultado comprovado.

Fontes: [Enunciado](Referencias/README.md#enunciado), pp.1–4; [Guia](Referencias/README.md#guia), pp.1–3; pedido aprovado da etapa2, §§4–8. Períodos de 20/30ns, borda de subida, reset alto, dois FF e uma transação por reset são decisões atuais do projeto; o professor permite a escolha de frequências, polaridade e implementação apropriada dos sincronizadores.

## Estrutura e responsabilidades

| Fonte | Responsabilidade | Domínio |
|---|---|---|
| `SystemVerilog/handshake_top.sv` | Integrar módulos e manter REQ/ACK/DATA_LINK internos | A e B |
| `SystemVerilog/sender.sv` | Capturar 16 entradas, armazenar o bloco, lançar cada palavra e controlar REQ | CLK_A |
| `SystemVerilog/receiver.sv` | Capturar 16 palavras do enlace e fornecer16 saídas aceitas | CLK_B |
| `SystemVerilog/cdc_sync.sv` | Cadeia de dois FF para cada controle cruzado | Clock de destino |
| `SystemVerilog/reset_sync.sv` | Assertion assíncrona e liberação sincronizada do reset | Uma instância por domínio |
| `SystemVerilog/tb_handshake.sv` | Estímulos, monitores, scoreboard e término PASS/FAIL | Ambiente de verificação |

O topo instancia `u_sender`, `u_receiver`, `u_req_sync`, `u_ack_sync`, `u_reset_a` e `u_reset_b`. A nomenclatura interna é `req`, `ack`, `data_link[15:0]`, `req_sync_b`, `ack_sync_a`, `reset_sender` e `reset_receiver`.

```mermaid
flowchart LR
  IN["DATA_IN / IN_VALID"] --> S
  S --> IR["IN_READY"]
  subgraph A["Domínio CLK_A:20 ns nominal"]
    S["u_sender: banco16x16 + FSM + contadores"]
    ACKS["u_ack_sync:2FF"] -->|ack_sync_a| S
    RA["u_reset_a"] -->|reset_sender| S
  end
  subgraph B["Domínio CLK_B:30 ns nominal"]
    REQS["u_req_sync:2FF"] -->|req_sync_b| R
    R["u_receiver: banco16x16 + FSM + contadores"]
    RB["u_reset_b"] -->|reset_receiver| R
  end
  S -->|req| REQS
  R -->|ack| ACKS
  S ==>|"data_link16: bundled-data"| R
  RESET["RESET externo alto"] --> RA
  RESET --> RB
  OR["OUT_READY"] --> R
  R --> OUT["DATA_OUT / OUT_VALID / RX_DONE / OUT_DONE"]
```

Fonte editável: [Diagramas/blocos.mmd](Diagramas/blocos.mmd). Os resets locais também inicializam os sincronizadores do respectivo domínio, conforme o RTL.

## Sequência de uma transação

1. RESET invalida qualquer bloco parcial, zera controles/contadores/flags e recoloca as FSMs no início. Os bancos de dados não precisam ser apagados; seus conteúdos são inválidos.
2. Depois da liberação local, o Sender aceita entradas somente em `posedge CLK_A` com `IN_VALID && IN_READY`. Após a 16ª aceitação, fecha a entrada até o próximo reset.
3. `S_LOAD` registra uma palavra em `DATA_LINK`; somente na borda A seguinte, `S_ASSERT_REQ` ativa REQ. O barramento permanece estável até o retorno sincronizado de ACK a zero.
4. No Receiver, REQ atravessa dois FF em CLK_B. A FSM observa apenas o segundo estágio, passa a `R_CAPTURE` e captura a palavra numa borda B posterior. ACK sobe na mesma borda da captura.
5. ACK atravessa dois FF em CLK_A; o Sender abaixa REQ. Depois de detectar REQ baixo sincronizado, o Receiver abaixa ACK. O Sender só prepara outra palavra após observar ACK baixo sincronizado.
6. Depois da 16ª captura e da fase de ACK baixo, o Receiver ativa RX_DONE. Uma borda B posterior prepara `DATA_OUT` e OUT_VALID. O bloco é lido na ordem original, avançando apenas em `OUT_VALID && OUT_READY`.
7. Na16ª aceitação externa, OUT_VALID é desativado e OUT_DONE ativado. RX_DONE e OUT_DONE permanecem altos até reset. Não há17ª entrada, captura ou saída nesta transação.

`RX_DONE` indica um bloco completo no Receiver. Não indica que o Sender já observou o retorno de ACK baixo: esse retorno atravessa o sincronizador do domínio A. A saída externa pode começar enquanto o Sender termina essa observação, pois os 16 dados já foram capturados e ACK já foi abaixado.

## Armazenamento, contadores e validade

Cada banco `storage[0:15]` contém 16 registradores de 16 bits:256 bits de dados por bloco e 512 bits nos dois bancos. Esses números descrevem o RTL; não são contagem final de células após síntese. Há ainda DATA_LINK, DATA_OUT, estados, contadores, flags e sincronizadores.

`capture_count` e `transfer_count` pertencem ao Sender; `receive_count` e `output_count`, ao Receiver. Todos têm 5 bits para representar0..16. Um índice de 4 bits só é usado quando a operação garante índice0..15; contar16 exige5 bits e não pode ser confundido com acessar `storage[16]`.

O estado e os contadores controlam validade. A ausência de reset nos bancos evita uma rede de reset desnecessária para dados inválidos e mantém o uso de registradores. DATA_OUT é oferecido como válido somente depois da recepção completa. DATA_LINK só participa de uma requisição depois de uma carga válida. O reset invalida os dados antigos, sem exigir apagá-los.

## Segurança funcional e progresso

Os controles seguem `REQ↑ → ACK↑ → REQ↓ → ACK↓`, sem nova requisição antes do retorno de ACK baixo observado no Sender. Os dois primeiros FF de cada cadeia têm a mesma função de sincronização; somente o segundo alimenta lógica funcional. Não há cadeias independentes nos 16 bits de DATA_LINK.

A correção digital depende de clocks continuarem ativos, RESET permanecer desativado durante a transação completa e o ambiente eventualmente fornecer16 entradas e aceitar16 saídas. Se IN_VALID nunca fornecer uma nova palavra ou OUT_READY permanecer baixo indefinidamente, a espera é comportamento permitido. O testbench deve impor timeout apenas nos cenários que asseguram progresso.

A margem nominal de estabilização e os caminhos físicos pendentes estão em [RESET_E_CDC.md](RESET_E_CDC.md). A simulação RTL não representa metastabilidade analógica, atrasos de roteamento ou signoff CDC. A síntese lógica detalhada e a implementação física definitiva ficam para etapas posteriores em Nangate45 e Sky130HD; os resultados do contador da etapa1 pertencem a outro circuito.
