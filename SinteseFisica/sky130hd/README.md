# Implementação física do handshake em Sky130HD

O circuito `handshake_top` concluiu o fluxo OpenROAD na plataforma Sky130HD, da síntese necessária ao fluxo físico até `finish`, na execução **`joao_sky130hd_02`**. O processamento ocorreu em **09/12/2026, entre 11:04:41 e 11:09:40 UTC**, com os períodos nominais de **20 ns em CLK_A e 30 ns em CLK_B, sem relaxamento dos clocks**.

O registro [execucao.json](evidencias/execucao.json) documenta os comandos, horários, códigos de saída e hashes das entradas. As sete etapas terminaram com código zero, sem timeout, e as entradas permaneceram preservadas. A [coleta](evidencias/coleta.json) exportou 86 artefatos; os resultados consolidados estão em [metricas_tratadas.json](evidencias/metricas_tratadas.json), acompanhados do [manifesto SHA-256](evidencias/manifesto_sha256.json).

## Ambiente e escolhas de implementação

Foi utilizado o ambiente da disciplina: OpenROAD-flow-scripts no commit `f52850725e4ffe4030175328aa976cd8fb4943b9`, OpenROAD `26Q4-518-gbc739caf43` e Yosys `0.68+`, revisão `a5af9d690`. A biblioteca alvo é `sky130_fd_sc_hd__tt_025C_1v80.lib`, corner típico TT, 25 °C e tensão nominal de 1,8 V. As unidades publicadas pelo fluxo incluem **1 ns para tempo e 1 pF para capacitância**.

| Parâmetro | Valor adotado |
|---|---:|
| Topo | `handshake_top` |
| Período de `CLK_A` | 20 ns, 50 MHz |
| Período de `CLK_B` | 30 ns, aproximadamente 33,33 MHz |
| Núcleos disponibilizados às ferramentas | 4 |
| Utilização inicial solicitada ao floorplan | 30% |
| Margem inicial entre core e die | 10 µm |
| Razão de aspecto solicitada | 1 |
| Densidade de posicionamento | 0,45 |

O [config.mk](config.mk) seleciona os cinco módulos RTL sintetizáveis e calcula os caminhos a partir de `DESIGN_CONFIG`; o testbench não participa do fluxo físico. A geometria parte da área sintetizada, sem copiar o floorplan do contador nem escalar diretamente as dimensões da Nangate45. LEF, Liberty, GDS das células, PDN, tapcells, regras e camadas vêm da plataforma Sky130HD instalada no ORFS.

Os [pinos](io_constraints.tcl) do domínio A ficam na borda inferior, os do domínio B na direita e `RESET` na esquerda. A seleção é por nomes de portas, e as camadas continuam definidas pela plataforma tecnológica.

## SDC e tratamento de CDC

O [handshake_top.sdc](handshake_top.sdc) usa o mesmo helper [restricoes_cdc.tcl](../comum/restricoes_cdc.tcl) da Nangate45. `PCID_CDC_COMMON` permite encontrá-lo mesmo quando o ORFS copia o SDC para o diretório de resultados. Os parâmetros são definidos no namespace global `::`, evitando que o escopo de carregamento de um hook substitua os valores específicos da plataforma por defaults.

`CLK_A` e `CLK_B` são declarados separadamente. **Não há `set_clock_groups` geral** ou exclusão ampla de todos os caminhos entre os domínios. O helper descobre os objetos reais da netlist e exige as contagens esperadas antes de aplicar restrições:

- `set_false_path` de controle termina somente nos dois pinos D dos primeiros FF de REQ e ACK. Os caminhos FF1 → FF2 e FF2 → lógica funcional permanecem temporizados no destino.
- A exceção de `RESET` externo alcança apenas os quatro pinos assíncronos dos dois FF de cada cadeia local de reset. Os caminhos do segundo FF para os resets funcionais conservam suas verificações de recovery/removal, registradas no [relatório específico](evidencias/artefatos/reports/sky130hd/handshake_top/base/cdc_recovery_removal.rpt).
- O barramento usa `set_max_delay 10.0 -ignore_clock_latency`, partindo das **16 células lançadoras** de `DATA_LINK` até os **256 pinos D** de `storage` do Receiver. A escolha das células como startpoints legais inclui CK → Q/QN e evita os avisos de startpoint associados à referência direta aos pinos Q na primeira execução.
- `set_min_delay 0.0 -ignore_clock_latency` evita uma exigência de hold baseada em uma relação periódica de fase inexistente entre clocks independentes. A retenção dos dados após a captura continua sendo uma propriedade necessária do protocolo de handshake.

A janela digital ideal da arquitetura aproxima `T_A + 3*T_B = 110 ns`, considerando o lançamento anterior a REQ, os dois FF de controle e o estado separado de captura. O orçamento de implementação de **10 ns** é conservador em relação a essa referência, mas a desigualdade não substitui uma verificação analógica de metastabilidade ou a análise das hipóteses de estabilidade.

O [caminho máximo exportado](evidencias/artefatos/reports/sky130hd/handshake_top/base/cdc_bundled_max.rpt) inclui CK → Q, apresenta chegada de 0,645231 ns e slack de +9,097607 ns sob a restrição de 10 ns e o setup da célula de captura. O [relatório mínimo](evidencias/artefatos/reports/sky130hd/handshake_top/base/cdc_bundled_min.rpt) também foi preservado. As contagens dos endpoints e das oito células das quatro cadeias estão em [cdc_endpoints.json](evidencias/artefatos/reports/sky130hd/handshake_top/base/cdc_endpoints.json).

As hipóteses de interface são as mesmas usadas na Nangate45:

| Hipótese | Valor |
|---|---:|
| Atraso máximo de entrada/saída no domínio A | 4 ns |
| Atraso máximo de entrada/saída no domínio B | 6 ns |
| Atraso mínimo de entrada/saída | 0,50 ns |
| Incerteza de setup/hold dos clocks | 0,10 / 0,05 ns |
| Transição dos clocks e das entradas | 0,10 ns |
| Carga em cada saída | 0,01 pF = 10 fF |

Em Sky130HD, `PCID_OUTPUT_LOAD=0.01` é interpretado na unidade de 1 pF da plataforma. Em Nangate45, cuja unidade é 1 fF, a carga equivalente exige `10.0`. Essa distinção mantém a mesma hipótese física de **10 fF por saída** entre as duas execuções. Os atrasos, transições e cargas são escolhas acadêmicas, não especificações externas fornecidas pelo professor.

## Área e recursos finais

| Grandeza final | Resultado Sky130HD |
|---|---:|
| Área do die | 87.273 µm² |
| Área do core | 74.821,8 µm² |
| Área das instâncias sem fillers, conforme métrica final ORFS | 26.635,5 µm² |
| Área de macros | 0 µm² |
| Utilização final | 35,5987% |
| Instâncias totais, incluindo fillers | 9.154 |
| Instâncias na categoria `stdcell` | 2.263 |
| Fillers | 6.891 |
| Tapcells | 969 |
| Células sequenciais | 587 |
| Buffers classificados como clock buffers | 75 |
| Buffers classificados como reparo de temporização | 83 |

A utilização é a fração final publicada pelo ORFS multiplicada por 100, sem recomputar o percentual com áreas arredondadas. Ela pode superar os 30% solicitados inicialmente após inserções e reparos de CTS e temporização. As categorias têm hierarquia: fillers integram o total; tapcells, células sequenciais e buffers são subconjuntos de recursos e não devem ser somados novamente a `stdcell`.

O coletor registra as chaves JSON duplicadas em [chaves_duplicadas.json](evidencias/chaves_duplicadas.json) e usa a última ocorrência de cada chave para consolidar as métricas. A área da tabela corresponde ao valor útil final adotado pelo ORFS, evitando confusão com a área ocupada por fillers no core.

## Temporização final

### Métricas globais

| Análise | Pior slack — WS | WNS | TNS |
|---|---:|---:|---:|
| Setup | +9,09761 ns | 0 ns | 0 ns |
| Hold | +0,291277 ns | 0 ns | 0 ns |

WNS é definido como `min(0, WS)`. Os slacks globais incluem os grupos considerados pelo ORFS, inclusive o grupo `path delay` do bundled-data; não devem ser atribuídos automaticamente a um clock específico.

### Grupos de clock

| Clock | Análise | Pior slack do `.rpt` | WNS | TNS dos endpoints reportados |
|---|---|---:|---:|---:|
| `CLK_A` | Setup | +13,863585 ns | 0 ns | 0 ns |
| `CLK_A` | Hold | +0,306879 ns | 0 ns | 0 ns |
| `CLK_B` | Setup | +22,265963 ns | 0 ns | 0 ns |
| `CLK_B` | Hold | +0,291277 ns | 0 ns | 0 ns |

As fontes são os relatórios [A/setup](evidencias/artefatos/reports/sky130hd/handshake_top/base/timing_CLK_A_max.rpt), [A/hold](evidencias/artefatos/reports/sky130hd/handshake_top/base/timing_CLK_A_min.rpt), [B/setup](evidencias/artefatos/reports/sky130hd/handshake_top/base/timing_CLK_B_max.rpt) e [B/hold](evidencias/artefatos/reports/sky130hd/handshake_top/base/timing_CLK_B_min.rpt). A coleta converte os segundos internos dos JSONs `report_checks` para ns e confronta os valores com os `.rpt`, respeitando o arredondamento publicado.

O TNS por clock considera o pior slack por endpoint reportado, com 547 endpoints em A e 312 em B. O limite de 100.000 caminhos solicitado pelo hook não foi atingido; essa coleta não prova, por si só, que todo endpoint possível do design esteja restringido.

O [log de CTS](evidencias/artefatos/logs/sky130hd/handshake_top/base/4_1_cts.log) registra árvores distintas para `CLK_A` e `CLK_B`, inicialmente com 292 e 295 sinks. As vistas das árvores de [CLK_A](evidencias/artefatos/reports/sky130hd/handshake_top/base/cts_default_CLK_A.webp) e [CLK_B](evidencias/artefatos/reports/sky130hd/handshake_top/base/cts_default_CLK_B.webp), assim como seus layouts, foram exportadas pelo fluxo.

## Roteamento e potência estimada

O roteamento detalhado reportou **zero violações DRC**, zero redes/pinos de antena violados nas métricas coletadas e zero erros/avisos contabilizados na etapa final. As fontes são o [relatório DRC](evidencias/artefatos/reports/sky130hd/handshake_top/base/5_route_drc.rpt) e o [JSON final bruto](evidencias/artefatos/logs/sky130hd/handshake_top/base/6_report.json).

| Parcela de potência estimada | Valor |
|---|---:|
| Interna | 1,89491 mW |
| Chaveamento | 0,662843 mW |
| Fuga | 0,00000852336 mW, equivalente a 8,52336 nW |
| Total | 2,55776 mW |

Esses valores são estimativas ORFS/OpenSTA com atividade padrão ou não especificada. **Não há anotação comprovada de atividade VCD/SAIF** nessa análise. Os VCDs da verificação funcional não foram presumidos como entrada de potência. As métricas da API são coletadas em W e convertidas para a tabela; a unidade nativa de potência da plataforma consta separadamente no JSON tratado.

## Diferenças observadas em relação à Nangate45

Esta seção compara somente os resultados físicos das duas execuções de João, sem substituir o relatório geral do grupo.

| Grandeza | Nangate45 `02` | Sky130HD `02` |
|---|---:|---:|
| Períodos A/B | 20 / 30 ns | 20 / 30 ns |
| Carga física por saída | 10 fF | 10 fF |
| Área de células sem fillers | 5.205,89 µm² | 26.635,5 µm² |
| Utilização final | 31,5346% | 35,5987% |
| Instâncias `stdcell` | 2.271 | 2.263 |
| Células sequenciais | 587 | 587 |

A razão observada entre áreas é `26635.5 / 5205.89 = 5.116416...`, aproximadamente **5,116 vezes**. Ela não deve ser atribuída apenas ao quadrado da razão entre os nós tecnológicos. As bibliotecas possuem células, dimensões, modelos, opções de mapeamento e regras físicas diferentes; também variam as inserções de taps, buffers e fillers e a geometria final escolhida pelo fluxo. A quantidade semelhante de instâncias `stdcell` não implica áreas semelhantes.

Os clocks e as cargas físicas são comparáveis nas hipóteses adotadas, mas as bibliotecas e condições de caracterização são distintas: Nangate45 usa a biblioteca típica a 1,1 V e Sky130HD usa TT/25 °C/1,8 V. Os slacks e a potência são resultados dessas condições e restrições, não uma medição de processos normalizada. A comparação de área tem como fonte os [resultados Nangate45](../nangate45/evidencias/metricas_tratadas.json) e os [resultados Sky130HD](evidencias/metricas_tratadas.json).

## Layout e artefatos finais

- [GDS final](evidencias/artefatos/results/sky130hd/handshake_top/base/6_final.gds).
- [DEF final](evidencias/artefatos/results/sky130hd/handshake_top/base/6_final.def) e [ODB final](evidencias/artefatos/results/sky130hd/handshake_top/base/6_final.odb).
- [Netlist final](evidencias/artefatos/results/sky130hd/handshake_top/base/6_final.v).
- [SDC exportado](evidencias/artefatos/results/sky130hd/handshake_top/base/6_final.sdc) e [SPEF extraído](evidencias/artefatos/results/sky130hd/handshake_top/base/6_final.spef).
- [Relatório `6_finish.rpt`](evidencias/artefatos/reports/sky130hd/handshake_top/base/6_finish.rpt) e [log final](evidencias/artefatos/logs/sky130hd/handshake_top/base/6_report.log).

![Vista final Sky130HD gerada automaticamente pelo OpenROAD](evidencias/artefatos/reports/sky130hd/handshake_top/base/final_all.webp)

A imagem e os artefatos são saídas do fluxo; não é alegada revisão visual humana ou certificação para fabricação.

## Reprodução

Execute da raiz de um checkout do projeto no Linux, com o ambiente ORFS da disciplina já disponível. Os caminhos dos arquivos de configuração são derivados do checkout, enquanto os resultados ficam em uma execução exclusiva.

```bash
RUN_ID="sky130hd_$(date +%Y%m%d_%H%M%S)"
make -f Makefile.physical finish PLATAFORMA=sky130hd RUN_ID="$RUN_ID" NUM_CORES=4
make -f Makefile.physical reports PLATAFORMA=sky130hd RUN_ID="$RUN_ID"
```

O ORFS resolve as dependências até `finish`. Na execução de referência, os sete alvos foram chamados individualmente, na ordem **`synth` → `floorplan` → `place` → `cts` → `grt` → `route` → `finish`**, mantendo o mesmo `RUN_ID`. O comando histórico de `finish` foi:

```bash
make --no-print-directory -j1 -f Makefile.physical finish \
  PLATAFORMA=sky130hd RUN_ID=joao_sky130hd_02 \
  PHYSICAL_WORK_ROOT=/home/asic/ENGG56_FISICA_JOAO NUM_CORES=4
```

Seu diretório de trabalho era `/media/sf_TrabalhoFinal/ETAPA_4_JOAO_20261208/projeto_02`; o caminho identifica a execução original e não é uma dependência fixa do repositório. Os resultados ficam, por padrão, em `$HOME/ENGG56_FISICA_JOAO/<RUN_ID>/sky130hd`. Para escolher outra raiz, forneça `PHYSICAL_WORK_ROOT` em todos os comandos da mesma execução.

O wrapper guarda os hashes das entradas e recusa uma retomada com arquivos alterados ou sem o marcador de execução esperado. Use um identificador novo nessas situações; não há alvo de limpeza destrutiva. `synth` é a síntese necessária à implementação física e não substitui o entregável independente de síntese lógica da Pessoa B.

Para abrir o banco final em uma sessão gráfica da VM, com os resultados originais disponíveis:

```bash
make -f Makefile.physical gui PLATAFORMA=sky130hd RUN_ID=joao_sky130hd_02
```

O alvo carrega o design por `gui_final` do ORFS. Para uma nova execução, use o seu novo identificador.

## Dificuldades e limites

O fluxo compartilha com a Nangate45 as correções da execução `02`: startpoints de bundled-data definidos pelas células lançadoras, incluindo CK → Q/QN; parâmetros explícitos no namespace global do SDC; e carga interpretada segundo a unidade real de cada Liberty. A Sky130HD conservou 0,01 pF, equivalente a 10 fF. Essas correções não exigiram relaxar os períodos nominais de 20 e 30 ns.

As métricas apresentadas pertencem à execução final `02`, não a uma mistura de runs. Chaves JSON duplicadas e a conversão entre segundos internos dos relatórios por caminho e ns das métricas foram tratadas explicitamente, com confronto de precisão contra os `.rpt`. Os registros anteriores permanecem preservados na área de execução original.

A aprovação dos caminhos analisados vale para a biblioteca, o corner e as hipóteses declaradas. Não foi feito signoff MCMM, varredura de corners slow/fast, análise Monte Carlo ou cálculo de MTBF. A STA não simula a resolução analógica de metastabilidade; clocks separados, sincronizadores preservados e o limite de 10 ns não dispensam a interpretação física do protocolo bundled-data e da liberação de reset.

**DRC zero do roteador e GDS gerado não constituem signoff DRC de foundry ou LVS do GDS.** Não são alegadas execução de LVS, certificação para fabricação, potência validada por atividade anotada ou cobertura física exaustiva. O relatório consolidado do grupo deverá incorporar estes resultados e seus limites, sem atribuir à simulação RTL ou à STA capacidades que elas não demonstram.
