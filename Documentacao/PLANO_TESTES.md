# Plano de verificação funcional

O plano histórico abaixo foi preservado. A organização atual acrescenta testes unitários de Sender/Receiver e amplia a integração, conforme [VERIFICACAO_FUNCIONAL.md](VERIFICACAO_FUNCIONAL.md). Os 18 CASEs originais continuam na regressão ampliada.

A verificação utiliza `tb_handshake.sv`, autochecável e reproduzível, com clocks independentes, scoreboard de palavras aceitas, monitores de protocolo e timeout. Fontes: [Enunciado](Referencias/README.md#enunciado), p.3 §5/Etapa2; pedido atual §§7–9; contrato de integração. Este documento conserva o plano e os identificadores dos cenários. A execução final ocorreu: 60 aprovações, nenhuma reprovação ou omissão; resultados e comandos reais estão em `RESULTADOS_TESTES.md` e `../Simulacao/etapa2_reg_02`.

## Modelo de referência e amostragem

O testbench declara `timescale 1ns/1ps`. Os clocks são gerados separadamente, com períodos/fases configuráveis; os valores nominais são 20 ns e 30 ns. Estímulos de entrada/ready/reset devem ser aplicados fora das bordas ativas, e os monitores distinguem os valores anteriores à borda dos registradores atualizados por NBA. Isso evita atribuir uma aceitação à palavra já avançada após a borda.

O scoreboard enfileira DATA_IN apenas em `posedge CLK_A` com IN_VALID&&IN_READY e compara DATA_OUT apenas em `posedge CLK_B` com OUT_VALID&&OUT_READY. Uma palavra tentada com IN_READY=0 não entra na referência. Cada época de reset possui referência própria; reset cancela e descarta o bloco parcial anterior. Exigir 16 aceitações refere-se a uma transação concluída, não à soma dos fragmentos cancelados por resets intermediários.

Os padrões devem distinguir posições e bits, com palavras conhecidas e valores pseudorrandômicos reproduzíveis por seed. Não se deve validar apenas igualdade de contagens: as 16 palavras aceitas na saída precisam coincidir bit a bit e em ordem com as 16 da entrada. A observação do banco receptor permite detectar erros antes da saída externa.

## Monitores comuns a todos os cenários

| ID de propriedade | Verificação |
|---|---|
| P01 | Captura apenas com IN_VALID&&IN_READY; capture_count limitado a 0..16 |
| P02 | Nenhum REQ antes das 16 entradas; ausência de 17ª entrada aceita |
| P03 | Sequência REQ↑→ACK↑→REQ↓→ACK↓, sem sobreposição de requisições |
| P04 | DATA_LINK estável durante todo o handshake, incluindo retorno a ACK baixo |
| P05 | Uma captura do Receiver por requisição; receive_count limitado a 0..16 |
| P06 | Conteúdo/ordem da captura interna e da saída iguais ao scoreboard |
| P07 | Nenhum OUT_VALID antes de RX_DONE; RX_DONE só após bloco integral |
| P08 | DATA_OUT e OUT_VALID estáveis durante backpressure |
| P09 | output_count avança apenas em OUT_VALID&&OUT_READY; sem 17ª saída |
| P10 | OUT_DONE somente depois da 16ª aceitação; flags persistentes até reset |
| P11 | Reset seguro, flags/controles/contadores reinicializados e dados antigos inválidos |
| P12 | Liberação independente dos resets locais e uso funcional apenas do estágio 2 dos controles |
| P13 | Conclusão dentro do timeout quando clocks e ambiente permitem progresso |

P01–P13 são identificadores documentais das propriedades, não nomes presumidos de tarefas ou mensagens do código. A implementação dos monitores deve ser inspecionada para associar suas mensagens reais; usar uma propriedade num relatório exige evidência de que a checagem está presente e ativa.

## Cenários identificados da regressão

Os nomes CASE foram combinados com o responsável pelo testbench. As variações de clocks/fases e seeds devem constar dos logs de cada execução.

| CASE | Estímulo e objetivo | Propriedades principais |
|---|---|---|
| reset_initial | Assertar e liberar RESET; conferir estados seguros, flags baixas e resets locais independentes antes do bloco | P11,P12 |
| capture_16_known | Aplicar 16 palavras conhecidas; confirmar aceitação exclusiva, bloco completo e bloqueio da 17ª | P01,P02,P05,P06 |
| nominal_complete | Completar captura, 16 handshakes e 16 saídas com clocks nominais 20/30 ns | P01–P13 |
| input_valid_gaps | Inserir lacunas em IN_VALID; não contar/gravar tentativas inválidas | P01,P02,P06,P13 |
| out_ready_long_low | Manter OUT_READY baixo por intervalo prolongado e depois liberar | P07–P10,P13 |
| backpressure_stability | Variar OUT_READY com stalls repetidos e conferir estabilidade da palavra apresentada | P06,P08,P09 |
| clk_a_faster | CLK_A mais rápido que CLK_B; concluir sem perdas ou requisições sobrepostas | P03–P07,P13 |
| clk_b_faster | CLK_B mais rápido que CLK_A; mesma função com latências diferentes | P03–P07,P13 |
| ratio_phase_sweep | Variar relação de períodos e deslocamentos de fase, com subidas coincidentes de CLK_A e CLK_B apenas em 3 das 7 configurações (14/22 p3/5, 22/14 p5/1 e 18/28 p1/8), medidas nos VCDs; períodos e fases são fixos por configuração | P03–P07,P12,P13 |
| reset_during_capture | Cancelar bloco parcialmente capturado; reiniciar e concluir um bloco novo | P01,P06,P11,P12 |
| reset_during_handshake | Assertar reset com transferência interna em progresso; cancelar REQ/ACK e não reutilizar dados do bloco abortado | P03–P06,P11,P12 |
| reset_during_output | Assertar reset durante a leitura externa; cancelar validade/flags e reiniciar do índice0 | P06–P12 |
| counter_boundaries | Examinar transições 15→16 e terminal 16 dos quatro contadores; nenhum wrap ou acesso fora do banco | P01,P02,P05,P09,P10 |
| rx_done_sticky | Conferir ausência de conclusão prematura e manutenção de RX_DONE durante/depois da saída | P05,P07,P10 |
| out_done_sticky | Conferir ativação após 16ª aceitação e permanência de OUT_DONE até reset | P09,P10,P11 |
| reject_extra_words | Continuar oferecendo entradas e OUT_READY após conclusão; nenhuma 17ª transferência ou rearme espontâneo | P02,P05,P09,P10 |
| ordering_random | Blocos com valores distintos gerados por seed e padrões úteis para detectar truncamento/permutação/duplicação | P05,P06 |
| restart_after_reset | Concluir um bloco, aplicar reset e concluir outro; limpar referências/flags/contadores por época | P01–P13 |

O planejamento do runner contempla 18 CASEs distintos e duas variações adicionais de `ratio_phase_sweep` por seed. O número de execuções efetivamente realizadas, as seeds e os resultados devem vir do manifesto/log da regressão. Não inferir que 20 execuções planejadas significam 20 aprovações.

## Casos de reset e progresso

Reset durante captura, handshake e saída deve produzir uma nova época de referência. O bloco anterior fica abortado, sem obrigação de saída das palavras parciais. A época seguinte só pode oferecer dados externos depois de 16 novas entradas e 16 novas capturas.

A liberação desigual foi exercitada com clocks/fases independentes e, em reset_initial e restart_after_reset, com pausa temporária de CLK_B: o reset local B permaneceu ativo enquanto o domínio A já operava. Cada reset_sync libera segundo suas próprias bordas. Devem ser observados `reset_sender` e `reset_receiver`, além de REQ/ACK sincronizados. Testes procedurais digitais não representam recovery/removal ou metastabilidade física.

Um stall deliberado ainda ativo não é falha de liveness. O timeout deve cobrir o cenário inteiro, com margem para os handshakes e a liberação dos stalls planejados. Se clocks continuam ativos, RESET está baixo, 16 entradas foram fornecidas e o consumidor oferece aceitações suficientes, a ausência de término deve causar FAIL.

## Execução e evidências

O Makefile de simulação é adaptado de uma cópia do professor, conforme Guia pp.2–3. Os alvos previstos são `help`/sem alvo, `compile`, `sim`, `regression`, `wave` e `run`. Os parâmetros de runtime do TB são `CASE`, `SEED`, `VCD`, `A_HALF`, `B_HALF`, `PHASE_A` e `PHASE_B`, fornecidos como plusargs pelo runner. `A_HALF/B_HALF` representam os semiperíodos; a documentação final de reprodução deve usar os argumentos exatos do Makefile entregue.

```bash
make -f Makefile.simulation
make -f Makefile.simulation compile
make -f Makefile.simulation sim
make -f Makefile.simulation regression
```

Os comandos devem ser executados no projeto copiado dentro da VM, sem apontar para `/home/asic/ENGG56/Exemplo`. A VM e o broker da etapa1 já foram validados; a compilação real do handshake continua sendo uma evidência específica da etapa2. Não há execução física definitiva nesta regressão.

Preservar, por cenário: CASE, seed, períodos/fases, comando, versão de ferramenta, código de saída, PASS/FAIL, contagens, causa de falha/timeout e VCD. O resultado agregado deve contabilizar cada execução real, sem ocultar falhas ou tratar ausência de log como aprovação.

Os VCDs e configurações GTKWave devem permitir visualizar captura inicial, estados/contadores, reset externo/local, REQ/ACK brutos e sincronizados, DATA_LINK, bloqueios, RX_DONE, saída valid/ready e OUT_DONE. Selecionar ondas representativas de nominal, lacunas, backpressure e resets intermediários. Não usar imagem ilustrativa como evidência de execução.

Uma checagem preliminar de Yosys pode verificar leitura/elaboração, hierarquia e estrutura sintetizável. Ela não substitui a futura síntese detalhada nem a regressão, e deve ter logs próprios. As verificações avançadas de CDC/STA e o fluxo físico nas duas plataformas permanecem fora desta etapa.

## Atualização após a execução

Os 18 CASEs e as duas variações adicionais de fase foram executados para cada seed 1, 7 e 42. Reset durante handshake atingiu as quatro subfases; reset durante saída atingiu duas posições; reset inicial/reinício incluiu pausa temporária de CLK_B na liberação. As verificações dos dois FF de reset e dos dois FF de REQ/ACK ficaram ativas. Nenhum teste foi desabilitado.

O alvo `run` é alias de `sim`, sem abrir GUI. A visualização é explícita por `wave`, adaptação intencional para permitir regressão sem sessão gráfica e preservar logs. Os valores efetivamente aplicados, comandos e resultados estão nos manifests da regressão final.
