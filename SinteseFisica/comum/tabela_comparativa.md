# Comparação física: Nangate45 × Sky130HD (execuções `ref_nangate45_m20` e `ref_sky130hd`)

Todos os números abaixo foram lidos dos artefatos commitados de cada plataforma, regenerados em 13/12/2026 na imagem Docker `openroad/orfs:26Q4-174-gf52850725` (ORFS `f52850725`, o da VM) com o SDC atual (helper sha256 `6c0f523b…`). A coluna **Fonte** usa estas abreviações:

- `JSON-N` / `JSON-S`: `6_report.json` ([Nangate45](../nangate45/evidencias/artefatos/logs/nangate45/handshake_top/base/6_report.json), [Sky130HD](../sky130hd/evidencias/artefatos/logs/sky130hd/handshake_top/base/6_report.json)), chaves `finish__*`.
- `FIN-N` / `FIN-S`: `6_finish.rpt` ([N](../nangate45/evidencias/artefatos/reports/nangate45/handshake_top/base/6_finish.rpt), [S](../sky130hd/evidencias/artefatos/reports/sky130hd/handshake_top/base/6_finish.rpt)).
- `RPT-N` / `RPT-S`: os `timing_CLK_{A,B}_{max,min}.rpt`, `cdc_bundled_{max,min}.rpt` e `cdc_recovery_removal.{rpt,json}` do mesmo diretório `reports/<plataforma>/handshake_top/base/`.
- `ROT-N` / `ROT-S`: `5_2_route.json` do diretório `logs/<plataforma>/handshake_top/base/`.
- `SYN-N` / `SYN-S`: `synth_stat.txt` do diretório `reports/<plataforma>/handshake_top/base/`.

Condições distintas por plataforma: Nangate45 usa a Liberty típica (1,1 V) e Sky130HD usa `tt_025C_1v80` (1,8 V). Mesmos períodos (20/30 ns), mesmo SDC genérico, mesmo helper CDC, mesmo `config.mk` exceto `PLATFORM` e a margem de reparo de hold (`diff` dos dois `config.mk`: a linha de comentário, `PLATFORM` e o bloco `HOLD_SLACK_MARGIN = 0.02`, só na Nangate45). Na Sky130HD essa margem seria neutra: o fluxo não encontra violação de hold a reparar (`RSZ-0033`), e um teste com 20 ps deu resultado idêntico. Portanto, as diferenças abaixo vêm da biblioteca e do processo, não de restrições distintas.

## Tabela completa

| Grandeza | Nangate45 | Sky130HD | Razão S/N | Fonte |
|---|---:|---:|---:|---|
| Período `CLK_A` / `CLK_B` | 20 / 30 ns | 20 / 30 ns | 1 | `config.mk`/SDC |
| Carga por saída | 10 fF | 10 fF (0,01 pF) | 1 | SDC de cada plataforma |
| Área de células (sem fillers) | 5.206,68 µm² | 26.635,5 µm² | 5,116 | JSON-N/S `finish__design__instance__area` |
| Área do die | 22.422,1 µm² | 87.273 µm² | 3,892 | JSON `finish__design__die__area` |
| Área do core | 16.508,5 µm² | 74.821,8 µm² | 4,532 | JSON `finish__design__core__area` |
| Utilização final | 31,5394% | 35,5987% | 1,129 | JSON `finish__design__instance__utilization` |
| Instâncias `stdcell` | 2.272 | 2.263 | 0,996 | JSON `finish__design__instance__count__stdcell` |
| Células sequenciais (nº) | 587 | 587 | 1 | JSON `...count__class:sequential_cell` |
| Fillers (nº / área) | 3.647 / 11.301,8 µm² | 6.891 / 48.186,2 µm² | 1,89 / 4,264 | JSON `...class:fill_cell` |
| Tapcells (nº / área) | 228 / 60,648 µm² | 969 / 1.212,41 µm² | 4,25 / 19,99 | JSON `...class:tap_cell` |
| Setup WS global | +9,76545 ns | +9,09761 ns | 0,932 | JSON `finish__timing__setup__ws` |
| Setup TNS | 0 | 0 | | JSON `finish__timing__setup__tns` |
| Hold WS global (valor do JSON) | +0,030117 ns | +0,291277 ns | | JSON `finish__timing__hold__ws` |
| Hold TNS | 0 | 0 | | JSON `finish__timing__hold__tns` |
| Setup `CLK_A` | +15,565435 ns | +13,863585 ns | | `timing_CLK_A_max.rpt` |
| Setup `CLK_B` | +23,604488 ns | +22,265963 ns | | `timing_CLK_B_max.rpt` |
| Setup bundled-data (grupo `path delay`) | +9,765451 ns | +9,097607 ns | | `cdc_bundled_max.rpt` |
| Hold de dados `CLK_A` | +0,030117 ns | +0,306879 ns | | `timing_CLK_A_min.rpt` |
| Hold de dados `CLK_B` | +0,030303 ns | +0,291277 ns | | `timing_CLK_B_min.rpt` |
| Hold bundled-data (`path delay`) | +0,174807 ns | +0,769938 ns | | `cdc_bundled_min.rpt` |
| Removal (reset assíncrono), pior | +0,033840 ns (com `HOLD_SLACK_MARGIN` de 20 ps; só no corner típico; com o mesmo config em OpenROAD 26Q4-2853: +0,0306 ns, sem violações. Sem a margem era +0,002125 ns na VM e −0,0031 ns / TNS −0,00927 ns / 7 violações em 26Q4-2853) | +0,342 ns (reprodução 2853 também fecha, hold WS +0,18 ns) | | `cdc_recovery_removal.json`: 142 checks, 71 removal (`path_type` `min`) e 71 recovery (`max`); pior = menor `slack` entre os removal (N: 3,384e-11 s, S: 3,423e-10 s) |
| Recovery (reset assíncrono), pior | +19,59 ns | +19,07 ns | | `cdc_recovery_removal.json`: menor `slack` entre os 71 checks recovery (`max`): 1,959e-08 s (N) e 1,907e-08 s (S); `6_finish.rpt` |
| Skew de clock (setup / hold) | 0,103604 / 0,0533656 ns | 0,117382 / 0,0700642 ns | | JSON `finish__clock__skew__*` |
| fmax reportada `CLK_A` / `CLK_B` | 225,501 / 156,360 MHz | 162,962 / 129,299 MHz | | JSON `finish__timing__fmax__clock:*` (métrica do ORFS; não substitui uma análise de caminho crítico) |
| Violações de slew/cap/fanout | 0 / 0 / 0 | 0 / 0 / 0 | | JSON `finish__timing__drv__*` |
| Potência total (estimativa, atividade padrão) | 0,365575 mW (reproduções: 0,367 e 0,369 mW) | **2,23 a 2,56 mW**: 2,55776 mW no fluxo (JSON `finish__power__total`); 2,26 mW na reprodução independente (com aviso STA-2402); 2,2275 mW na reexecução completa com OpenROAD 26Q4-2853. A estimativa usa atividade padrão, sem VCD/SAIF: a potência é indicativa | **6,1 a 7,0** (incerteza: a Sky130HD não é reproduzível; ver README da Sky130HD, seção "Atividade e método") | JSON `finish__power__total`; reproduções descritas no README Sky130HD |
| Potência interna / chaveamento / fuga (leitura do fluxo) | 0,219193 / 0,0574027 / 0,0889795 mW | 1,89491 / 0,662843 / 0,00000852336 mW | | JSON `finish__power__*__total` |
| DRC do roteador detalhado | 0 (iterações 229, 19, 5, 0) | 0 (iterações 967, 278, 231, 8, 0) | | ROT `detailedroute__route__drc_errors*`; `5_route_drc.rpt` vazio em ambos |
| Antenas (redes / pinos violados; diodos) | 0 / 0; 0 | 0 / 0; 0 | | ROT `detailedroute__antenna*` |
| Comprimento de fio roteado | 27.151 | 57.460 | 2,116 | ROT `detailedroute__route__wirelength` (unidade do ORFS) |
| Avisos / erros do fluxo | 0 / 0 | 0 / 0 | | JSON `finish__flow__{warnings,errors}__count` |

### Sobre o hold da Nangate45 (+0,030 ns)

O valor +0,030117 ns de `finish__timing__hold__ws` é, nas evidências atuais, um **hold de dado** em `CLK_A` (`u_reset_a.reset_ff1 → u_reset_a.reset_ff2`, `timing_CLK_A_min.rpt`); em `CLK_B` o pior hold de dado é +0,030303 ns. O pior removal (grupo `asynchronous`) é +0,033840 ns, `u_reset_b.reset_ff2 → u_receiver.output_count[1]/RN` em `cdc_recovery_removal.rpt` (removal da biblioteca 0,309216 ns), com uma cadeia de sete buffers de hold `CLKBUF_X1` no caminho. Essas folgas de ~30 ps resultam de `HOLD_SLACK_MARGIN = 0.02`: o `repair_timing` do CTS insere buffers até a folga estimada passar de 20 ps (15 buffers de hold). Sem essa margem, na execução anterior, o pior valor do JSON era um removal de +0,00212452 ns (`u_reset_a.reset_ff2 → u_sender.DATA_LINK[14]/RN`), resultado frágil que mudava de sinal com OpenROAD 26Q4-2853. No bundled-data, +0,174807 ns. Em Sky130HD o pior valor do JSON (+0,291277 ns) é um hold de dado em `CLK_B`; o removal pior é +0,342 ns. Nas duas plataformas o hold WS do JSON agora mede hold de dado, mas com bibliotecas e reparos diferentes.

## Razão de área de 5,116×: decomposição

Área de células (sem fillers) por classe ORFS, de `finish__design__instance__area__class:*` nos dois JSON (a soma das classes reproduz `finish__design__instance__area`: 5.206,68 e 26.635,6 µm²):

| Classe | Nangate45 (µm²) | % | Sky130HD (µm²) | % | Razão S/N | Parcela da diferença de 21.428,9 µm² |
|---|---:|---:|---:|---:|---:|---:|
| Sequenciais (587 em ambas) | 2.714,26 | 52,1% | 17.261,6 | 64,8% | 6,36 | 14.547,3 µm² (67,9%) |
| Combinacionais multi-entrada | 2.147,15 | 41,2% | 5.261,3 | 19,8% | 2,45 | 3.114,2 µm² (14,5%) |
| Buffers de clock | 170,772 | 3,3% | 1.664,1 | 6,2% | 9,74 | 1.493,3 µm² (7,0%) |
| Buffers de reparo de timing | 89,11 | 1,7% | 720,691 | 2,7% | 8,09 | 631,6 µm² (2,9%) |
| Tapcells | 60,648 | 1,2% | 1.212,41 | 4,6% | 19,99 | 1.151,8 µm² (5,4%) |
| Inversores de clock | 11,97 | 0,2% | 477,958 | 1,8% | 39,93 | 466,0 µm² (2,2%) |
| Inversores | 12,768 | 0,2% | 37,536 | 0,1% | 2,94 | 24,8 µm² (0,1%) |

Leitura:

1. **O número de células é o mesmo; o que muda é a área média por célula.** Área por `stdcell`: 5.206,68 / 2.272 = 2,292 µm² (Nangate45) contra 26.635,5 / 2.263 = 11,770 µm² (Sky130HD), razão 5,136. A razão de áreas (5,116) é essa razão por célula multiplicada por 0,996 (razão de contagens).
2. **Os sequenciais respondem por 67,9% da diferença.** Há 587 em ambas, mas 4,62 µm² por célula na Nangate45 contra 29,41 µm² na Sky130HD (6,36×). Em `synth_stat.txt`, o banco 2×16×16 = 512 bits aparece como `512 DFF_X1` (2,32E+03 µm² no total, ≈4,52 µm² cada) em SYN-N e como `512 sky130_fd_sc_hd__edfxtp_1` (1,54E+04 µm², ≈30,0 µm² cada) em SYN-S; os 69 `DFFR_X1` + 6 `DFFS_X1` da Nangate45 correspondem a `69 dfrtp_1` + `6 dfstp_2` da Sky130HD. Sequenciais são 53,75% da área sintetizada na Nangate45 (2.714,264 de 5.049,744 µm²) e 75,84% na Sky130HD (17.259,05 de 22.756,83 µm²) segundo as linhas "of which used for sequential elements" dos dois `synth_stat.txt`.
3. **Mapeamento do enable do banco.** Em SYN-N há `1005 MUX2_X1` + `44 MUX2_X2` (1.871,31 + 105,336 µm²) e nenhuma célula com enable embutido; em SYN-S há `512 edfxtp_1` (flip-flop com enable embutido, cuja área maior inclui o mux) e `128 mux4_2` (2,88E+03 µm² no total, ≈22,5 µm² cada). A combinação "DFF_X1 mais MUX2_X1" na Nangate45 tem ≈4,52 + 1,86 = 6,38 µm², contra ≈30,03 µm² do `edfxtp_1`, razão ≈4,7. Que os MUX2 da Nangate45 implementem o enable do banco e os de leitura é uma inferência a partir das contagens (não há anotação de função na estatística); a razão do bloco como um todo fica entre 4,7× (enable) e 6,36× (todos os sequenciais).
4. **Combinacional cresce menos (2,45×) e sequencial mais (6,36×) em boa parte por diferença de mapeamento**, não por tamanho da lógica: na Nangate45 o enable e a leitura do banco aparecem como `1005 MUX2_X1` + `44 MUX2_X2` (contados como combinacionais) com `DFF_X1` simples, enquanto na Sky130HD o enable vem embutido em `512 edfxtp_1` (contado como sequencial) e a leitura usa `128 mux4_2`. Parte do que é "combinacional" na Nangate45 foi absorvida pelos sequenciais na Sky130HD, o que reduz a razão combinacional e eleva a sequencial. (A atribuição dos MUX2 ao enable é a inferência do item 3.)
5. **Clock e taps crescem mais (10–40×)** porque a Sky130HD usa `clkbuf_16` na raiz (ver caminhos de clock em `cdc_*.json`) e tem tapcells de 1,25 µm² cada contra 0,266 µm² cada na Nangate45 (1.212,41 / 969; 60,648 / 228), com mais tapcells (969 contra 228) por causa do core maior. Juntos, buffers/inversores de clock, reparo e taps somam 3.742,7 µm², 17,5% da diferença.
6. **Por que core (4,53×) e die (3,89×) crescem menos que as células (5,116×).** O core é dimensionado no floorplan a partir da área sintetizada com a meta de 30% (igual nos dois `config.mk`); a razão das áreas de instâncias no floorplan é 22.760,6 / 5.050,28 = 4,507, próxima da razão do core. O die cresce menos porque a margem de 10 µm é fixa. Depois do floorplan, a Sky130HD cresceu mais com CTS e reparo, e por isso a utilização final subiu de 30,4% para 35,6% (Nangate45: 30,6% para 31,5%; `floorplan__design__instance__utilization` e `cts__design__instance__utilization`). A Sky130HD gastou 17,0% de área a mais que o floorplan para CTS e reparo (22.760,6 → 26.635,5 µm²) contra 3,1% na Nangate45 (5.050,28 → 5.206,68 µm²), valores de `floorplan__design__instance__area` e `cts__design__instance__area` em `2_1_floorplan.json` e `4_1_cts.json`.

Isto responde "por que 5,116×" com dados; não é uma explicação por razão de nó tecnológico, e a atribuição de causa ao processo (células Sky130 maiores) é consistente com as áreas por célula acima, mas não foi verificada com os LEF/Liberty fora dos artefatos.

## Potência: como ler 0,366 mW × 2,558 mW

Os valores da tabela vêm de `report_power` dentro do fluxo ORFS (`6_finish.rpt`), com a atividade padrão do OpenSTA (valor do fluxo), sem VCD/SAIF e sem `set_power_activity` explícito no repositório (nenhum `config.mk`, SDC ou `.tcl` de `SinteseFisica/` define atividade). Por grupo (de FIN-N e FIN-S): sequencial 0,212 / 1,14 mW, combinacional 0,0421 / 0,408 mW, clock 0,111 / 1,01 mW. A razão (7,0× pelo fluxo; 6,2× com a reprodução de 2,26 mW da Sky130HD, que não coincide com o fluxo, ver README) reflete biblioteca (1,1 V contra 1,8 V, capacitâncias maiores), não o desenho. A potência Sky130HD está detalhada, com a reprodução independente, em [`../sky130hd/README.md`](../sky130hd/README.md) (seção "Roteamento e potência estimada").

## Limites

Esta comparação não normaliza processos nem corners; não há signoff de foundry, LVS ou simulação pós-layout. DRC "zero" é do roteador (`5_2_route.json`).
