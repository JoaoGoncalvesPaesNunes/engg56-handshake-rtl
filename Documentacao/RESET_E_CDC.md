# Reset e comunicação entre domínios de clock

O projeto usa reset externo ativo alto, assertion assíncrona e liberação sincronizada separadamente em CLK_A e CLK_B. REQ e ACK usam cadeias de dois FF no domínio de destino; os 16 bits de dados cruzam como bundled-data, com estabilidade mantida pelo protocolo.

Fontes: [Enunciado](Referencias/README.md#enunciado), p.2 §§3.3–3.5, p.3 §4 e p.4 §6; pedido da etapa2 §§4,6,8; `CONTRATO_ARQUITETURA.md`. O enunciado recomenda a estratégia de reset e cita dois FF como sincronizador típico. O pedido atual fixa essas escolhas. Nenhuma simulação RTL demonstra ausência física de metastabilidade.

## Estrutura de reset

`u_reset_a` e `u_reset_b` instanciam `reset_sync` com os clocks de destino. Cada instância contém reset_ff1/reset_ff2, ambos inicialmente em 1 sob RESET alto. Após RESET externo descer, cada borda local desloca zero: na primeira, ff1=0 e ff2 continua 1; na segunda, ff2=0. SYNC_RESET deriva do segundo FF.

Como as atribuições são não bloqueantes, a liberação do reset local aparece depois da segunda borda. A lógica funcional ainda observa reset ativo nessa borda e passa a operar nas bordas seguintes. A latência de liberação não deve ser confundida com duas bordas de operação normal.

| Condição | Domínio A | Domínio B |
|---|---|---|
| RESET externo sobe | reset_sender sobe independentemente de CLK_A | reset_receiver sobe independentemente de CLK_B |
| RESET externo desce | Aguarda as bordas de CLK_A | Aguarda as bordas de CLK_B |
| Clocks com fases/períodos diferentes | Pode liberar antes ou depois de B | Pode liberar antes ou depois de A |
| Clock local parado | Reset permanece ativo após assertion até haver bordas para liberação | Mesma regra |

Os resets locais inicializam FSMs, contadores, REQ/ACK, interfaces registradas, flags e sincronizadores de controle do próprio domínio. Os dois bancos storage não são apagados: todo o conteúdo antigo é inválido, capture_count/receive_count voltam a zero e não há OUT_VALID antes de completar um novo bloco. Esse mecanismo deve ser verificado em reset durante captura, handshake e saída.

Não há premissa de que ambos os domínios saiam de reset simultaneamente. O Sender pode coletar enquanto o Receiver ainda libera reset; se iniciar REQ, mantém o dado e aguarda ACK. O Receiver liberado primeiro mantém ACK e flags baixos e aguarda REQ sincronizado. A liberação desigual não cria uma transação fictícia.

## Cadeias de controle

| Cruzamento | Lançamento | Primeiro FF de destino | Segundo FF e consumidor |
|---|---|---|---|
| REQ: A→B | `u_sender.REQ` | `u_req_sync.sync_ff1` em CLK_B | `u_req_sync.sync_ff2` → req_sync_b → FSM Receiver |
| ACK: B→A | `u_receiver.ACK` | `u_ack_sync.sync_ff1` em CLK_A | `u_ack_sync.sync_ff2` → ack_sync_a → FSM Sender |

Somente sync_ff2 alimenta a lógica funcional. sync_ff1 deve alimentar apenas o segundo estágio da própria cadeia, salvo observação de teste. O atributo ASYNC_REG identifica a intenção no RTL; a futura síntese e implementação devem confirmar que as cadeias foram preservadas e colocadas de forma adequada. O atributo sozinho não constitui comprovação física.

Um sincronizador reduz a probabilidade de propagação da metastabilidade, sem torná-la zero. A transição pode ser observada em ciclos diferentes conforme fase e resolução física; o protocolo espera níveis e confirmações, sem depender de uma latência analógica exata. Não foi definido MTBF-alvo nem foram fornecidos parâmetros de metastabilidade das células para calcular um MTBF numérico.

## Bundled-data e margem digital nominal

O Sender lança DATA_LINK em S_LOAD e só ativa REQ na próxima borda A, em S_ASSERT_REQ. O Receiver não captura ao primeiro indício de REQ: primeiro há dois FF de sincronização, depois a FSM observa o segundo estágio e entra em R_CAPTURE; a captura acontece na borda B seguinte.

Considere tL como a borda A que registra DATA_LINK; clocks ideais, períodos constantes e propagação lógica ideal, sem metastabilidade. O caso de menor espera aproxima a primeira borda B de amostragem de REQ da borda A que o ativa:

| Evento | Instante relativo no caso de menor espera ideal |
|---|---|
| S_LOAD registra DATA_LINK | tL |
| S_ASSERT_REQ ativa REQ | tL+T_A |
| B1: primeiro FF amostra REQ | Logo depois de tL+T_A |
| B2: segundo FF recebe 1 | B1+T_B |
| B3: FSM observa req_sync_b=1 e entra em R_CAPTURE | B1+2T_B |
| B4: Receiver grava DATA_LINK no banco e ativa ACK | B1+3T_B |

Assim, o intervalo entre a borda de lançamento dos dados e a borda de captura aproxima-se, pelo alto, de **T_A+3T_B**. Esse é o ínfimo do modelo digital ideal com a separação de estados escolhida. Para 20 ns e 30 ns, a referência nominal é **110 ns**. Outras relações de clocks dos testes produzem outros valores; esse número não é uma exigência do professor nem um orçamento físico já validado.

O primeiro FF pode observar REQ uma borda depois, ampliando a latência. Nas bordas coincidentes, a ordenação NBA do simulador também pode adiar a observação; não é necessário escolher uma fase fixa para a função. A análise acima não presume capturar dados na mesma borda em que a FSM percebe REQ.

Entre a 16ª entrada e a primeira carga do enlace há ainda a transição de S_CAPTURE para S_LOAD; ela não integra o orçamento de estabilização de uma palavra já lançada em DATA_LINK. Cada palavra tem sua própria carga e sua própria requisição.

Após a captura, DATA_LINK permanece estável até o Sender observar ACK sincronizado baixo e executar uma nova carga. Portanto há estabilidade durante todas as quatro fases, incluindo o retorno ao repouso. Essa retenção também oferece margem de hold funcional; setup/hold físicos foram analisados na STA da etapa física (`SinteseFisica/`), com os limites ali declarados.

## Caminhos a identificar na síntese e na STA

| Caminho conceitual | Verificação futura necessária |
|---|---|
| Q dos 16 FF de `u_sender.DATA_LINK` → D dos FF de `u_receiver.storage[0:15][15:0]` | Identificar endpoints reais após mapeamento, muxes/enables e atrasos máximos/mínimos de cada bit; comparar com a janela de captura e setup/hold; considerar dispersão entre bits |
| Q de REQ → D de u_req_sync/sync_ff1 | Cruzamento assíncrono intencional, com exceção precisamente documentada |
| Q de ACK → D de u_ack_sync/sync_ff1 | Mesmo tratamento no sentido inverso |
| Q de sync_ff1 → D de sync_ff2 | Trecho síncrono local; preservar cadeia, temporizar e evitar fanout funcional do primeiro estágio |
| Q de sync_ff2 → lógica/FSM no destino | Temporização síncrona normal e observação apenas do segundo estágio |
| RESET externo → cadeias de reset e resets locais | Assertion, liberação por domínio e condições de recovery/removal na implementação escolhida |
| Interfaces DATA_IN/IN_VALID e DATA_OUT/OUT_VALID/OUT_READY | Restrições externas coerentes com cada domínio, a definir e justificar |

Os nomes são hierárquicos do RTL, não garantias de nomes de células/pinos na netlist. A análise deverá usar os nomes efetivamente encontrados. O orçamento físico precisa descontar clock-to-Q, setup, incertezas e diferenças de chegada dos clocks, além de incluir atraso de mux/roteamento. Não aplicar 110 ns mecanicamente como exceção de temporização sem essa derivação e sem confirmar os cenários/corners.

Os clocks são declarados separadamente no SDC (`SinteseFisica/comum/restricoes_cdc.tcl`). Uma exclusão ampla de todos os caminhos A↔B pode ocultar o bundled-data; o que foi excluído (false path só até o D do 1º FF de REQ/ACK e até os pinos de reset cru) e como o barramento foi limitado (`set_max_delay` de 10 ns e `set_min_delay` de 0) está descrito em `SinteseFisica/comum/README.md`. O SDC da entrega não é afirmação de signoff. A aprovação de simulações, de síntese preliminar ou de equivalência lógica não substitui a verificação CDC/STA física descrita no enunciado p.4.

Diagramas editáveis: [reset_cdc.mmd](Diagramas/reset_cdc.mmd) e [handshake_quatro_fases.mmd](Diagramas/handshake_quatro_fases.mmd).
