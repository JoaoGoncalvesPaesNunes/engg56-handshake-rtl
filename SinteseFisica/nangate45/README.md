# Implementação física do handshake em Nangate45

O circuito `handshake_top` concluiu o fluxo OpenROAD na plataforma Nangate45, da síntese necessária ao fluxo físico até `finish`, com dois clocks separados. A execução de referência é **`ref_nangate45_m20`**, realizada em **13/12/2026, entre 00:10:56 e 00:11:59 UTC**, com `HOLD_SLACK_MARGIN = 0.02` (20 ps) no [config.mk](config.mk) e o SDC atual. As evidências foram coletadas e consolidadas logo em seguida. Ela substitui a execução anterior `joao_nangate45_02` (08/12/2026, sem margem de hold, helper SDC anterior), cujos números aparecem abaixo apenas como histórico. Este documento apresenta os resultados dessa execução; os números do contador usado anteriormente para validar a VM não são reutilizados.

O registro [execucao.json](evidencias/execucao.json) contém os comandos, os sete códigos de saída, os horários e os hashes das entradas antes e depois do fluxo. Todas as etapas terminaram com código zero e sem timeout, e os hashes de entrada permaneceram iguais. A [coleta](evidencias/coleta.json) preservou 86 artefatos, incluindo layout, netlist, parasitas, restrições, relatórios e imagens. O [manifesto SHA-256](evidencias/manifesto_sha256.json) permite conferir os arquivos exportados.

## Ambiente e configuração

O fluxo usa o OpenROAD-flow-scripts no commit `f52850725e4ffe4030175328aa976cd8fb4943b9`, o mesmo da VM da disciplina, executado na imagem Docker `openroad/orfs:26Q4-174-gf52850725` (id `sha256:55266bc7…`; nela `openroad -version` imprime `unknown` e o Yosys é `0.68+post`). A imagem foi aferida antes: com a configuração anterior, sem margem, ela reproduz exatamente a evidência da VM (OpenROAD `26Q4-518-gbc739caf43`): mesma folga, área, setup e buffers de hold. Imagem, comando e sha256 do SDC estão em `execucao.json`, campo `ambiente`. A biblioteca alvo é `NangateOpenCellLibrary_typical.lib`, no corner típico da plataforma e tensão nominal de 1,1 V.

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
| Margem de hold/removal no reparo (`HOLD_SLACK_MARGIN`) | 0,02 ns = 20 ps |

O [config.mk](config.mk) seleciona os cinco módulos RTL, sem incluir o testbench, e calcula a raiz do projeto a partir de `DESIGN_CONFIG`. O dimensionamento parte da área sintetizada; não usa o die/core do contador. LEF, Liberty, GDS das células, PDN, tapcells e camadas de roteamento são fornecidos pela configuração Nangate45 do ORFS.

O arquivo [io_constraints.tcl](io_constraints.tcl) coloca os sinais do domínio A na borda inferior, os do domínio B na direita e `RESET` na esquerda. As camadas dos pinos permanecem as da plataforma tecnológica.

## Restrições de temporização e CDC

O [handshake_top.sdc](handshake_top.sdc) carrega o helper comum [restricoes_cdc.tcl](../comum/restricoes_cdc.tcl). O carregamento usa caminhos derivados da configuração e `PCID_CDC_COMMON`, pois o ORFS copia o SDC para seu diretório de resultados antes de lê-lo. A resolução dos endpoints é conferida contra a netlist real; uma coleção vazia ou uma quantidade inesperada interrompe a execução.

São criados `CLK_A` e `CLK_B` separadamente, com períodos de 20 e 30 ns. **Não há `set_clock_groups` geral** nem exclusão de todos os caminhos entre os domínios. As exceções de controle são limitadas aos pinos D dos primeiros FF de REQ e ACK. Os caminhos FF1 → FF2 e FF2 → lógica funcional continuam temporizados no domínio de destino.

O reset externo possui uma exceção própria: `set_false_path -from RESET` termina somente nos **quatro pinos assíncronos** dos dois FF de `u_reset_a` e dos dois FF de `u_reset_b`. Isso não exclui o caminho dos segundos estágios de reset para os resets funcionais. As verificações de recovery/removal desses caminhos permanecem presentes; o [relatório correspondente](evidencias/artefatos/reports/nangate45/handshake_top/base/cdc_recovery_removal.rpt) mostra, por exemplo, uma verificação de removal entre o segundo FF de reset A e `DATA_LINK`.

Para o barramento bundled-data, o helper identifica **16 células lançadoras de `DATA_LINK`** e **256 pinos D do banco `storage` do Receiver**. O `set_max_delay 10.0 -ignore_clock_latency` parte das células sequenciais lançadoras, de modo que o orçamento inclui o arco CK → Q/QN e o caminho até D. Usar as células como startpoints evita a referência inválida a Q que havia gerado avisos na primeira execução. O `set_min_delay 0.0 -ignore_clock_latency` evita uma obrigação de hold fundada em uma relação periódica de fase que não existe entre os clocks independentes.

A arquitetura lança o dado um ciclo A antes de REQ, sincroniza o controle por dois FF em B e captura em um estado separado. A referência digital ideal para o intervalo mínimo de estabilização é `T_A + 3*T_B = 110 ns`; o limite físico escolhido, **10 ns**, é conservador em relação a esse intervalo. Essa comparação não transforma os 110 ns em uma garantia analógica. A retenção após a captura depende do handshake, que mantém os dados até o retorno de ACK baixo observado pelo Sender.

O [caminho máximo exportado](evidencias/artefatos/reports/nangate45/handshake_top/base/cdc_bundled_max.rpt) registra chegada de 0,203369 ns, incluindo CK → Q, e slack de +9,765451 ns sob a restrição de 10 ns e o setup da célula de captura. O [relatório mínimo](evidencias/artefatos/reports/nangate45/handshake_top/base/cdc_bundled_min.rpt) também foi preservado. As contagens e os nomes encontrados estão em [cdc_endpoints.json](evidencias/artefatos/reports/nangate45/handshake_top/base/cdc_endpoints.json): oito FF nas quatro cadeias, dois primeiros estágios de controle, quatro pinos de reset externo, 16 lançadores e 256 destinos de armazenamento.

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
| Área das instâncias sem fillers, conforme métrica final ORFS | 5.206,68 µm² |
| Área de macros | 0 µm² |
| Utilização final | 31,5394% |
| Instâncias totais, incluindo fillers | 5.919 |
| Instâncias na categoria `stdcell` | 2.272 |
| Fillers | 3.647 |
| Tapcells | 228 |
| Células sequenciais | 587 |
| Buffers classificados como clock buffers | 147 |
| Buffers classificados como reparo de temporização | 88 |

O DEF usa 2.000 unidades de banco de dados por micrômetro e informa um die de 149,74 × 149,74 µm. A tabela mantém a área arredondada publicada nas métricas. O aumento da utilização final em relação aos 30% iniciais inclui as alterações posteriores de CTS e reparo de temporização. As categorias de recursos têm hierarquia: fillers estão incluídos no total, e os subconjuntos de células não devem ser somados novamente a `stdcell`.

O JSON bruto do ORFS contém chaves duplicadas, incluindo área e contagem de instâncias. O coletor preserva essas ocorrências em [chaves_duplicadas.json](evidencias/chaves_duplicadas.json) e usa a última ocorrência de cada chave na consolidação; isso evita confundir a área preenchida por fillers com a área útil de células adotada na tabela.

## Temporização final

### Métricas globais

| Análise | Pior slack — WS | WNS | TNS |
|---|---:|---:|---:|
| Setup | +9,76545 ns | 0 ns | 0 ns |
| Hold (mínimo global, ver nota) | +0,030117 ns | 0 ns | 0 ns |

**Nota sobre o "hold" global.** O pior slack mínimo global (+0,030117 ns nas métricas do ORFS) é agora um **hold normal de dado** do grupo `CLK_A`: o caminho `u_reset_a.reset_ff1` → `u_reset_a.reset_ff2` ([timing_CLK_A_min.rpt](evidencias/artefatos/reports/nangate45/handshake_top/base/timing_CLK_A_min.rpt)); em `CLK_B` o caminho equivalente tem +0,030303 ns ([timing_CLK_B_min.rpt](evidencias/artefatos/reports/nangate45/handshake_top/base/timing_CLK_B_min.rpt)). O pior **removal** (grupo `asynchronous`) é +0,033840 ns: o primeiro caminho de [cdc_recovery_removal.rpt](evidencias/artefatos/reports/nangate45/handshake_top/base/cdc_recovery_removal.rpt) vai de `u_reset_b.reset_ff2/QN` até o pino `RN` de `u_receiver.output_count[1]` (chegada 0,522916 ns; requerido 0,489076 ns, com removal da biblioteca de 0,309216 ns e incerteza de 0,05 ns), passando por uma cadeia de sete buffers de hold `CLKBUF_X1` (`hold132`, `hold128`, `hold126`, `hold129`, `hold125`, `hold130`, `hold127`) e um `BUF_X1` de posicionamento. Os dez primeiros removals do relatório têm slack de 0,033840 a 0,036336 ns. Essa folga vem da margem explícita `HOLD_SLACK_MARGIN = 0.02` (20 ps), que faz o reparo de hold do CTS mirar 20 ps acima de zero; o reparo inseriu 15 buffers de hold no CTS e nenhum no roteamento global ([4_1_cts.log](evidencias/artefatos/logs/nangate45/handshake_top/base/4_1_cts.log), mensagem `RSZ-0032`). Na execução anterior, sem margem, o pior slack global era um removal de +0,00212452 ns (`u_reset_a.reset_ff2` → `u_sender.DATA_LINK[14]/RN`). A verificação continua feita apenas no corner típico. O pior hold do dado do barramento (`path delay`, `set_min_delay 0`) é +0,174807 ns, em [cdc_bundled_min.rpt](evidencias/artefatos/reports/nangate45/handshake_top/base/cdc_bundled_min.rpt).

WNS é `min(0, WS)`: um pior slack positivo não é chamado de WNS positivo. O resumo global considera os grupos analisados pelo ORFS, incluindo restrições `path delay` do barramento e verificações assíncronas de reset. Por isso o pior slack global não coincide necessariamente com o pior slack de cada grupo de clock.

### Grupos de clock

| Clock | Análise | Pior slack do `.rpt` | WNS | TNS dos endpoints reportados |
|---|---|---:|---:|---:|
| `CLK_A` | Setup | +15,565435 ns | 0 ns | 0 ns |
| `CLK_A` | Hold | +0,030117 ns | 0 ns | 0 ns |
| `CLK_B` | Setup | +23,604488 ns | 0 ns | 0 ns |
| `CLK_B` | Hold | +0,030303 ns | 0 ns | 0 ns |

As fontes são os relatórios [A/setup](evidencias/artefatos/reports/nangate45/handshake_top/base/timing_CLK_A_max.rpt), [A/hold](evidencias/artefatos/reports/nangate45/handshake_top/base/timing_CLK_A_min.rpt), [B/setup](evidencias/artefatos/reports/nangate45/handshake_top/base/timing_CLK_B_max.rpt) e [B/hold](evidencias/artefatos/reports/nangate45/handshake_top/base/timing_CLK_B_min.rpt). O coletor confronta os valores `.rpt` com os JSONs do OpenSTA, convertendo explicitamente os segundos internos do `report_checks -format json` para ns e respeitando o arredondamento impresso.

O TNS por clock foi calculado pela soma dos slacks negativos dos piores caminhos por endpoint reportado: 291 endpoints no grupo A e 312 no grupo B. O limite de 100.000 caminhos não foi atingido. Isso descreve a cobertura dos relatórios exportados e não constitui prova de que todos os endpoints possíveis do circuito estejam restringidos.

O [log de CTS](evidencias/artefatos/logs/nangate45/handshake_top/base/4_1_cts.log) registra a construção de árvores distintas para `CLK_A` e `CLK_B`, inicialmente com 292 e 295 sinks, respectivamente. Foram exportadas as imagens das árvores de [CLK_A](evidencias/artefatos/reports/nangate45/handshake_top/base/cts_default_CLK_A.webp) e [CLK_B](evidencias/artefatos/reports/nangate45/handshake_top/base/cts_default_CLK_B.webp), além das vistas de layout de [CLK_A](evidencias/artefatos/reports/nangate45/handshake_top/base/cts_default_CLK_A_layout.webp) e [CLK_B](evidencias/artefatos/reports/nangate45/handshake_top/base/cts_default_CLK_B_layout.webp).

## Roteamento e potência estimada

O roteamento detalhado terminou com **zero violações DRC reportadas pelo roteador**, zero redes/pinos de antena violados nas métricas coletadas e zero erros/avisos contabilizados na etapa final (`finish`: `finish__flow__warnings__count` = 0 em `6_report.json`; as etapas anteriores têm avisos, descritos na subseção seguinte). As fontes incluem o [relatório DRC](evidencias/artefatos/reports/nangate45/handshake_top/base/5_route_drc.rpt) e o [resumo final bruto](evidencias/artefatos/logs/nangate45/handshake_top/base/6_report.json).

| Parcela de potência estimada | Valor |
|---|---:|
| Interna | 219,193 µW |
| Chaveamento | 57,4027 µW |
| Fuga | 88,9795 µW |
| Total | 365,575 µW |

A potência é a estimativa ORFS/OpenSTA com atividade padrão ou não especificada. **Não houve anotação comprovada de atividade VCD/SAIF** para essa análise. A existência dos VCDs funcionais da Etapa 2 não significa que tenham sido aplicados ao cálculo de potência. As métricas da API estão em W, convertidas para µW na tabela; a unidade nativa de potência da plataforma está documentada separadamente pelo coletor.

### Avisos das etapas anteriores

A contagem zero vale só para o `finish`. Nos logs commitados em `evidencias/artefatos/logs/nangate45/handshake_top/base/` aparecem os avisos abaixo (contagem por `grep` de `[WARNING ...]`):

| Aviso | Log | Qtde | Descrição e por que é benigno |
|---|---|---:|---|
| `RSZ-0104` "Net ... only has one pin" | `5_1_grt.log` | 572 | Redes com um único pino, isto é, saídas sem carga. Pela `6_final.v`, 562 são saídas `QN` de flip-flops (512 `DFF_X1`, 46 `DFFR_X1`, 4 `DFFS_X1`), 8 são saídas `S` de `HA_X1` (meio-somadores dos contadores, com `CO` usado) e 2 são redes de `u_reset_a.reset_ff2` / `u_reset_b.reset_ff2` com nome escapado, que não classifiquei automaticamente. Saídas deixadas pendentes não afetam conectividade nem temporização dos caminhos funcionais; o aviso do próprio resizer pede apenas conferir se a rede é intencionalmente pendente, o que é o caso de QN não usado. |
| `FLW-0010` "more than one clock found. Skipping sdc update" | `5_1_grt.log` (linha 1057) | 1 | O passo só atualiza o SDC quando há um único clock; com `CLK_A` e `CLK_B` ele pula a atualização. Consequência esperada de dois clocks. |
| `GRT-0246` "No diode with LEF class CORE ANTENNACELL found" | `5_1_grt.log`, `5_2_route.log` | 1 + 1 | A plataforma não traz célula de diodo; o reparo de antena por diodo fica indisponível. As métricas coletadas reportam zero redes/pinos de antena violados. |
| `IFP-0028` "Core area ... snapped" | `2_1_floorplan.log` | 1 | A origem do core de 10 µm foi ajustada à grade de sites (10,070 / 11,200 µm). |
| `EST-0027` "no estimated parasitics. Using wire load models" | `2_1_floorplan.log` | 1 | No floorplan ainda não há roteamento; usa-se modelo de carga de fio. A análise final usa o `6_final.spef`. |
| `PDN-1051` "No instances found for grid (CORE_macro_grid_*)" | `2_4_floorplan_pdn.log` | 2 | Grades de PDN para macros; o projeto não tem macros (área de macros 0 µm²). |

### `check_setup` e a porta RESET

Um `check_setup -verbose` do OpenSTA sobre os artefatos finais regenerados (`6_final.odb`, `6_final.sdc`, `6_final.spef`), rodado na mesma imagem de referência fora do fluxo, **não emite aviso**. O `6_final.sdc` atual declara `set_input_delay 0.0000 -clock CLK_A` em `RESET` (linha 54). Isso não cria caminho temporizado a partir da porta: os únicos destinos de `RESET` são os quatro pinos `SN` das cadeias de reset, cobertos por `set_false_path -from RESET`. Na execução anterior (helper SDC antigo), o mesmo `check_setup` acusava `There is 1 input port missing set_input_delay. RESET`.

**Proveniência do SDC.** As evidências atuais foram geradas com o helper SDC entregue (`SinteseFisica/comum/restricoes_cdc.tcl`, sha256 `6c0f523be23329b4cdec1b5b40707bd89b3b40b89484e9a4b3a10316a786d422`) e com `handshake_top.sdc` sha256 `952b7fc8356262d92aae72f1e0e2fb352652af5e9ea6c50c5d1fbf0b3edddf77`, registrados em `evidencias/execucao.json` (campos `inputs_before` e `ambiente.sdc_sha256`). A execução anterior `joao_nangate45_02` usou a versão antiga do helper (sha256 `650bc789…`), que não tinha a linha `set_input_delay -clock CLK_A 0.0 [get_ports RESET]` (linha 192 do helper atual). As exceções de REQ/ACK e de RESET estão em `restricoes_cdc.tcl` (linhas 186-187 e 196).

### Riscos aceitos

- **Removal sem análise de PVT; margem de reparo explícita.** Com `HOLD_SLACK_MARGIN = 0.02`, a menor folga de removal é **+33,8 ps** e o hold global **+30,1 ps**, na imagem de referência (ORFS `f52850725`), só no **corner típico**: não há análise multi-corner. Histórico: a execução anterior, sem margem (OpenROAD `26Q4-518` na VM), fechava o removal com apenas **+2,1 ps** (`reset_ff2` → `u_sender.DATA_LINK[14]/RN`, seis buffers de hold no caminho), e **esse fechamento não se reproduzia com OpenROAD `26Q4-2853`** (`openroad/orfs:latest`): o fluxo completo, sem margem, terminava com hold WS de **−3,1 ps**, TNS de **−9,3 ps** e **7 violações** de removal, todas a partir dos `reset_ff2` (pior em `u_receiver.output_count[4]/RN`). A causa era o reparo de hold com margem 0 sobre parasitas estimados, sem reparo depois do roteamento: a folga final ficava a poucos ps de zero e o sinal dependia da versão. Com a margem de 20 ps, o mesmo config na `openroad/orfs:latest` (`26Q4-2853`) fecha com hold global **+28,3 ps**, removal **+30,6 ps**, TNS 0 e nenhuma violação (21 buffers de hold; área 5.212,00 µm²); essa conferência não é a evidência commitada. Na Sky130HD a reexecução com `26Q4-2853` fecha sem margem (hold WS +0,18 ns).
- **Fios de controle REQ/ACK sem limite de atraso.** O `set_false_path -to` dos pinos D do primeiro FF de REQ e de ACK remove esses dois fios da STA: nem a latência nem o roteamento de `REQ` → `u_req_sync.sync_ff1/D` e `ACK` → `u_ack_sync.sync_ff1/D` têm limite verificado. A ordem dado/REQ não depende desse fio (o dado é limitado a 10 ns, menor que T_A, e REQ é lançado um ciclo de A depois), mas o atraso absoluto desses dois fios fica sem checagem. Isso é um risco aceito. A alternativa é trocar o false path por `set_max_delay -ignore_clock_latency` (até um período do clock de destino); esta alternativa **não foi adotada**: a entrega mantém o false path, e o risco é aceito (a justificativa funcional acima vale: atrasar REQ/ACK só aumenta a margem do bundled-data, e o handshake é de quatro fases).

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

O ORFS resolve as dependências até `finish`. Os alvos também podem ser chamados individualmente, mantendo o mesmo identificador: **`synth` → `floorplan` → `place` → `cts` → `grt` → `route` → `finish`**. `synth` é a síntese necessária à implementação física; não substitui o entregável de síntese lógica independente (`SinteseLogica/`).

O diretório de escrita é `<PHYSICAL_WORK_ROOT>/<RUN_ID>/nangate45`; o padrão é `$HOME/ENGG56_FISICA_JOAO/<RUN_ID>/nangate45`. A raiz pode ser substituída por `PHYSICAL_WORK_ROOT=/outro/caminho` em todos os comandos da mesma execução. O wrapper cria um marcador de hashes das entradas e recusa retomar um resultado sem seu marcador ou com fontes/restrições alterados. Nesse caso use um novo `RUN_ID`. Não existe alvo de limpeza destrutiva no wrapper.

As evidências atuais foram geradas em Docker, na imagem `openroad/orfs:26Q4-174-gf52850725` (ORFS `f52850725`, o da VM), com o próprio `Scripts/executar_fluxo_fisico.py`, que chama `Makefile.physical` etapa a etapa. A raiz do projeto é montada somente leitura em `/work`; `/out` é um diretório de saída no host:

```bash
docker run --rm -u "$(id -u):$(id -g)" -e HOME=/tmp -e ORFS_HOME=/OpenROAD-flow-scripts \
  -v "<raiz_do_projeto>:/work:ro" -v "<saida>:/out" -w /work openroad/orfs:26Q4-174-gf52850725 \
  python3 Scripts/executar_fluxo_fisico.py --project-dir /work --platform nangate45 \
    --run-id ref_nangate45_m20 --work-root /out --jobs 4
python3 -I Scripts/coletar_resultados_fisicos.py --work-home <saida>/ref_nangate45_m20/nangate45 \
  --platform nangate45 --output-dir SinteseFisica/nangate45/evidencias
```

Os sete comandos `make -f Makefile.physical <etapa> PLATAFORMA=nangate45 RUN_ID=ref_nangate45_m20 PHYSICAL_WORK_ROOT=/out NUM_CORES=4`, seus horários e códigos de saída estão em `execucao.json`. Nos JSONs de evidência, caminhos do host foram trocados por `<raiz_do_projeto>`; `/work`, `/out` e `/OpenROAD-flow-scripts` são caminhos do contêiner. O fluxo completo levou cerca de 1 minuto.

O alvo usa `gui_final` do ORFS para carregar tecnologia e banco de dados. Para visualizar uma nova execução, substitua o identificador pelo usado no seu comando `finish`.

## Dificuldades encontradas e correções

| Ocorrência real | Tratamento adotado na execução de referência |
|---|---|
| A execução `joao_nangate45_01` chegou a `finish`, mas reportou avisos de startpoint ao usar pinos Q em `set_max_delay` | A execução `02` usa as 16 células sequenciais lançadoras como startpoints legais e inclui CK → Q/QN no orçamento, mantendo o limite de 10 ns. O relatório exportado mostra o caminho efetivamente analisado. |
| Variáveis do SDC podiam ficar em escopo local durante o carregamento pelo hook | As configurações passaram a usar o namespace global `::`, e os procedimentos do helper são explicitamente `::pcid_cdc::...`, evitando que defaults substituam os parâmetros da plataforma. |
| A carga inicial assumia incorretamente a unidade pF | A unidade Nangate45 foi conferida como 1 fF; o SDC final usa `10.0` para a hipótese de 10 fF por saída. |
| Relatórios JSON apresentavam duplicações de chaves e unidades de slack diferentes entre métricas e `report_checks` | A coleta registra as duplicações, consolida a última ocorrência e converte os slacks internos para ns, com confronto de precisão contra os `.rpt`. |
| Com margem de reparo de hold 0 (padrão do ORFS), o removal do reset fechava com +2,1 ps na VM e violava (−3,1 ps, 7 violações) com OpenROAD `26Q4-2853` | `HOLD_SLACK_MARGIN = 0.02` no `config.mk` e evidências regeneradas na imagem de referência (`ref_nangate45_m20`): removal +33,8 ps; com `26Q4-2853`, +30,6 ps. |

Os resultados da primeira execução não são usados nas tabelas finais. A correção das restrições e da carga foi seguida por nova execução completa, preservando os registros anteriores. [preservacao_exemplo.json](evidencias/preservacao_exemplo.json) confirma que os oito arquivos de referência do exemplo do professor permaneceram preservados (registro feito na VM, na execução `joao_nangate45_02`, e mantido; a regeneração em Docker não usa o exemplo do professor).

## Limites da análise

**Barramento bundled-data: o que a STA garante e o que não garante.** O `set_min_delay 0.0` do barramento `DATA_LINK` → `storage` é trivialmente satisfeito: o menor atraso físico é o CK → Q mais o MUX (chegada de 0,179043 ns em [cdc_bundled_min.rpt](evidencias/artefatos/reports/nangate45/handshake_top/base/cdc_bundled_min.rpt)), sempre maior que 0, com pior slack de +0,174807 ns. Ele não verifica a retenção do dado no destino. A STA limita apenas o **atraso absoluto máximo** do dado (`set_max_delay 10`). A ordem dado/REQ não é verificada pela STA, porque o caminho de REQ ao primeiro FF está em `set_false_path`. A retenção do dado e a captura correta vêm do **protocolo** (o dado é carregado um ciclo de A antes de REQ e mantido até ACK baixo) e do argumento dos 110 ns (`T_A + 3*T_B`, com períodos nominais), que nenhuma ferramenta de STA prova; ele se apoia no RTL e na simulação funcional. A metastabilidade também fica fora da STA. Essa é a limitação da STA em CDC que o relatório técnico deve registrar.

**Contagem de sequenciais (587 vs. 583).** As 587 células sequenciais da tabela (69 `DFFR_X1` + 6 `DFFS_X1` + 512 `DFF_X1` na `6_final.v`) diferem dos 583 bits de uma checagem preliminar sem o passo `fsm`. As duas FSMs (`u_sender.state` e `u_receiver.state`) são enums de 3 bits no RTL; na netlist do ORFS ficaram com 5 FFs cada (`state[0,1,2,3,5]`, com `state[0]` em `DFFS_X1`), o que corresponde a uma recodificação one-hot de 6 bits (6 estados) com um bit removido (o índice 4 não existe na netlist; o bit removido é, por hipótese, o do estado terminal DONE, `S_DONE`/`R_DONE` = 3'd5 no RTL, sem confirmação em log). Cada FSM passa de 3 para 5 FFs (+2), e as duas somam +4: 583 sem o passo `fsm`, 587 com ele. A análise está em [SinteseLogica/README.md](../../SinteseLogica/README.md), seção "Máquinas de estados", que ressalva que o log do ORFS não traz o `fsm_info`; por isso a identidade exata do bit eliminado é inferida, não lida de um log.

Os slacks e a potência correspondem às restrições declaradas, à biblioteca típica e à extração/modelos disponíveis nesse fluxo. Não foram executadas varreduras de corners slow/fast, análise estatística de variações, Monte Carlo, cálculo de MTBF ou simulação analógica de resolução de metastabilidade. As margens de hold (+30,1 ps) e de removal (+33,8 ps), obtidas com a margem de reparo de 20 ps, merecem atenção em uma análise posterior de variações; o valor positivo neste corner não garante robustez em outros cenários.

As duas cadeias de controle e as duas de reset foram encontradas fisicamente com dois FF e fanout funcional exclusivo do primeiro para o segundo estágio. As restrições específicas do barramento e as verificações de recovery/removal ficaram representadas nos relatórios. Isso não equivale a signoff CDC: continuam necessárias a interpretação do protocolo bundled-data, a retenção dos dados e a análise das hipóteses de estabilidade física. Os clocks declarados separadamente e os números de STA não estabelecem uma relação analógica de fase entre eles.

DRC zero do roteador e GDS gerado não substituem verificações completas de foundry. Mesmo uma equivalência lógica aprovada não substituiria essas verificações físicas. **Não é alegada execução de signoff DRC, LVS do GDS, signoff multi-corner ou certificação para fabricação.** A comparação com a segunda tecnologia e a consolidação do relatório geral pertencem aos entregáveis posteriores, fora deste README de Nangate45.
