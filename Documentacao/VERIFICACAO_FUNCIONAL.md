# Verificação funcional: Sender, Receiver e integração

Preparação em 10/12/2026; consolidação documental em 11/12/2026. **A análise inicial obrigatória e a execução das três suítes na VM estão concluídas: 120 execuções aprovadas, zero reprovadas, com 654.596 verificações procedurais.** A execução final é `unit_20261210_01`, com seeds 1, 7 e 42. Os resultados foram confrontados com logs, códigos de saída, métricas e hashes; a [auditoria consolidada](Verificacao/unit_20261210_01/AUDITORIA.json) registra PASS e confirma que resultados históricos não foram reutilizados.

**Atualização de 12/12/2026 (reforço de backpressure).** O CASE de integração `backpressure_stability` passou a segurar também as palavras do meio do bloco (seção 6), para que a regressão oficial detecte os mutantes M6a/M6b (`Scripts/defeitos/README.md`). A execução de referência do TB atual é `unit_20261212_m6` (host, Icarus 13.0, seeds 1, 7 e 42): **120 execuções aprovadas, zero reprovadas, 660.752 verificações procedurais** ([auditoria](Verificacao/unit_20261212_m6/AUDITORIA.json), [matriz](Verificacao/unit_20261212_m6/MATRIZ_TESTES.md)). Sender e Receiver não mudaram (mesmas contagens); na integração, 467.978 verificações. Os números de `unit_20261210_01` abaixo ficam como registro histórico do TB anterior.

## 1. Análise inicial e preservação do projeto

Foram lidos o enunciado original recuperado da VM, sua extração por página, os requisitos consolidados, o plano de testes, as interfaces, as FSMs e a documentação de reset/CDC. Foram inspecionados `sender.sv`, `receiver.sv`, a integração existente e os novos pontos de entrada dos testes. Não foram encontrados arquivos `AGENTS.md` aplicáveis nos ancestrais e nas árvores pesquisadas do repositório e de `ANALISE_INICIAL`.

As fontes primárias são **ENGG56 - Trabalho 2026-2.pdf**, quatro páginas, e **Guia de Utilização.pdf**, oito páginas, fornecidos pelo professor. A [referência dos documentos originais](Referencias/README.md) explica sua obtenção. A análise distingue exigências do professor, decisões adicionais do grupo e melhorias de verificação.

Os cinco módulos RTL permanecem byte a byte iguais à referência da Etapa 2, conforme confronto dos hashes atuais com `Simulacao/etapa2_reg_02/fontes_antes.json` durante a análise inicial:

- `SystemVerilog/handshake_top.sv`;
- `SystemVerilog/sender.sv`;
- `SystemVerilog/receiver.sv`;
- `SystemVerilog/cdc_sync.sv`;
- `SystemVerilog/reset_sync.sv`.

As alterações desta ampliação pertencem ao ambiente de testes, aos runners, às configurações de ondas e à documentação. Não se altera o circuito para facilitar uma aprovação. Um defeito de RTL eventualmente revelado deve ser reportado e analisado antes de qualquer alteração do módulo correspondente.

### Baseline histórico

As **60 execuções aprovadas em 08/12/2026** permanecem em `Simulacao/etapa2_reg_02`, com seus fontes de referência, logs, JSONs, VCDs e configurações GTKWave. O [testbench histórico](Referencias/BaselineEtapa2/tb_handshake.sv) foi preservado separadamente em `Documentacao/Referencias/BaselineEtapa2`, conforme o [registro da baseline](Referencias/BaselineEtapa2/README.md). Ele não é compilado pelas suítes novas nem pela síntese.

O `tb_handshake.sv` atual continua na raiz de `SystemVerilog/` para manter a compatibilidade dos alvos `compile`, `sim`, `regression` e do runner já utilizado. Os dois testes isolados ficam em `SystemVerilog/Testbenches/`. Essa organização conserva a interface conhecida sem confundir a nova versão do testbench de integração com os bytes que produziram as evidências históricas.

`python3 Scripts/conferir_evidencias.py` confere a baseline preservada; esse comando não executa os novos testes. Os resultados históricos não podem preencher a tabela de aprovação das suítes ampliadas.

## 2. Requisitos do professor e verificações associadas

| Fonte no enunciado | Requisito | Verificação implementada e exercitada |
|---|---|---|
| P. 1 §3.1 | Capturar entrada somente na borda ativa A com `IN_VALID && IN_READY`. | Scoreboard do Sender e da integração registra apenas aceitações efetivas; lacunas e ofertas recusadas são exercitadas. |
| P. 2 §3.2 | Aguardar 16 entradas e avançar somente após handshake completo. | Nenhuma REQ antes do bloco completo; quatro fases monitoradas; contadores e rejeição de extras. |
| P. 2 §3.3 | REQ/ACK de quatro fases, controles sincronizados e bundled-data estável. | Modelos de ambiente nas unidades; retenção do dado; monitores das cadeias REQ/ACK na integração. |
| P. 2 §3.4 | Receber 16 palavras e disponibilizá-las em ordem, após recepção integral. | Golden reference independente no Receiver; sequência de entrada, captura interna e saída na integração. |
| P. 2 §3.4 | Manter `DATA_OUT/OUT_VALID` sob backpressure; RX_DONE até reset; OUT_DONE após a 16ª aceitação. | Esperas prolongadas e variáveis, flags persistentes e ausência de conclusão prematura. |
| P. 2 §3.5 e p. 3 §4 | Definir e verificar reset externo e derivados. | Assertion assíncrona, invalidação de épocas parciais e liberação local; integração exercita as duas ordens dirigidas de liberação. |
| P. 3 §5, Etapa 2 | TB completo, clocks distintos, 16 dados conhecidos, ordem/conteúdo, flags, esperas, ondas e reset. | Três níveis de teste complementares, seeds e configurações registradas, logs e VCD por cenário. |
| P. 4 §6 | Explicar os limites de simulação/STA para CDC. | Separação explícita entre checagem digital e resolução física de metastabilidade; nenhuma alegação de signoff pelo número de PASS. |
| P. 4 §7 | Entregar TB, arquivos de simulação e evidências dos cenários. | Makefile, runners, fontes, arquivos GTKWave, JSONs e VCDs preservados por execução. |

A Etapa 2 do enunciado lista oito atividades gerais, não uma quantidade fixa de CASEs ou seeds. Os 18 cenários anteriores, scoreboard, timeout e verificações detalhadas foram também fixados pelo pedido de desenvolvimento do usuário; são preservados nesta ampliação. Os testes isolados e o cenário dirigido B-primeiro aprofundam a observabilidade sem alterar o requisito funcional do circuito.

São decisões adicionais do projeto: clocks nominais de 20/30 ns, borda de subida, reset ativo alto, exatamente dois FF por sincronizador, uma transação por reset, OUT_DONE persistente e bancos sem reset com invalidação por controle. O enunciado exige persistência de RX_DONE; a duração de OUT_DONE foi escolhida pelo grupo. A estratégia de assertion assíncrona/deassertion síncrona é recomendação do professor adotada pelo projeto.

## 3. Metodologia comum

### Tempo, estímulos e amostragem

Os testbenches declaram `timescale 1ns/1ps`. Os estímulos normais são aplicados nas bordas opostas às de aceitação. Um monitor diferencia os valores imediatamente anteriores ao `posedge` dos valores de registradores atualizados por NBA, observados depois de `#0.001`, equivalente a 1 ps nessa escala. Resets assíncronos usam deslocamentos deliberados fora da borda ativa, com pré-condições conferidas no momento de sua assertion.

As aceitações valid/ready são contabilizadas com os dados existentes antes da atualização da saída. Esse cuidado evita comparar uma palavra já avançada pelo DUT com a transação anterior. Os delays pertencem ao testbench; os cinco módulos sintetizáveis não recebem delays comportamentais.

### Referência, invariantes e falhas

A referência funcional é a sequência de palavras efetivamente oferecidas e aceitas de acordo com o protocolo. Ela não é copiada do armazenamento interno do DUT para produzir uma igualdade artificial. Os padrões distinguem posições e bits; seeds controlam dados/esperas reproduzíveis.

Cada reset inicia uma nova época. Um bloco parcial pode ser abortado; o scoreboard correspondente é descartado. A época seguinte precisa completar um novo bloco. Por isso, totais acumulados de entradas e saídas podem diferir em testes com reset, enquanto cada transação concluída deve possuir suas contagens exatas de 16 eventos.

As checagens procedurais usam mensagens de diagnóstico e `$fatal` em caso de falha. Os testbenches possuem timeout global de 2.000.000 ns; os runners limitam também o tempo de cada processo, por padrão a 120 s. Um stall intencional ainda ativo não caracteriza bloqueio: progresso só é exigido quando clocks/reset e o ambiente permitem completar a operação.

Um resultado não é aprovado apenas pelo código zero do processo. O runner confere `TB_RESULT`, CASE/seed, contagens, ocorrência de verificações, conclusão, arquivo VCD e preservação dos fontes. Nas unidades, exige também `states_visited == 63`, indicando que os seis estados foram observados. Em `restart_after_reset`, exige exatamente duas transações completas.

## 4. Sender: teste isolado

Fonte: [tb_sender.sv](../SystemVerilog/Testbenches/tb_sender.sv). DUT: [sender.sv](../SystemVerilog/sender.sv). O teste recebe `RESET_A` e modela `ACK_SYNC` já no domínio local A. O modelo de Receiver varia a espera para ACK alto e baixo e mantém o reconhecimento alto até observar REQ baixo. Essa unidade testa o protocolo e o controle do Sender, sem simular os dois FF de CDC do topo.

O scoreboard registra somente entradas aceitas. A cada solicitação e handshake concluído, compara a palavra de `DATA_LINK` com a posição correspondente, confere que os dados foram carregados antes de REQ e mantidos até o retorno completo de ACK. O teste observa contadores, armazenamento, `IN_READY`, estados e transições, com logs `FSM_TRANSITION` e contadores de cobertura próprios.

### FSM do Sender

| Estado real | Responsabilidade e condição principal |
|---|---|
| `S_CAPTURE` | Aceita exclusivamente `IN_VALID && IN_READY`; coleta o bloco e bloqueia a 17ª entrada. |
| `S_LOAD` | Registra a próxima palavra em `DATA_LINK`, com REQ baixo. |
| `S_ASSERT_REQ` | Ativa REQ depois da carga registrada. |
| `S_WAIT_ACK_HIGH` | Mantém o dado e espera ACK sincronizado alto; então baixa REQ. |
| `S_WAIT_ACK_LOW` | Espera ACK sincronizado baixo antes de contabilizar a transferência e avançar. |
| `S_DONE` | Mantém a transação encerrada até reset. |

A transição `S_WAIT_ACK_LOW → S_LOAD` atende palavras intermediárias; a última segue para `S_DONE`. O testbench exige as transições funcionais obrigatórias e os seis estados, sem atribuir ao RTL uma codificação física final que ainda dependa da síntese.

### Nove CASEs do Sender

| CASE | Objetivo e evidência conferida na execução final |
|---|---|
| `reset_initial` | Estado inicial, contadores/controle seguros e uma transação completa após reset. |
| `capture_consecutive` | Aceitações consecutivas, armazenamento ordenado e nenhuma REQ antes da 16ª entrada. |
| `capture_valid_gaps` | Lacunas em IN_VALID; tentativas inválidas não alteram contagem ou conteúdo. |
| `reject_extra_word` | Ofertas adicionais durante/depois do encerramento não criam uma 17ª palavra ou requisição. |
| `ack_delay_sweep` | Exercitar esperas distintas de ACK alto e baixo, com bins de atraso registrados. |
| `hold_ack_high` | ACK prolongado mantém o Sender aguardando o retorno a zero, com dados estáveis. |
| `reset_during_capture` | Abortar sete entradas parciais, resetar e completar um bloco novo. |
| `reset_during_transfer` | Assertar reset nas quatro subfases REQ/ACK, com pré-condições reais e máscara de fases. |
| `restart_after_reset` | Concluir um bloco, resetar e concluir um segundo, sem herdar dados/contagens. |

Critério final de cada CASE: `accepted == 16`, `transferred == 16`, pelo menos uma transação completa, verificações efetivas e seis estados observados. Os contadores acumulados incluem épocas abortadas; não se usa sua soma como substituto da conferência por transação.

**Resultado real do Sender: 27/27 execuções aprovadas, zero falhas ou omissões e 62.085 verificações procedurais**, cobrindo os nove CASEs nas três seeds. Todas as execuções reportaram `states_visited == 63`; foram contabilizadas 30 transações completas, incluindo os reinícios. As quatro subfases de reset durante transferência foram exercitadas por seed, totalizando 12 ocorrências. Fontes: [resumo do Sender](../Simulacao/Sender/unit_20261210_01/resumo.json) e [matriz por execução](Verificacao/unit_20261210_01/MATRIZ_TESTES.csv).

## 5. Receiver: teste isolado

Fonte: [tb_receiver.sv](../SystemVerilog/Testbenches/tb_receiver.sv). DUT: [receiver.sv](../SystemVerilog/receiver.sv). O modelo de Sender fornece `REQ_SYNC` já pertencente ao domínio B e prepara o dado antes de REQ. Mantém o barramento durante todas as quatro fases, até ACK baixo. O teste não substitui a verificação dos sincronizadores reais do topo.

O golden reference é preparado a partir de padrões distintos, seed e época, sem ler a memória interna como fonte do esperado. A observação externa de ACK registra recepções; a saída aceita é comparada antes da atualização NBA. O armazenamento interno é confrontado com a referência, e os contadores devem concordar com os eventos externos observados.

### FSM do Receiver

| Estado real | Responsabilidade e condição principal |
|---|---|
| `R_WAIT_REQ` | Aguarda REQ sincronizado e impede captura fora da sequência permitida. |
| `R_CAPTURE` | Captura exatamente uma palavra e ativa ACK; dura um ciclo B. |
| `R_WAIT_REQ_LOW` | Mantém ACK enquanto REQ está alto; baixa ACK após REQ baixo. |
| `R_PREP_OUTPUT` | Após o 16º handshake, prepara a primeira palavra com RX_DONE já ativo. |
| `R_OUTPUT` | Entrega palavras em ordem e só avança com `OUT_VALID && OUT_READY`. |
| `R_DONE` | Mantém RX_DONE/OUT_DONE, recusa novas transferências e aguarda reset. |

RX_DONE deve subir na conclusão da quarta fase do último handshake, com recepção integral. OUT_DONE deve seguir somente a aceitação externa da 16ª palavra. A presença de REQ prolongado não pode duplicar captura; uma REQ extra após o bloco completo não deve ser reconhecida.

### Dez CASEs do Receiver

| CASE | Objetivo e evidência conferida na execução final |
|---|---|
| `reset_initial` | Estado inicial seguro, espera por requisição e transação final completa. |
| `receive_consecutive` | Dezesseis handshakes válidos sucessivos, com conteúdo e ordem conferidos. |
| `req_held_high` | REQ mantido alto por vários ciclos após ACK; uma única recepção por requisição. |
| `backpressure_varied` | Espera inicial prolongada e OUT_READY variável; estabilidade de DATA_OUT/OUT_VALID. |
| `rx_done_sticky` | RX_DONE persiste enquanto a primeira palavra fica retida e após a leitura externa. |
| `out_done_sticky` | OUT_DONE permanece após a 16ª aceitação, sem saída extra. |
| `reject_extra_req` | Tentar REQ adicional durante saída bloqueada e depois de `R_DONE`; ACK/armazenamento não avançam. |
| `reset_during_handshake` | Reset em cada subfase REQ/ACK com sinais/contagens conferidos no instante real da assertion; completar um bloco novo após cada recuperação. |
| `reset_during_output` | Reset antes da primeira aceitação e após exatamente sete saídas, com pré-condições verificadas. |
| `restart_after_reset` | Dois blocos completos separados por reset, com referências independentes. |

Critério final: `received == 16`, `delivered == 16`, pelo menos uma transação completa, verificações efetivas e seis estados observados. O CASE de reinício exige exatamente duas transações completas. Os logs registram as transições reais e suas condições, além de métricas de stalls, resets, fases e tentativas extras.

**Resultado real do Receiver: 30/30 execuções aprovadas, zero falhas ou omissões e 130.689 verificações procedurais**, cobrindo os dez CASEs nas três seeds. Todas reportaram os seis estados (`states_visited == 63`). Foram observadas 45 transações completas, 408 checagens de backpressure, 12 resets nas subfases de handshake e seis posições de reset durante saída. As transações completas adicionais pertencem às recuperações e aos reinícios do teste; não são CASEs independentes. Fonte: [resumo do Receiver](../Simulacao/Receiver/unit_20261210_01/resumo.json).

## 6. Integração: circuito completo e CDC digital

Fonte: [tb_handshake.sv](../SystemVerilog/tb_handshake.sv). DUT: [handshake_top.sv](../SystemVerilog/handshake_top.sv), com os cinco módulos RTL. A integração utiliza clocks independentes e conserva os **18 CASEs anteriores**. Acrescenta o cenário dirigido `reset_release_b_first`, totalizando **19 nomes de CASE e 21 configurações por seed**, pois `ratio_phase_sweep` possui três combinações. **Nem todos os nomes correspondem a estímulos distintos:** comparando o VCD de cada execução (SHA-256 sem a linha `$date`, seeds 1, 7 e 42, reexecutadas na etapa de correção), as 21 configurações resultam em apenas **15 simulações distintas** por seed. `capture_16_known`, `nominal_complete`, `counter_boundaries`, `out_done_sticky` e `reject_extra_words` produzem o mesmo VCD (mesma transação completa, sem lacunas, mesmo clock); `out_ready_long_low`, `backpressure_stability` e `rx_done_sticky` produzem outro VCD idêntico entre si. Esses nomes funcionam como rótulos de requisito sobre o mesmo estímulo e não aumentam a cobertura de cenários.

| CASE preservado ou novo | Objetivo |
|---|---|
| `reset_initial` | Reset inicial e liberação dirigida com o domínio A operando antes de B. |
| `capture_16_known` | Entrada das 16 palavras conhecidas e bloqueio de captura extra. |
| `nominal_complete` | Captura, 16 handshakes e 16 saídas nos clocks nominais. |
| `input_valid_gaps` | Lacunas na oferta de entrada. |
| `out_ready_long_low` | Backpressure prolongado seguido de progresso permitido. |
| `backpressure_stability` | Estabilidade de dados e validade sob espera: stall inicial de 100 ciclos e, desde 12/12/2026, `OUT_READY` baixo 5 de cada 6 bordas de CLK_B em todas as palavras (`ready_mode=4`), não só na 1ª. |
| `clk_a_faster` | Domínio A mais rápido que B. |
| `clk_b_faster` | Domínio B mais rápido que A. |
| `ratio_phase_sweep` | Três configurações fixas de clock/fase (14/22 ns com fases 3/5; 22/14 ns com fases 5/1; 20/30 ns com fases 0/0), definidas em `SCENARIOS` de `Scripts/executar_simulacao.py`. Em 20/30 com fases 0/0 não há subidas coincidentes; nas outras duas há (ver seção 6). |
| `reset_during_capture` | Cancelamento de entrada parcial e recuperação. |
| `reset_during_handshake` | Reset nas quatro subfases com pré-condições medidas na assertion real. |
| `reset_during_output` | Reset na primeira palavra retida e após sete aceitações. |
| `counter_boundaries` | Limites 0–16 e ausência de wrap/17º evento. |
| `rx_done_sticky` | Recepção integral e persistência de RX_DONE. |
| `out_done_sticky` | Ativação e persistência de OUT_DONE após aceitação final. |
| `reject_extra_words` | Rejeição de ofertas adicionais e ausência de rearme espontâneo. |
| `ordering_random` | Ordem/conteúdo com padrões e esperas reproduzíveis por seed. |
| `restart_after_reset` | Duas transações completas em épocas diferentes. |
| `reset_release_b_first` — novo | Domínio B libera reset enquanto A permanece retido; nenhum controle/flag fictício e posterior transação completa. |

Períodos e fases dos clocks são **fixos por configuração** (meio-período e fase inteiros em ns, tabela `SCENARIOS` em `Scripts/executar_simulacao.py`; a seed não os altera, apenas dados, `IN_VALID` e `OUT_READY`). Existem somente 7 pares (período A/B em ns, fase A/B em ns): 20/30 fases 0/7 (todos os CASEs que não aparecem abaixo, mais `reset_release_b_first`); 6/38 fases 0/7 (`clk_a_faster`); 46/6 fases 0/1 (`clk_b_faster`); 14/22 fases 3/5, 22/14 fases 5/1 e 20/30 fases 0/0 (as três de `ratio_phase_sweep`); 18/28 fases 1/8 (`ordering_random`). Portanto só há 6 pares de períodos distintos e 7 relações de fase; as três seeds repetem exatamente essas relações. Não há jitter, deriva de fase, clocks de mesma frequência nem frequências iguais. **Subidas coincidentes de CLK_A e CLK_B (medidas extraindo as subidas dos VCDs de integração, seed 1):** ocorrem em 3 das 7 configurações: 14/22 fases 3/5 (`ratio_phase_sweep`, 32 subidas coincidentes, a primeira em 38 ns), 22/14 fases 5/1 (`ratio_phase_sweep`, 32, a primeira em 148 ns) e 18/28 fases 1/8 (`ordering_random`, 27, a primeira em 190 ns); as quantidades dependem da duração de cada simulação. As demais 18 execuções da seed 1 (20/30 fases 0/7 e 0/0, 6/38 e 46/6) têm 0; em 20/30 fases 0/0 coincidem apenas descidas, que o DUT não usa. O testbench não controla a ordem em que o simulador resolve as duas bordas simultâneas; essa ordem não foi inspecionada. Exploração de outras razões e fases: ver etapa de estresse (referência, sem compromisso de escopo neste documento).

Os monitores ampliados observam a primeira e a segunda bordas locais da liberação de reset, as duas ordens dirigidas de liberação e os dois FF de REQ/ACK. Verificam também situações em que FF1 e FF2 diferem digitalmente, para que o uso funcional do segundo estágio seja exercitado, além das causas de mudança de REQ/ACK e da estabilidade do dado. Isso é verificação do comportamento lógico das cadeias, sem injetar resolução analógica de metastabilidade.

Para cada transação concluída, são exigidas exatamente 16 entradas, 16 capturas internas, 16 saídas, 16 requisições, 16 reconhecimentos e 16 ciclos de handshake completos. RX_DONE/OUT_DONE não podem antecipar os eventos correspondentes. As épocas canceladas por reset são tratadas separadamente.

**Resultado real da integração ampliada: 63/63 execuções aprovadas, zero falhas ou omissões e 461.822 verificações procedurais.** Os 19 CASEs e as 21 configurações foram executados para cada seed (15 simulações distintas por seed no TB de então; 16 no TB atual, porque `backpressure_stability` deixou de repetir `out_ready_long_low`), com 66 transações completas. O cenário B-primeiro foi observado nas três seeds; as liberações dirigidas A-primeiro também foram exercitadas. As pré-condições reais de reset nas quatro subfases foram medidas 12 vezes, e as duas posições de reset na saída, seis vezes.

Os monitores registraram 45.216 checagens funcionais das cadeias CDC, 2.316 observações em que os estágios de REQ diferiam e 2.310 observações correspondentes de ACK. Essas diferenças são a propagação digital esperada dos dois FF, não eventos analógicos de metastabilidade. A integração registrou ainda 928 checagens de backpressure. Fonte: [resumo da integração](../Simulacao/Integracao/unit_20261210_01/resumo.json). Com o TB atual (`unit_20261212_m6`): 45.786 checagens CDC, as mesmas 2.316/2.310 observações de estágios diferentes e 1.153 checagens de backpressure ([resumo](../Simulacao/Integracao/unit_20261212_m6/resumo.json)). As 60 execuções históricas continuam separadas e não entram nesses 63 resultados.

## 7. Reprodução e organização das evidências

Executar os comandos a partir da raiz do checkout no Linux/VM da disciplina, com Icarus Verilog, `vvp`, GNU Make e Python 3.11 ou superior disponíveis. O runner usa a biblioteca padrão do Python; GTKWave é necessário somente para visualizar ondas. Não é feita instalação por esses comandos.

### Suítes independentes

```bash
make -f Makefile.simulation test_sender RUN_ID=sender_local_01 SEEDS=1,7,42
make -f Makefile.simulation test_receiver RUN_ID=receiver_local_01 SEEDS=1,7,42
make -f Makefile.simulation test_integration RUN_ID=integracao_local_01 SEEDS=1,7,42
```

### Pacote completo

```bash
make -f Makefile.simulation test_all RUN_ID=verificacao_completa_01 SEEDS=1,7,42
```

Escolha identificadores novos. O identificador também nomeia a pasta de controle consolidado; não o reutilize em chamadas separadas, mesmo que troque a suíte. O alvo `test_all` organiza as três suítes sob um único controle de execução.

Para selecionar um cenário isolado:

```bash
make -f Makefile.simulation test_receiver TEST_CASE=req_held_high \
  RUN_ID=receiver_req_prolongado_01 SEEDS=1
```

Uma execução parcial não deve ser apresentada como aprovação de toda a suíte. `CASE` é o parâmetro legado de `sim`; os alvos `test_*` usam `TEST_CASE` e, por padrão, executam todos os cenários da suíte.

### Localização dos resultados novos

```text
Simulacao/
  Sender/<RUN_ID>/
  Receiver/<RUN_ID>/
  Integracao/<RUN_ID>/
  Regressoes/<RUN_ID>/
```

Cada suíte preserva compilação, manifestos, resumo e resultados por cenário. Cada caso contém comando, stdout/stderr, `resultado.json`, `waveform.vcd` e `waveform.gtkw`. `Regressoes/<RUN_ID>` contém `resumo.json` consolidado e `execucoes.csv`; para a integração há também o registro da chamada ao runner.

O novo orquestrador é [executar_verificacao.py](../Scripts/executar_verificacao.py), que reutiliza a infraestrutura de execução de [executar_simulacao.py](../Scripts/executar_simulacao.py). As listas de fontes são independentes: Sender compila apenas o seu módulo e seu TB; Receiver faz o equivalente; integração compila os cinco RTL e o TB completo.

### Formas de onda

Depois de gerar um cenário aprovado, use:

```bash
make -f Makefile.simulation wave_sender RUN_ID=sender_local_01
make -f Makefile.simulation wave_receiver RUN_ID=receiver_local_01
make -f Makefile.simulation wave_integration RUN_ID=integracao_local_01
```

Sem `RUN_ID`, os alvos procuram resultados recentes com cenário aprovado. As escolhas preferidas são `ack_delay_sweep`, `backpressure_varied` e `nominal_complete`, respectivamente. A abertura usa VCD e GTKW do mesmo diretório. Para o pacote `test_all`, forneça aos três alvos o identificador desse pacote.

Os alvos anteriores `compile`, `sim`, `regression`, `wave` e `run` permanecem disponíveis. `run` continua sendo alias de simulação sem abertura automática da GUI; a visualização é explícita. Nenhum alvo remove os resultados históricos.

**Estado das figuras:** as 120 execuções finais possuem VCD e configuração GTKWave, com hashes conferidos. O [índice das novas figuras](Figuras/VerificacaoFuncional/README.md) reúne três exportações reais do GTKWave (PS/PDF/PNG) e cinco gráficos derivados dos VCDs, identificados como tal. As exportações e os cinco gráficos foram inspecionados visualmente; isso não significa inspeção manual de todas as 120 ondas. A captura direta pelo backend Wayland teve regiões pretas ou zoom inicial inadequado; a figura recomendada vem do PS completo do próprio GTKWave, convertido por Ghostscript/Poppler, sem reconstrução dos sinais. As figuras da branch dos colegas no PR #11 não foram sobrescritas.

Os controles negativos limitam-se a **duas inversões de um bit de dado (XOR 0x0001)**, uma em cópia do Sender e outra do Receiver, apenas nos testbenches unitários; não há mutantes de protocolo, de CDC/sincronizador ou de reset, nem na integração. Eles não demonstram a sensibilidade dos monitores de integração. Dois [controles negativos](Verificacao/negativo_20261211_01/resumo_controles.json) injetaram corrupção de um bit em cópias novas de Sender/Receiver. Ambos compilaram e provocaram `$fatal`/código 1 e `TB_RESULT FAIL` nos respectivos scoreboards, como esperado. Os hashes dos cinco RTL originais permaneceram iguais. Esses controles de eficácia do checker ficam separados das 120 execuções funcionais aprovadas e dos aborts de compatibilidade do desenvolvimento.

## 8. Resultados reais e auditoria da execução final

O run **`unit_20261210_01`** foi executado em 10/12/2026, de **23:28:39 a 23:29:07 UTC**. Isso corresponde a 20:28:39–20:29:07 em America/Bahia. Foram executados todos os cenários/configurações previstos, com seeds **1, 7 e 42**:

| Suíte | Cenários distintos | Configurações por seed | Execuções | PASS | FAIL | Verificações procedurais |
|---|---:|---:|---:|---:|---:|---:|
| Sender | 9 nomes (8 estímulos distintos) | 9 | 27 | 27 | 0 | 62.085 |
| Receiver | 10 | 10 | 30 | 30 | 0 | 130.689 |
| Integração ampliada | 19 nomes (15 estímulos distintos) | 21 | 63 | 63 | 0 | 461.822 |
| Pacote completo | 38 pares suíte/nome de CASE (33 simulações distintas por seed) | 40 | **120** | **120** | **0** | **654.596** |

Não houve cenários ignorados nas três suítes. Os nomes de CASE podem se repetir entre elas; os 38 representam pares distintos **suíte/nome de CASE**, não 38 strings únicas nem 38 estímulos diferentes: por seed, as 40 configurações geram 33 simulações distintas (Sender 8 de 9, Receiver 10 de 10, integração 15 de 21; no Sender, `reset_initial` e `capture_consecutive` têm o mesmo VCD). Os 120 PASS e as 654.596 checagens continuam corretos como contagem de execuções; o que não vale é lê-los como 120 cenários independentes. Configurações, transações completas, checagens procedurais e execuções também não são contagens intercambiáveis. As 654.596 checagens são avaliações repetidas dos monitores, não 654.596 testes independentes ou um percentual de cobertura.

| Registro da execução real | Resultado conferido |
|---|---|
| RUN_ID | `unit_20261210_01` |
| Checkout executado no guest | `/media/sf_TrabalhoFinal/VERIFICACAO_20261210/projeto_04` |
| Compilador e runtime | Icarus Verilog e vvp 12.0 stable |
| Automação | Python 3.12.3; GNU Make 4.3 |
| Sistema | Linux x86_64, kernel `7.0.0-42-generic`, ambiente Ubuntu da VM ASIC |
| GTKWave disponível no ambiente | Pacote `3.3.116-1build2`; versão registrada, sem inferir conclusão dos PNGs |
| Processo de compilação de cada suíte | Código zero, sem timeout e stderr com zero bytes |
| Processos dos 120 cenários finais | Código zero e nenhum timeout |
| Estados unitários | Máscara 63 em todas as 27 execuções Sender e 30 Receiver |
| Transações completas observadas | Sender: 30; Receiver: 45; integração: 66, dentro dos respectivos ambientes de teste |
| Hashes e preservação | Fontes preservados entre início/fim; cinco RTL mantidos; hashes atuais dos fontes e VCDs conferidos na auditoria |
| Artefatos de ondas | 120 VCDs e configurações GTKWave presentes; nenhuma aprovação baseada só na existência desses arquivos |
| Matriz de resultados | Uma linha por execução, com requisito, cenário, seed/configuração, esperado, obtido, status e caminhos das evidências |

As [versões reais do ambiente](../LOGS/Verificacao/versoes_verificacao.txt) foram registradas antes da execução. Os arquivos principais de consulta são:

- [Resumo consolidado das três suítes](../Simulacao/Regressoes/unit_20261210_01/resumo.json).
- [CSV das execuções do runner](../Simulacao/Regressoes/unit_20261210_01/execucoes.csv).
- [Matriz detalhada de esperado/obtido e requisitos — CSV](Verificacao/unit_20261210_01/MATRIZ_TESTES.csv).
- [Síntese da matriz — Markdown](Verificacao/unit_20261210_01/MATRIZ_TESTES.md).
- [Auditoria de fontes, plano de execução, métricas e hashes — JSON](Verificacao/unit_20261210_01/AUDITORIA.json).

O [conferidor das novas suítes](../Scripts/conferir_verificacao.py) foi executado no host e terminou em PASS. Ele confronta os resumos com cada `resultado.json` e com o único registro `TB_RESULT` do respectivo log, confere CASE/seed, contagens terminais, conclusão, plano de configurações, cobertura observada específica, códigos de saída e hashes. A auditoria registra `source_and_vcd_hashes_verified: true` e `historical_results_reused: false`.

A referência histórica de 60 PASS continua preservada. Ela **não foi somada às 120 execuções finais** nem utilizada para atribuir aprovação aos testbenches alterados.

Uma validação adicional executou exatamente o alvo legado exigido em `CONTRIBUINDO.md`: `make -f Makefile.simulation regression RUN_ID=compat_legado_20261211_01 SEEDS=1,7,42`. Foram **63 PASS adicionais**, zero falhas, com fontes e automação preservados. Os [resultados completos](../Simulacao/compat_legado_20261211_01/resumo.json) confirmam o comportamento do comando antigo e sua saída em `Simulacao/<RUN_ID>`. Essa repetição de compatibilidade fica separada da matriz principal de 120 execuções.

### 8.1 Erros e tentativas durante o desenvolvimento

O histórico de desenvolvimento não deve ser resumido como se todas as tentativas tivessem passado:

| Fase | Tentativas de cenários | PASS | Aborts/falhas de runtime | Diagnóstico |
|---|---:|---:|---:|---|
| Smoke `03`, uma seed: Sender e integração | 30 | 30 | 0 | Sender 9/9 e integração 21/21. |
| Smoke `03`, Receiver | 10 | 0 | 10 | Icarus compilou, mas vvp abortou no tempo zero com código `-6`. |
| Reteste do Receiver após correção | 10 | 10 | 0 | Dez CASEs executados sem remover checagens. |
| Regressão final `unit_20261210_01`, três seeds | 120 | 120 | 0 | Execução completa e independente de aprovação anterior. |
| Subtotal até a regressão final | **170** | **160** | **10** | A baseline antiga de 60 não entra nesta contagem. |
| Compatibilidade posterior do alvo legado `regression` | 63 | 63 | 0 | Mesmo conjunto de integração; evidência separada, sem aumentar a matriz principal. |
| Total de tentativas funcionais desta ampliação | **233** | **223** | **10** | Controles negativos e baseline antiga ficam separados. |

No Receiver, o stderr do smoke registrou `%load/v error: Net arg not a signal? 24vvp_fun_signal_string_sa` e uma assertion interna em `vthread.cc`/`of_LOAD_VEC4`. A seleção de cenários usava dois `case` com seletor `string`. Ambos foram substituídos por comparações `if/else` equivalentes, como nos demais testbenches. Os dez cenários, estímulos, checks, diagnósticos, `TB_RESULT` e `$fatal` foram mantidos. Os `case` com seletores inteiros das FSMs não foram retirados.

Os dez aborts são registrados como falhas reais de execução do ambiente de teste. Não foram classificados como falhas funcionais demonstradas do RTL, pois o runtime terminava antes do primeiro ciclo. A correção de compatibilidade foi seguida por reteste 10/10 e pela regressão final 120/120. A tabela distingue esses registros; não oculta os aborts sob o resultado final sem falhas.

Também houve falha de comunicação com a VM: pelo menos quatro tentativas/sessões de Guest Control não conseguiram prosseguir enquanto o boot estava congelado. Um cold boot com desligamento forçado foi autorizado pelo usuário e recuperou a comunicação, permitindo a execução final. Essas tentativas de controle da VM não são execuções de cenários `vvp` e não foram acrescentadas às tentativas da tabela. Nenhum banco ou módulo RTL foi modificado para resolver o problema de ambiente.

## 9. Limitações e relação com a implementação física

Limitações da verificação, declaradas explicitamente:

- **Clocks e fases (fixos).** Períodos e fases são constantes por configuração (seção 6); não há jitter, deriva, frequências iguais nem controle da ordem de resolução quando as subidas coincidem (que só ocorrem em 14/22 p3/5, 22/14 p5/1 e 18/28 p1/8). A ausência de falhas nessas 7 relações não prova robustez para as demais. Ver etapa de estresse (referência apenas).
- **Instante de reset fixo.** Assertion em `negedge CLK_A` + 0,123 ns e liberação em `negedge CLK_A` + 0,271 ns, sempre relativos a CLK_A; o instante não é sorteado em relação a CLK_B, não há pulso de reset mais curto que um período de clock, e `IN_VALID` é zerado antes de cada reset (IN_VALID ativo durante/através da liberação não é testado).
- **Sincronizadores ideais.** O testbench modela REQ/ACK com propagação exata de dois ciclos e a exige (`sync_ff1`/`sync_ff2`); não há injeção de latência de ±1 ciclo que emule resolução de metastabilidade, e o testbench atual rejeitaria esse modelo.
- **Oráculo parcialmente caixa-branca.** Parte das checagens espelha a implementação: a tabela de próximo estado e a fórmula de `IN_READY` do Sender, a codificação dos estados 0..5 e referências hierárquicas (`u_req_sync.sync_ff1/ff2`, `u_reset_a.reset_ff1` etc.). Um erro de interpretação da especificação repetido no RTL passaria também no testbench; uma refatoração legítima (one-hot, renomeação) o quebraria; e ele não roda sobre a netlist pós-síntese. Em um mutante de sincronizador com 1 FF (`SYNC_OUT = sync_ff1` em cópia de `cdc_sync.sv`), a falha foi acusada pela checagem estrutural ("REQ funcional: esperado FF2=0 top=1", em 532,002 ns, CASE `nominal_complete`, seed 1), reproduzida pelo revisor e novamente na etapa de correção; o log não faz parte das evidências versionadas deste artefato e o mutante será tratado na etapa de defeito injetado. Comando (em cópia dos fontes): `sed -i 's/assign SYNC_OUT = sync_ff2;/assign SYNC_OUT = sync_ff1;/' cdc_sync.sv; iverilog -g2012 -s tb_handshake -o mut.vvp reset_sync.sv cdc_sync.sv sender.sv receiver.sv handshake_top.sv tb_handshake.sv; vvp mut.vvp +CASE=nominal_complete +SEED=1 +A_HALF=10 +B_HALF=15 +PHASE_A=0 +PHASE_B=7` (saída: `TB_RESULT ... "status":"FAIL"`, código 1). Não se afirma aqui que scoreboard ou monitor de protocolo deixariam de acusá-lo, apenas que essa foi a checagem que falhou primeiro.
- **Controles negativos.** Além das duas inversões de dado desta seção, a regressão de defeitos injetados (`Scripts/defeitos/`) detecta 19 de 19 mutantes de protocolo, CDC e reset (o de 1 FF é pego só pela checagem estrutural, não por falha funcional). Os mutantes M6a/M6b (`OUT_VALID`/`DATA_OUT` instáveis com `OUT_READY=0` numa palavra do meio do bloco) sobreviviam às seeds oficiais 1/7/42 até 12/12/2026 (só `ordering_random` com seeds 3, 4, 5 e 8 os pegava); com o reforço de `backpressure_stability` (stall em todas as palavras) **são detectados também pela regressão oficial** (`backpressure_stability`, seed 1). Detalhes em `Scripts/defeitos/README.md`.
- **Sem cobertura funcional nem SVA.** Não há covergroups, `cover`, SVA nem code coverage; as máscaras de estado/transição dos testbenches unitários são contadores manuais, e a integração não tem máscaras equivalentes das FSMs. As 654.596 (ou 660.752 no TB atual) checagens medem repetição de verificações, não cobertura.
- **Contagem de cenários.** Ver seção 8: 15 de 21 configurações da integração eram simulações distintas em `unit_20261210_01`; no TB atual são 16 de 21 (hash dos VCDs de `unit_20261212_m6`, sem o cabeçalho de data).

O scoreboard e os monitores verificam o modelo digital nos cenários executados. Não há prova exaustiva de todas as sequências, falhas físicas ou combinações de estímulo. Máscaras de estados e contadores de transição indicam observações específicas; não são percentuais gerais de code coverage, toggle coverage ou fechamento formal de cobertura.

REQ_SYNC e ACK_SYNC já são sinais locais nos testes unitários. A verificação das cadeias reais de sincronização e da liberação independente dos resets pertence à integração. Mesmo nesse nível, FF1/FF2 observados digitalmente não modelam a física da metastabilidade, não fornecem MTBF e não substituem signoff CDC, STA multi-corner, recovery/removal físico ou LVS.

Se um clock parar indefinidamente, reset ficar ativo ou o consumidor nunca permitir aceitação, o ambiente não satisfaz a hipótese de progresso. O teste não deve exigir término nessas condições. A conclusão por timeout deve ser interpretada à luz das pré-condições do cenário, sem enfraquecer os checks para esconder um bloqueio real.

Alterações apenas nos testbenches, runners e documentação não modificam o hardware sintetizado. **Não é necessário regenerar o fluxo físico por causa dessa ampliação quando os cinco hashes RTL e as configurações físicas permanecem iguais aos dos resultados usados.** A associação deve ser conferida pelos manifestos da implementação física. Se RTL, interface, clocks, restrições ou configuração tecnológica forem modificados, os resultados físicos anteriores não podem ser atribuídos silenciosamente à nova versão; será necessária reavaliação e, conforme o impacto, nova execução.

Os resultados físicos de Nangate45/Sky130HD e os resultados funcionais possuem finalidades complementares. Este documento não altera área, temporização ou layout, não encerra os entregáveis independentes de síntese e de relatório e não promete uma nota apenas pelo número de testes aprovados.
