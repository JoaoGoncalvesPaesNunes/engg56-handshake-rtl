# Implementação física do handshake em Sky130HD

O circuito `handshake_top` concluiu o fluxo OpenROAD na plataforma Sky130HD, da síntese necessária ao fluxo físico até `finish`, na execução **`ref_sky130hd`**. O processamento ocorreu em **13/12/2026, entre 00:10:56 e 00:12:29 UTC**, com o SDC atual, com os períodos nominais de **20 ns em CLK_A e 30 ns em CLK_B, sem relaxamento dos clocks**.

O registro [execucao.json](evidencias/execucao.json) documenta os comandos, horários, códigos de saída e hashes das entradas. As sete etapas terminaram com código zero, sem timeout, e as entradas permaneceram preservadas. A [coleta](evidencias/coleta.json) exportou 86 artefatos; os resultados consolidados estão em [metricas_tratadas.json](evidencias/metricas_tratadas.json), acompanhados do [manifesto SHA-256](evidencias/manifesto_sha256.json).

## Ambiente e escolhas de implementação

Foi utilizado o OpenROAD-flow-scripts no commit `f52850725e4ffe4030175328aa976cd8fb4943b9`, o mesmo da VM da disciplina, executado na imagem Docker `openroad/orfs:26Q4-174-gf52850725` (nela `openroad -version` imprime `unknown`; Yosys `0.68+post`). A execução anterior na VM (`joao_sky130hd_02`, 09/12/2026, OpenROAD `26Q4-518-gbc739caf43`, helper SDC antigo) e esta regeneração dão **os mesmos números** em todas as métricas (área, utilização, instâncias, slacks de setup/hold/removal/recovery, potência, DRC); DEF, netlist final e as vistas de layout `final_all`/`final_routing`/`final_placement` saíram idênticos byte a byte, e o `6_final.sdc` difere só pela linha `set_input_delay` de `RESET`. Imagem, comando e sha256 do SDC estão em `execucao.json`, campo `ambiente`. A biblioteca alvo é `sky130_fd_sc_hd__tt_025C_1v80.lib`, corner típico TT, 25 °C e tensão nominal de 1,8 V. As unidades publicadas pelo fluxo incluem **1 ns para tempo e 1 pF para capacitância**.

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

### `check_setup`/`check_timing`: o que existe e o que não existe nos artefatos

O fluxo executa `check_setup` apenas no início do floorplan, e a saída está no [log de floorplan](evidencias/artefatos/logs/sky130hd/handshake_top/base/2_1_floorplan.log) (seção "Floorplan check_setup"), sobre o SDC de entrada da síntese (`1_synth.sdc`):

```
Warning: There is 1 input port missing set_input_delay.
```

O aviso não nomeia a porta (é `RESET`, ver abaixo). Este trecho é da execução anterior, com o helper SDC antigo; com o SDC atual o `set_input_delay` de `RESET` existe. Não há `check_setup`/`check_timing` sobre o design **final** (pós-CTS/roteamento) em nenhum artefato commitado, nem relatório de caminhos sem restrição: nenhum desses comandos aparece em `post_final.tcl`, `auditar_cdc_sta.tcl` ou `Makefile.physical`. Na prática, os relatórios por clock acima cobrem apenas endpoints já restringidos; um endpoint sem restrição ficaria de fora sem violação, e é isso que um `check_setup` final exclui.

Para fechar a lacuna, `check_setup -verbose` foi rodado fora do fluxo sobre os artefatos finais. Nos artefatos anteriores (helper antigo), com `openroad/orfs:latest` (OpenROAD `26Q4-2853-g93e80ffb10`) e a Liberty `sky130_fd_sc_hd__tt_025C_1v80.lib` da imagem (script: `read_liberty`, `read_db 6_final.odb`, `read_sdc 6_final.sdc`, `source <plataforma>/setRC.tcl`, `read_spef 6_final.spef`, `check_setup -verbose`), a saída foi:

```
Warning: There is 1 input port missing set_input_delay.
  RESET
```

Nos artefatos regenerados (SDC atual), o mesmo `check_setup -verbose`, rodado na imagem de referência, **não emite aviso**: o `6_final.sdc` declara `set_input_delay 0.0000 -clock CLK_A` em `RESET`. Interpretação do aviso antigo: era o único problema reportado; não havia aviso de registrador sem clock, endpoint sem restrição, loop combinacional ou clock gerado sem definição (o comando só imprime classes com ocorrências). `RESET` é assíncrono, e a única exceção que o alcança é o `set_false_path -from RESET` até os quatro pinos assíncronos dos FF de reset (`restricoes_cdc.tcl`, linha 196; as exceções de REQ/ACK estão nas linhas 186-187); do segundo FF de cada cadeia até os resets funcionais, recovery/removal continuam temporizados (pior recovery +19,07 ns, pior removal +0,342 ns em [cdc_recovery_removal.json](evidencias/artefatos/reports/sky130hd/handshake_top/base/cdc_recovery_removal.json)). Em `report_checks -unconstrained` da sessão com os artefatos antigos, os piores setups por grupo reproduziam os do fluxo: `asynchronous` +19,07, `path delay` +9,10, `CLK_A` +13,86 (`IN_READY`), `CLK_B` +22,27 ns (`DATA_OUT[11]`).

`check_timing` não existe nesta versão (`invalid command name "check_timing"`); `check_setup` o substitui e cobre as mesmas classes (entradas sem delay, sem clock, endpoints sem restrição, loops, clocks gerados). Essas verificações foram rodadas fora do fluxo e não estão nos artefatos coletados.

**Proveniência do SDC.** As evidências atuais foram geradas com o helper SDC entregue (`SinteseFisica/comum/restricoes_cdc.tcl`, sha256 `6c0f523be23329b4cdec1b5b40707bd89b3b40b89484e9a4b3a10316a786d422`) e `handshake_top.sdc` sha256 `0f1062768dea5fecc0a1cd7096916425a06e38dba6b61b3beb558ac3ef71806a`, registrados em `evidencias/execucao.json` (`inputs_before` e `ambiente.sdc_sha256`). A execução anterior `joao_sky130hd_02` usou o helper antigo (sha256 `650bc789…`), sem a linha `set_input_delay -clock CLK_A 0.0 [get_ports RESET]` (linha 192 do helper atual). A regeneração confirma que a linha não tem efeito de temporização: todas as métricas ficaram iguais.

## Roteamento e potência estimada

O roteamento detalhado reportou **zero violações DRC**, zero redes/pinos de antena violados nas métricas coletadas e zero erros/avisos contabilizados na etapa final. As fontes são o [relatório DRC](evidencias/artefatos/reports/sky130hd/handshake_top/base/5_route_drc.rpt) e o [JSON final bruto](evidencias/artefatos/logs/sky130hd/handshake_top/base/6_report.json).

| Parcela de potência estimada | Valor |
|---|---:|
| Interna | 1,89491 mW |
| Chaveamento | 0,662843 mW |
| Fuga | 0,00000852336 mW, equivalente a 8,52336 nW |
| Total | 2,55776 mW |

Por grupo, no [`6_finish.rpt`](evidencias/artefatos/reports/sky130hd/handshake_top/base/6_finish.rpt) (seção `report_power`): sequencial 1,14 mW (44,6%), combinacional 0,408 mW (15,9%), clock 1,01 mW (39,4%).

### Atividade e método

O 2,55776 mW é a estimativa do `report_power` do ORFS/OpenSTA no fim do fluxo com a **atividade padrão do OpenSTA**: nenhum arquivo do repositório define atividade (`config.mk`, SDC, `restricoes_cdc.tcl`, `post_final.tcl` não contêm `set_power_activity`, `read_vcd` ou `read_saif`), e os VCDs da verificação funcional não foram anotados. É, portanto, **uma estimativa com atividade padrão, não uma medida de consumo do circuito executando o protocolo**, e depende de como o OpenSTA propaga a atividade.

Essa dependência foi observada na reprodução independente, com `report_power` sobre `6_final.odb` + `6_final.sdc` + `6_final.spef` (mesmo procedimento da seção anterior, imagem `openroad/orfs:latest`):

| Leitura | Total | Sequencial | Combinacional | Clock |
|---|---:|---:|---:|---:|
| Fluxo ORFS (`6_finish.rpt`) | 2,56 mW | 1,14 mW | 0,408 mW | 1,01 mW |
| Reprodução, atividade padrão (avisa STA-2402) | 2,26 mW | 1,12 mW | 0,130 mW | 1,01 mW |
| Reprodução, `set_power_activity -global -activity 0.1 -duty 0.5` | 2,38 mW | 1,22 mW | 0,158 mW | 1,01 mW |

A reprodução com atividade padrão emite `[WARNING STA-2402] power activity propagation through registers did not converge after 50 passes`; repetir o comando na mesma sessão dá o mesmo valor. A diferença de 2,26 para 2,558 mW está inteira em sequencial (chaveamento 9,19 µW contra 21,3 µW) e sobretudo em combinacional (chaveamento 73,1 µW contra 225 µW); as parcelas de clock são idênticas (592 µW interna + 417 µW de chaveamento nas duas). Como o grupo de clock coincide e as outras duas parcelas são exatamente as que dependem da atividade propagada pelos registradores, a divergência é compatível com a propagação de atividade não convergida (o resultado depende do estado da sessão do STA), mas **a causa exata da diferença não foi identificada**: o `6_report.log` não registra o aviso STA-2402, e não foi possível reproduzir 2,558 mW nem com atividade padrão nem com atividade global 0,1. Na Nangate45 a mesma reprodução dá 0,367 mW contra 0,366 mW do fluxo (0,3% de diferença), sem aviso.

Uma reexecução completa do fluxo com OpenROAD `26Q4-2853` e o SDC entregue deu **2,2275 mW**, abaixo do intervalo anterior. Por isso este relatório registra as leituras e trata o intervalo **2,23 a 2,56 mW** (2,26 e 2,56 das duas leituras acima, mais a reexecução) como a incerteza dessa estimativa, sem tomar 2,558 mW como valor de referência reproduzível. A razão Sky130HD/Nangate45 de 7,0× (2,558/0,366) fica entre 6,1× e 7,0× conforme a leitura usada para a Sky130HD. A estimativa usa atividade padrão, sem VCD/SAIF, e por isso a potência é apenas indicativa; ela não foi validada por atividade real; para isso seria preciso anotar VCD/SAIF do testbench no `report_power`.

## Dimensionamento do floorplan

`CORE_UTILIZATION = 30`, `PLACE_DENSITY = 0.45`, `CORE_MARGIN = 10` e `ASPECT_RATIO = 1` ([config.mk](config.mk), linhas 14-17) são valores iniciais **escolhidos, não otimizados**, e idênticos nas duas plataformas (`diff` entre os dois `config.mk`: só o comentário e `PLATFORM`). Não houve varredura de utilização; a motivação provável (não há registro dela no projeto) é deixar folga para CTS, reparo de timing e roteamento. 

Consequências medidas:

- O floorplan define o core a partir da área sintetizada: 22.756,826 µm² de instâncias a 30% resultam em core de 74.821,76 µm² e die de 295,42 × 295,42 µm ([2_1_floorplan.log](evidencias/artefatos/logs/sky130hd/handshake_top/base/2_1_floorplan.log)).
- Depois de posicionamento, CTS e reparo a área de células cresceu de 22.760,6 µm² (floorplan) para 24.493,5 µm² (`detailedplace__design__instance__area`) e 26.635,5 µm² (`cts__design__instance__area`), e a utilização foi de 30,4% para 32,7% e 35,6% (`2_1_floorplan.json`, `3_5_place_dp.json`, `4_1_cts.json`). O núcleo final tem 74.821,8 µm² dos quais 26.635,5 são células e 48.186,2 µm² (64,4%) são fillers (`finish__design__instance__area__class:fill_cell`, `6_report.json`).
- O die de 87.273 µm² é 3,28 vezes a área de células; na Nangate45, 22.422,1 / 5.205,89 = 4,31 (utilização final 31,5%). A Sky130HD fica mais compacta que a Nangate45 em razão die/células porque a utilização final é maior (35,6% contra 31,5%) e porque a margem fixa de 10 µm pesa menos num die maior (87.273 contra 22.422,1 µm²).
- Efeito sobre o resultado: o fio roteado é 57.460 (unidade do ORFS) e os slacks de setup/hold e a ausência de DRC/antenas estão na [tabela comparativa](../comum/tabela_comparativa.md). Não foi rodada uma configuração mais densa para quantificar o efeito de utilização maior sobre área do die, comprimento de fio ou timing; isso fica registrado como não explorado. A utilização baixa torna o resultado conservador em roteabilidade e pouco representativo de um die dimensionado ao mínimo, e o die de 87.273 µm² não deve ser lido como a área mínima necessária.

## Diferenças observadas em relação à Nangate45

A comparação completa, lado a lado, com **todos os números lidos dos `6_report.json` e relatórios de cada plataforma**, fica em [`../comum/tabela_comparativa.md`](../comum/tabela_comparativa.md). Resumo das grandezas principais (fontes e demais linhas, inclusive DRC/antenas, fmax e skew, naquele arquivo):

| Grandeza | Nangate45 `02` | Sky130HD `02` |
|---|---:|---:|
| Períodos A/B | 20 / 30 ns | 20 / 30 ns |
| Carga física por saída | 10 fF | 10 fF |
| Área de células sem fillers | 5.205,89 µm² | 26.635,5 µm² |
| Die / core | 22.422,1 / 16.508,5 µm² | 87.273 / 74.821,8 µm² |
| Utilização final | 31,5346% | 35,5987% |
| Instâncias `stdcell` | 2.271 | 2.263 |
| Células sequenciais | 587 | 587 |
| Setup WS global (WNS / TNS) | +9,76416 ns (0 / 0) | +9,09761 ns (0 / 0) |
| Hold WS global (valor do JSON) | +0,00212452 ns (é removal) | +0,291277 ns (hold de dado) |
| Hold de dados `CLK_A` / `CLK_B` | +0,030118 / +0,030306 ns | +0,306879 / +0,291277 ns |
| Potência total | 0,366 mW | 2,558 mW (2,26 e 2,2275 mW nas reproduções) |
| DRC / antenas | 0 / 0 | 0 / 0 |

**Hold da Nangate45.** O +0,00212452 ns de `finish__timing__hold__ws` é um **removal** (`u_reset_a.reset_ff2` → `u_sender.DATA_LINK[14]/RN`, grupo `asynchronous`), conforme o caminho `report_checks -path_delay min` em `6_finish.rpt` e `cdc_recovery_removal.rpt`; o pior hold de dado na Nangate45 é +0,030 ns. Em Sky130HD o pior removal é +0,342 ns e o +0,291277 ns do JSON é hold de dado. Os dois números não medem a mesma coisa.

**Razão de área 5,116× (`26635.5 / 5205.89`).** As duas execuções têm quase o mesmo número de instâncias (2.263 e 2.271); a razão é a da área média por célula (11,770 contra 2,292 µm², 5,135×) vezes 0,996. Os sequenciais, 587 em cada, respondem por 67,9% da diferença: 17.261,6 contra 2.714,26 µm² (6,36×), principalmente o banco de 512 bits, que ocupa `512 sky130_fd_sc_hd__edfxtp_1` (1,54E+04 µm²) contra `512 DFF_X1` mais muxes (2,32E+03 µm² mais MUX2) em `synth_stat.txt`. Sequenciais são 75,84% da área sintetizada Sky130HD e 53,75% da Nangate45. O restante vem de combinacional (14,5%), buffers de clock (7,0%), taps (5,4%) e reparo (3,0%). A decomposição completa por classe está em [tabela_comparativa.md](../comum/tabela_comparativa.md). A explicação de que as células Sky130HD são maiores é consistente com essas áreas por célula, mas não foi checada contra LEF/Liberty.

Os clocks e as cargas físicas são comparáveis nas hipóteses adotadas, mas as bibliotecas e condições de caracterização são distintas: Nangate45 usa a biblioteca típica a 1,1 V e Sky130HD usa TT/25 °C/1,8 V. Os slacks e a potência são resultados dessas condições e restrições, não uma medição de processos normalizada. Fontes: [Nangate45](../nangate45/evidencias/metricas_tratadas.json) e [Sky130HD](evidencias/metricas_tratadas.json).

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

O ORFS resolve as dependências até `finish`; os sete alvos também podem ser chamados individualmente, na ordem **`synth` → `floorplan` → `place` → `cts` → `grt` → `route` → `finish`**, mantendo o mesmo `RUN_ID`. Os resultados ficam, por padrão, em `$HOME/ENGG56_FISICA_JOAO/<RUN_ID>/sky130hd`. Para escolher outra raiz, forneça `PHYSICAL_WORK_ROOT` em todos os comandos da mesma execução.

As evidências atuais foram geradas em Docker, com o próprio `Scripts/executar_fluxo_fisico.py` (que chama `Makefile.physical` etapa a etapa) e o coletor do projeto. A raiz do projeto é montada somente leitura em `/work`; `/out` é um diretório de saída no host:

```bash
docker run --rm -u "$(id -u):$(id -g)" -e HOME=/tmp -e ORFS_HOME=/OpenROAD-flow-scripts \
  -v "<raiz_do_projeto>:/work:ro" -v "<saida>:/out" -w /work openroad/orfs:26Q4-174-gf52850725 \
  python3 Scripts/executar_fluxo_fisico.py --project-dir /work --platform sky130hd \
    --run-id ref_sky130hd --work-root /out --jobs 4
python3 -I Scripts/coletar_resultados_fisicos.py --work-home <saida>/ref_sky130hd/sky130hd \
  --platform sky130hd --output-dir SinteseFisica/sky130hd/evidencias
```

Os sete comandos `make`, horários e códigos de saída estão em `execucao.json`. Nos JSONs de evidência, caminhos do host foram trocados por `<raiz_do_projeto>`; `/work`, `/out` e `/OpenROAD-flow-scripts` são caminhos do contêiner. O fluxo completo levou cerca de 1,5 minuto.

O wrapper guarda os hashes das entradas e recusa uma retomada com arquivos alterados ou sem o marcador de execução esperado. Use um identificador novo nessas situações; não há alvo de limpeza destrutiva. `synth` é a síntese necessária à implementação física e não substitui o entregável independente de síntese lógica (`SinteseLogica/`).

Para abrir o banco final de uma execução feita na VM, em uma sessão gráfica, com os resultados disponíveis:

```bash
make -f Makefile.physical gui PLATAFORMA=sky130hd RUN_ID=<RUN_ID>
```

O alvo carrega o design por `gui_final` do ORFS. Para uma nova execução, use o seu novo identificador.

## Dificuldades e limites

O fluxo compartilha com a Nangate45 as correções da execução `02`: startpoints de bundled-data definidos pelas células lançadoras, incluindo CK → Q/QN; parâmetros explícitos no namespace global do SDC; e carga interpretada segundo a unidade real de cada Liberty. A Sky130HD conservou 0,01 pF, equivalente a 10 fF. Essas correções não exigiram relaxar os períodos nominais de 20 e 30 ns.

As métricas apresentadas pertencem à execução final `02`, não a uma mistura de runs. Chaves JSON duplicadas e a conversão entre segundos internos dos relatórios por caminho e ns das métricas foram tratadas explicitamente, com confronto de precisão contra os `.rpt`. Os registros anteriores permanecem preservados na área de execução original.

A aprovação dos caminhos analisados vale para a biblioteca, o corner e as hipóteses declaradas. Não foi feito signoff MCMM, varredura de corners slow/fast, análise Monte Carlo ou cálculo de MTBF. A STA não simula a resolução analógica de metastabilidade; clocks separados, sincronizadores preservados e o limite de 10 ns não dispensam a interpretação física do protocolo bundled-data e da liberação de reset.

**DRC zero do roteador e GDS gerado não constituem signoff DRC de foundry ou LVS do GDS.** Não são alegadas execução de LVS, certificação para fabricação, potência validada por atividade anotada ou cobertura física exaustiva. O relatório consolidado do grupo deverá incorporar estes resultados e seus limites, sem atribuir à simulação RTL ou à STA capacidades que elas não demonstram.
