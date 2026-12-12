# Implementação física do handshake em Nangate45

O circuito `handshake_top` concluiu o fluxo OpenROAD na plataforma Nangate45, da síntese necessária ao fluxo físico até `finish`, com dois clocks separados. A execução de referência é **`joao_nangate45_02`**, realizada em **08/12/2026, entre 23:23:45 e 23:26:30 UTC**. As evidências foram coletadas e consolidadas em **09/12/2026**. Este documento apresenta os resultados dessa execução; os números do contador usado anteriormente para validar a VM não são reutilizados.

O registro [execucao.json](evidencias/execucao.json) contém os comandos, os sete códigos de saída, os horários e os hashes das entradas antes e depois do fluxo. Todas as etapas terminaram com código zero e sem timeout, e os hashes de entrada permaneceram iguais. A [coleta](evidencias/coleta.json) preservou 86 artefatos, incluindo layout, netlist, parasitas, restrições, relatórios e imagens. O [manifesto SHA-256](evidencias/manifesto_sha256.json) permite conferir os arquivos exportados.

## Ambiente e configuração

O fluxo usa o OpenROAD-flow-scripts no commit `f52850725e4ffe4030175328aa976cd8fb4943b9`, OpenROAD `26Q4-518-gbc739caf43` e Yosys `0.68+`, revisão `a5af9d690`, instalados na VM da disciplina. A biblioteca alvo é `NangateOpenCellLibrary_typical.lib`, no corner típico da plataforma e tensão nominal de 1,1 V.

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

O [config.mk](config.mk) seleciona os cinco módulos RTL, sem incluir o testbench, e calcula a raiz do projeto a partir de `DESIGN_CONFIG`. O dimensionamento parte da área sintetizada; não usa o die/core do contador. LEF, Liberty, GDS das células, PDN, tapcells e camadas de roteamento são fornecidos pela configuração Nangate45 do ORFS.

O arquivo [io_constraints.tcl](io_constraints.tcl) coloca os sinais do domínio A na borda inferior, os do domínio B na direita e `RESET` na esquerda. As camadas dos pinos permanecem as da plataforma tecnológica.

## Restrições de temporização e CDC

O [handshake_top.sdc](handshake_top.sdc) carrega o helper comum [restricoes_cdc.tcl](../comum/restricoes_cdc.tcl). O carregamento usa caminhos derivados da configuração e `PCID_CDC_COMMON`, pois o ORFS copia o SDC para seu diretório de resultados antes de lê-lo. A resolução dos endpoints é conferida contra a netlist real; uma coleção vazia ou uma quantidade inesperada interrompe a execução.

São criados `CLK_A` e `CLK_B` separadamente, com períodos de 20 e 30 ns. **Não há `set_clock_groups` geral** nem exclusão de todos os caminhos entre os domínios. As exceções de controle são limitadas aos pinos D dos primeiros FF de REQ e ACK. Os caminhos FF1 → FF2 e FF2 → lógica funcional continuam temporizados no domínio de destino.

O reset externo possui uma exceção própria: `set_false_path -from RESET` termina somente nos **quatro pinos assíncronos** dos dois FF de `u_reset_a` e dos dois FF de `u_reset_b`. Isso não exclui o caminho dos segundos estágios de reset para os resets funcionais. As verificações de recovery/removal desses caminhos permanecem presentes; o [relatório correspondente](evidencias/artefatos/reports/nangate45/handshake_top/base/cdc_recovery_removal.rpt) mostra, por exemplo, uma verificação de removal entre o segundo FF de reset A e `DATA_LINK`.

Para o barramento bundled-data, o helper identifica **16 células lançadoras de `DATA_LINK`** e **256 pinos D do banco `storage` do Receiver**. O `set_max_delay 10.0 -ignore_clock_latency` parte das células sequenciais lançadoras, de modo que o orçamento inclui o arco CK → Q/QN e o caminho até D. Usar as células como startpoints evita a referência inválida a Q que havia gerado avisos na primeira execução. O `set_min_delay 0.0 -ignore_clock_latency` evita uma obrigação de hold fundada em uma relação periódica de fase que não existe entre os clocks independentes.

A arquitetura lança o dado um ciclo A antes de REQ, sincroniza o controle por dois FF em B e captura em um estado separado. A referência digital ideal para o intervalo mínimo de estabilização é `T_A + 3*T_B = 110 ns`; o limite físico escolhido, **10 ns**, é conservador em relação a esse intervalo. Essa comparação não transforma os 110 ns em uma garantia analógica. A retenção após a captura depende do handshake, que mantém os dados até o retorno de ACK baixo observado pelo Sender.

O [caminho máximo exportado](evidencias/artefatos/reports/nangate45/handshake_top/base/cdc_bundled_max.rpt) registra chegada de 0,204640 ns, incluindo CK → Q, e slack de +9,764165 ns sob a restrição de 10 ns e o setup da célula de captura. O [relatório mínimo](evidencias/artefatos/reports/nangate45/handshake_top/base/cdc_bundled_min.rpt) também foi preservado. As contagens e os nomes encontrados estão em [cdc_endpoints.json](evidencias/artefatos/reports/nangate45/handshake_top/base/cdc_endpoints.json): oito FF nas quatro cadeias, dois primeiros estágios de controle, quatro pinos de reset externo, 16 lançadores e 256 destinos de armazenamento.

As restrições externas são hipóteses acadêmicas explícitas:

| Hipótese de interface | Valor |
|---|---:|
| Atraso máximo de entrada/saída no domínio A | 4 ns |
| Atraso máximo de entrada/saída no domínio B | 6 ns |
| Atraso mínimo de entrada/saída | 0,50 ns |
| Incerteza de setup/hold dos clocks | 0,10 / 0,05 ns |
| Transição dos clocks e das entradas | 0,10 ns |
| Carga em cada saída | 10 fF |

A unidade de tempo confirmada na plataforma é **1 ns**, e a unidade de capacitância é **1 fF**. Por isso `PCID_OUTPUT_LOAD=10.0` representa 10 fF, e não 10 pF. Esses valores não foram fornecidos como especificações elétricas de uma placa ou encapsulamento pelo professor.

## Resultados de área e recursos

Os valores abaixo vêm de [metricas_tratadas.json](evidencias/metricas_tratadas.json), com as chaves originais indicadas no próprio arquivo. A utilização final publicada pelo ORFS é apresentada como percentual, sem recalculá-la a partir de áreas arredondadas.

| Grandeza final | Resultado |
|---|---:|
| Área do die | 22.422,1 µm² |
| Área do core | 16.508,5 µm² |
| Área das instâncias sem fillers, conforme métrica final ORFS | 5.205,89 µm² |
| Área de macros | 0 µm² |
| Utilização final | 31,5346% |
| Instâncias totais, incluindo fillers | 5.919 |
| Instâncias na categoria `stdcell` | 2.271 |
| Fillers | 3.648 |
| Tapcells | 228 |
| Células sequenciais | 587 |
| Buffers classificados como clock buffers | 147 |
| Buffers classificados como reparo de temporização | 87 |

O DEF usa 2.000 unidades de banco de dados por micrômetro e informa um die de 149,74 × 149,74 µm. A tabela mantém a área arredondada publicada nas métricas. O aumento da utilização final em relação aos 30% iniciais inclui as alterações posteriores de CTS e reparo de temporização. As categorias de recursos têm hierarquia: fillers estão incluídos no total, e os subconjuntos de células não devem ser somados novamente a `stdcell`.

O JSON bruto do ORFS contém chaves duplicadas, incluindo área e contagem de instâncias. O coletor preserva essas ocorrências em [chaves_duplicadas.json](evidencias/chaves_duplicadas.json) e usa a última ocorrência de cada chave na consolidação; isso evita confundir a área preenchida por fillers com a área útil de células adotada na tabela.

## Temporização final

### Métricas globais

| Análise | Pior slack — WS | WNS | TNS |
|---|---:|---:|---:|
| Setup | +9,76416 ns | 0 ns | 0 ns |
| Hold | +0,00212452 ns | 0 ns | 0 ns |

WNS é `min(0, WS)`: um pior slack positivo não é chamado de WNS positivo. O resumo global considera os grupos analisados pelo ORFS, incluindo restrições `path delay` do barramento e verificações assíncronas de reset. Por isso o pior slack global não coincide necessariamente com o pior slack de cada grupo de clock.

### Grupos de clock

| Clock | Análise | Pior slack do `.rpt` | WNS | TNS dos endpoints reportados |
|---|---|---:|---:|---:|
| `CLK_A` | Setup | +15,566543 ns | 0 ns | 0 ns |
| `CLK_A` | Hold | +0,030118 ns | 0 ns | 0 ns |
| `CLK_B` | Setup | +23,604912 ns | 0 ns | 0 ns |
| `CLK_B` | Hold | +0,030306 ns | 0 ns | 0 ns |

As fontes são os relatórios [A/setup](evidencias/artefatos/reports/nangate45/handshake_top/base/timing_CLK_A_max.rpt), [A/hold](evidencias/artefatos/reports/nangate45/handshake_top/base/timing_CLK_A_min.rpt), [B/setup](evidencias/artefatos/reports/nangate45/handshake_top/base/timing_CLK_B_max.rpt) e [B/hold](evidencias/artefatos/reports/nangate45/handshake_top/base/timing_CLK_B_min.rpt). O coletor confronta os valores `.rpt` com os JSONs do OpenSTA, convertendo explicitamente os segundos internos do `report_checks -format json` para ns e respeitando o arredondamento impresso.

O TNS por clock foi calculado pela soma dos slacks negativos dos piores caminhos por endpoint reportado: 291 endpoints no grupo A e 312 no grupo B. O limite de 100.000 caminhos não foi atingido. Isso descreve a cobertura dos relatórios exportados e não constitui prova de que todos os endpoints possíveis do circuito estejam restringidos.

O [log de CTS](evidencias/artefatos/logs/nangate45/handshake_top/base/4_1_cts.log) registra a construção de árvores distintas para `CLK_A` e `CLK_B`, inicialmente com 292 e 295 sinks, respectivamente. Foram exportadas as imagens das árvores de [CLK_A](evidencias/artefatos/reports/nangate45/handshake_top/base/cts_default_CLK_A.webp) e [CLK_B](evidencias/artefatos/reports/nangate45/handshake_top/base/cts_default_CLK_B.webp), além das vistas de layout de [CLK_A](evidencias/artefatos/reports/nangate45/handshake_top/base/cts_default_CLK_A_layout.webp) e [CLK_B](evidencias/artefatos/reports/nangate45/handshake_top/base/cts_default_CLK_B_layout.webp).

## Roteamento e potência estimada

O roteamento detalhado terminou com **zero violações DRC reportadas pelo roteador**, zero redes/pinos de antena violados nas métricas coletadas e zero erros/avisos contabilizados na etapa final. As fontes incluem o [relatório DRC](evidencias/artefatos/reports/nangate45/handshake_top/base/5_route_drc.rpt) e o [resumo final bruto](evidencias/artefatos/logs/nangate45/handshake_top/base/6_report.json).

| Parcela de potência estimada | Valor |
|---|---:|
| Interna | 219,189 µW |
| Chaveamento | 57,4394 µW |
| Fuga | 88,9683 µW |
| Total | 365,597 µW |

A potência é a estimativa ORFS/OpenSTA com atividade padrão ou não especificada. **Não houve anotação comprovada de atividade VCD/SAIF** para essa análise. A existência dos VCDs funcionais da Etapa 2 não significa que tenham sido aplicados ao cálculo de potência. As métricas da API estão em W, convertidas para µW na tabela; a unidade nativa de potência da plataforma está documentada separadamente pelo coletor.

## Layout e artefatos finais

- [GDS final](evidencias/artefatos/results/nangate45/handshake_top/base/6_final.gds).
- [DEF final](evidencias/artefatos/results/nangate45/handshake_top/base/6_final.def) e [ODB final](evidencias/artefatos/results/nangate45/handshake_top/base/6_final.odb).
- [Netlist final](evidencias/artefatos/results/nangate45/handshake_top/base/6_final.v).
- [SDC efetivamente exportado](evidencias/artefatos/results/nangate45/handshake_top/base/6_final.sdc) e [SPEF extraído](evidencias/artefatos/results/nangate45/handshake_top/base/6_final.spef).
- [Relatório `6_finish.rpt`](evidencias/artefatos/reports/nangate45/handshake_top/base/6_finish.rpt) e [log da etapa final](evidencias/artefatos/logs/nangate45/handshake_top/base/6_report.log).

![Vista final gerada automaticamente pelo OpenROAD](evidencias/artefatos/reports/nangate45/handshake_top/base/final_all.webp)

A imagem é uma saída automática do fluxo. Sua presença, assim como a existência do GDS, não constitui uma revisão visual humana ou uma certificação de fabricação.

## Reprodução na VM

Execute a partir da raiz de um checkout do projeto dentro do Linux, com o ambiente ORFS da disciplina disponível. Não é necessário instalar componentes adicionais pelos arquivos deste diretório.

```bash
RUN_ID="nangate45_$(date +%Y%m%d_%H%M%S)"
make -f Makefile.physical finish PLATAFORMA=nangate45 RUN_ID="$RUN_ID" NUM_CORES=4
make -f Makefile.physical reports PLATAFORMA=nangate45 RUN_ID="$RUN_ID"
```

O ORFS resolve as dependências até `finish`. Os alvos também podem ser chamados individualmente, mantendo o mesmo identificador: **`synth` → `floorplan` → `place` → `cts` → `grt` → `route` → `finish`**. `synth` é a síntese necessária à implementação física; não substitui o entregável de síntese lógica independente da Pessoa B.

O diretório de escrita é `<PHYSICAL_WORK_ROOT>/<RUN_ID>/nangate45`; o padrão é `$HOME/ENGG56_FISICA_JOAO/<RUN_ID>/nangate45`. A raiz pode ser substituída por `PHYSICAL_WORK_ROOT=/outro/caminho` em todos os comandos da mesma execução. O wrapper cria um marcador de hashes das entradas e recusa retomar um resultado sem seu marcador ou com fontes/restrições alterados. Nesse caso use um novo `RUN_ID`. Não existe alvo de limpeza destrutiva no wrapper.

O comando histórico da etapa `finish`, transcrito de `execucao.json`, foi:

```bash
make --no-print-directory -j1 -f Makefile.physical finish \
  PLATAFORMA=nangate45 RUN_ID=joao_nangate45_02 \
  PHYSICAL_WORK_ROOT=/home/asic/ENGG56_FISICA_JOAO NUM_CORES=4
```

Seu diretório de trabalho era `/media/sf_TrabalhoFinal/ETAPA_4_JOAO_20261208/projeto_02`. Esse caminho registra a execução original; não é dependência fixa do checkout. Os demais seis comandos e seus horários também estão em `execucao.json`.

Para abrir o ODB dessa execução em uma sessão gráfica da VM, enquanto o diretório original de resultados estiver disponível:

```bash
make -f Makefile.physical gui PLATAFORMA=nangate45 RUN_ID=joao_nangate45_02
```

O alvo usa `gui_final` do ORFS para carregar tecnologia e banco de dados. Para visualizar uma nova execução, substitua o identificador pelo usado no seu comando `finish`.

## Dificuldades encontradas e correções

| Ocorrência real | Tratamento adotado na execução de referência |
|---|---|
| A execução `joao_nangate45_01` chegou a `finish`, mas reportou avisos de startpoint ao usar pinos Q em `set_max_delay` | A execução `02` usa as 16 células sequenciais lançadoras como startpoints legais e inclui CK → Q/QN no orçamento, mantendo o limite de 10 ns. O relatório exportado mostra o caminho efetivamente analisado. |
| Variáveis do SDC podiam ficar em escopo local durante o carregamento pelo hook | As configurações passaram a usar o namespace global `::`, e os procedimentos do helper são explicitamente `::pcid_cdc::...`, evitando que defaults substituam os parâmetros da plataforma. |
| A carga inicial assumia incorretamente a unidade pF | A unidade Nangate45 foi conferida como 1 fF; o SDC final usa `10.0` para a hipótese de 10 fF por saída. |
| Relatórios JSON apresentavam duplicações de chaves e unidades de slack diferentes entre métricas e `report_checks` | A coleta registra as duplicações, consolida a última ocorrência e converte os slacks internos para ns, com confronto de precisão contra os `.rpt`. |

Os resultados da primeira execução não são usados nas tabelas finais. A correção das restrições e da carga foi seguida por nova execução completa, preservando os registros anteriores. [preservacao_exemplo.json](evidencias/preservacao_exemplo.json) confirma que os oito arquivos de referência do exemplo do professor permaneceram preservados.

## Limites da análise

Os slacks e a potência correspondem às restrições declaradas, à biblioteca típica e à extração/modelos disponíveis nesse fluxo. Não foram executadas varreduras de corners slow/fast, análise estatística de variações, Monte Carlo, cálculo de MTBF ou simulação analógica de resolução de metastabilidade. A margem global de hold de aproximadamente 2,12 ps merece atenção em uma análise posterior de variações; o valor positivo neste corner não garante robustez em outros cenários.

As duas cadeias de controle e as duas de reset foram encontradas fisicamente com dois FF e fanout funcional exclusivo do primeiro para o segundo estágio. As restrições específicas do barramento e as verificações de recovery/removal ficaram representadas nos relatórios. Isso não equivale a signoff CDC: continuam necessárias a interpretação do protocolo bundled-data, a retenção dos dados e a análise das hipóteses de estabilidade física. Os clocks declarados separadamente e os números de STA não estabelecem uma relação analógica de fase entre eles.

DRC zero do roteador e GDS gerado não substituem verificações completas de foundry. Mesmo uma equivalência lógica aprovada não substituiria essas verificações físicas. **Não é alegada execução de signoff DRC, LVS do GDS, signoff multi-corner ou certificação para fabricação.** A comparação com a segunda tecnologia e a consolidação do relatório geral pertencem aos entregáveis posteriores, fora deste README de Nangate45.
