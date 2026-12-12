# Resultados reais da verificação funcional — etapa 2

Este documento preserva a referência histórica de 08/12. A ampliação posterior tem **120 execuções PASS e 654.596 checagens**, documentadas separadamente em [VERIFICACAO_FUNCIONAL.md](VERIFICACAO_FUNCIONAL.md) e na [matriz consolidada](Verificacao/unit_20261210_01/MATRIZ_TESTES.md). Nenhum resultado antigo foi sobrescrito. Com o reforço de `backpressure_stability` (12/12/2026), a reexecução `unit_20261212_m6` tem 120 PASS e 660.752 checagens.

**Regressão final: 60 execuções aprovadas, zero reprovadas e zero ignoradas.** O Icarus Verilog 12.0 compilou a versão final sem avisos. São 18 cenários distintos, duas combinações extras de clock/fase e três seeds (1, 7 e 42).

Execução UTC: 2026-12-08T22:01:00.443960+00:00 a 2026-12-08T22:01:11.421183+00:00. Diretório: `Simulacao/etapa2_reg_02`, executado pelo Guest Control na VM ASIC_ETAPA1, no compartilhamento `/media/sf_TrabalhoFinal` que corresponde a `D:\PCID\TRABALHO_FINAL`.

O teste inicial nominal aprovou 1/1; a primeira regressão aprovou 60/60, com aviso de unidade temporal nos módulos RTL. Após explicitar `timescale 1ns/1ps` nos cinco módulos, a regressão final aprovou novamente 60/60. O histórico preserva **121 execuções funcionais aprovadas ao todo**; somente as 60 da regressão final correspondem ao hash final entregue. As tentativas de ferramenta GTKWave abaixo não são falhas funcionais do circuito.

## Evidências e propriedades conferidas

- Scoreboard compara palavras realmente aceitas em IN_VALID&&IN_READY, capturadas no Receiver e aceitas em OUT_VALID&&OUT_READY.
- Em cada transação concluída: 16 entradas, 16 capturas, 16 saídas, 16 REQ, 16 ACK e 16 ciclos completos; nenhum 17º evento aceito.
- Monitores de protocolo verificam ordem REQ↑/ACK↑/REQ↓/ACK↓, ausência de REQ antes do bloco completo, carga do dado antes de REQ e estabilidade até o Sender observar ACK sincronizado baixo.
- Monitores por domínio conferem estados/contadores, armazenamento, propagação nos dois FF de controle/reset, reset assíncrono e liberação desigual; somente FF2 é consumido funcionalmente no RTL.
- Nenhum OUT_VALID antes de RX_DONE, nenhuma conclusão prematura, flags persistentes e dados/OUT_VALID estáveis durante backpressure.
- Timeout global do TB de 2.000.000 ns e timeout do processo pelo runner. Nenhum timeout ocorreu; isso é evidência de progresso nos ambientes exercitados, não prova para todo ambiente arbitrário.

Foram registradas **395.201 verificações procedurais**, 63 transações completas, 12 resets em subfases de handshake e 6 posições de reset durante saída. Houve 928 observações de backpressure.

Totais históricos internos dos 60 testes: 1317 entradas, 1113 capturas e 1029 saídas. Esses totais incluem épocas abortadas por reset e por isso diferem entre si. Cada época concluída foi validada separadamente em 16/16/16; as parciais são descartadas pelo reset, conforme a estratégia documentada.

## Resultado por cenário

| CASE | Execuções finais | Resultado |
|---|---:|---|
| `backpressure_stability` | 3 | PASS |
| `capture_16_known` | 3 | PASS |
| `clk_a_faster` | 3 | PASS |
| `clk_b_faster` | 3 | PASS |
| `counter_boundaries` | 3 | PASS |
| `input_valid_gaps` | 3 | PASS |
| `nominal_complete` | 3 | PASS |
| `ordering_random` | 3 | PASS |
| `out_done_sticky` | 3 | PASS |
| `out_ready_long_low` | 3 | PASS |
| `ratio_phase_sweep` | 9 | PASS |
| `reject_extra_words` | 3 | PASS |
| `reset_during_capture` | 3 | PASS |
| `reset_during_handshake` | 3 | PASS |
| `reset_during_output` | 3 | PASS |
| `reset_initial` | 3 | PASS |
| `restart_after_reset` | 3 | PASS |
| `rx_done_sticky` | 3 | PASS |

## Registro por execução

A/B são períodos em ns; φA/φB são deslocamentos iniciais em ns. Há mudanças de fase adicionais nos testes que pausam CLK_B para a liberação desigual de reset.

| Execução | Seed | A/B | φA/φB | Transações completas | Verificações | Resultado |
|---|---:|---|---|---:|---:|---|
| 01 `reset_initial` | 1 | 20/30 | 0/7 | 1 | 4927 | [PASS](../Simulacao/etapa2_reg_02/001_reset_initial_s1_a20_b30_p0_7/resultado.json) |
| 02 `capture_16_known` | 1 | 20/30 | 0/7 | 1 | 4865 | [PASS](../Simulacao/etapa2_reg_02/002_capture_16_known_s1_a20_b30_p0_7/resultado.json) |
| 03 `nominal_complete` | 1 | 20/30 | 0/7 | 1 | 4865 | [PASS](../Simulacao/etapa2_reg_02/003_nominal_complete_s1_a20_b30_p0_7/resultado.json) |
| 04 `input_valid_gaps` | 1 | 20/30 | 0/7 | 1 | 5016 | [PASS](../Simulacao/etapa2_reg_02/004_input_valid_gaps_s1_a20_b30_p0_7/resultado.json) |
| 05 `out_ready_long_low` | 1 | 20/30 | 0/7 | 1 | 7317 | [PASS](../Simulacao/etapa2_reg_02/005_out_ready_long_low_s1_a20_b30_p0_7/resultado.json) |
| 06 `backpressure_stability` | 1 | 20/30 | 0/7 | 1 | 7317 | [PASS](../Simulacao/etapa2_reg_02/006_backpressure_stability_s1_a20_b30_p0_7/resultado.json) |
| 07 `clk_a_faster` | 1 | 6/38 | 0/7 | 1 | 10525 | [PASS](../Simulacao/etapa2_reg_02/007_clk_a_faster_s1_a6_b38_p0_7/resultado.json) |
| 08 `clk_b_faster` | 1 | 46/6 | 0/1 | 1 | 10086 | [PASS](../Simulacao/etapa2_reg_02/008_clk_b_faster_s1_a46_b6_p0_1/resultado.json) |
| 09 `ratio_phase_sweep` | 1 | 14/22 | 3/5 | 1 | 5132 | [PASS](../Simulacao/etapa2_reg_02/009_ratio_phase_sweep_s1_a14_b22_p3_5/resultado.json) |
| 10 `reset_during_capture` | 1 | 20/30 | 0/7 | 1 | 5246 | [PASS](../Simulacao/etapa2_reg_02/010_reset_during_capture_s1_a20_b30_p0_7/resultado.json) |
| 11 `reset_during_handshake` | 1 | 20/30 | 0/7 | 1 | 6654 | [PASS](../Simulacao/etapa2_reg_02/011_reset_during_handshake_s1_a20_b30_p0_7/resultado.json) |
| 12 `reset_during_output` | 1 | 20/30 | 0/7 | 1 | 12954 | [PASS](../Simulacao/etapa2_reg_02/012_reset_during_output_s1_a20_b30_p0_7/resultado.json) |
| 13 `counter_boundaries` | 1 | 20/30 | 0/7 | 1 | 4865 | [PASS](../Simulacao/etapa2_reg_02/013_counter_boundaries_s1_a20_b30_p0_7/resultado.json) |
| 14 `rx_done_sticky` | 1 | 20/30 | 0/7 | 1 | 7317 | [PASS](../Simulacao/etapa2_reg_02/014_rx_done_sticky_s1_a20_b30_p0_7/resultado.json) |
| 15 `out_done_sticky` | 1 | 20/30 | 0/7 | 1 | 4865 | [PASS](../Simulacao/etapa2_reg_02/015_out_done_sticky_s1_a20_b30_p0_7/resultado.json) |
| 16 `reject_extra_words` | 1 | 20/30 | 0/7 | 1 | 4865 | [PASS](../Simulacao/etapa2_reg_02/016_reject_extra_words_s1_a20_b30_p0_7/resultado.json) |
| 17 `ordering_random` | 1 | 18/28 | 1/8 | 1 | 5535 | [PASS](../Simulacao/etapa2_reg_02/017_ordering_random_s1_a18_b28_p1_8/resultado.json) |
| 18 `restart_after_reset` | 1 | 20/30 | 0/7 | 2 | 9891 | [PASS](../Simulacao/etapa2_reg_02/018_restart_after_reset_s1_a20_b30_p0_7/resultado.json) |
| 19 `ratio_phase_sweep` | 1 | 22/14 | 5/1 | 1 | 4902 | [PASS](../Simulacao/etapa2_reg_02/019_ratio_phase_sweep_s1_a22_b14_p5_1/resultado.json) |
| 20 `ratio_phase_sweep` | 1 | 20/30 | 0/0 | 1 | 4893 | [PASS](../Simulacao/etapa2_reg_02/020_ratio_phase_sweep_s1_a20_b30_p0_0/resultado.json) |
| 21 `reset_initial` | 7 | 20/30 | 0/7 | 1 | 4927 | [PASS](../Simulacao/etapa2_reg_02/021_reset_initial_s7_a20_b30_p0_7/resultado.json) |
| 22 `capture_16_known` | 7 | 20/30 | 0/7 | 1 | 4865 | [PASS](../Simulacao/etapa2_reg_02/022_capture_16_known_s7_a20_b30_p0_7/resultado.json) |
| 23 `nominal_complete` | 7 | 20/30 | 0/7 | 1 | 4865 | [PASS](../Simulacao/etapa2_reg_02/023_nominal_complete_s7_a20_b30_p0_7/resultado.json) |
| 24 `input_valid_gaps` | 7 | 20/30 | 0/7 | 1 | 4903 | [PASS](../Simulacao/etapa2_reg_02/024_input_valid_gaps_s7_a20_b30_p0_7/resultado.json) |
| 25 `out_ready_long_low` | 7 | 20/30 | 0/7 | 1 | 7317 | [PASS](../Simulacao/etapa2_reg_02/025_out_ready_long_low_s7_a20_b30_p0_7/resultado.json) |
| 26 `backpressure_stability` | 7 | 20/30 | 0/7 | 1 | 7317 | [PASS](../Simulacao/etapa2_reg_02/026_backpressure_stability_s7_a20_b30_p0_7/resultado.json) |
| 27 `clk_a_faster` | 7 | 6/38 | 0/7 | 1 | 10525 | [PASS](../Simulacao/etapa2_reg_02/027_clk_a_faster_s7_a6_b38_p0_7/resultado.json) |
| 28 `clk_b_faster` | 7 | 46/6 | 0/1 | 1 | 10086 | [PASS](../Simulacao/etapa2_reg_02/028_clk_b_faster_s7_a46_b6_p0_1/resultado.json) |
| 29 `ratio_phase_sweep` | 7 | 14/22 | 3/5 | 1 | 5132 | [PASS](../Simulacao/etapa2_reg_02/029_ratio_phase_sweep_s7_a14_b22_p3_5/resultado.json) |
| 30 `reset_during_capture` | 7 | 20/30 | 0/7 | 1 | 5095 | [PASS](../Simulacao/etapa2_reg_02/030_reset_during_capture_s7_a20_b30_p0_7/resultado.json) |
| 31 `reset_during_handshake` | 7 | 20/30 | 0/7 | 1 | 6615 | [PASS](../Simulacao/etapa2_reg_02/031_reset_during_handshake_s7_a20_b30_p0_7/resultado.json) |
| 32 `reset_during_output` | 7 | 20/30 | 0/7 | 1 | 13030 | [PASS](../Simulacao/etapa2_reg_02/032_reset_during_output_s7_a20_b30_p0_7/resultado.json) |
| 33 `counter_boundaries` | 7 | 20/30 | 0/7 | 1 | 4865 | [PASS](../Simulacao/etapa2_reg_02/033_counter_boundaries_s7_a20_b30_p0_7/resultado.json) |
| 34 `rx_done_sticky` | 7 | 20/30 | 0/7 | 1 | 7317 | [PASS](../Simulacao/etapa2_reg_02/034_rx_done_sticky_s7_a20_b30_p0_7/resultado.json) |
| 35 `out_done_sticky` | 7 | 20/30 | 0/7 | 1 | 4865 | [PASS](../Simulacao/etapa2_reg_02/035_out_done_sticky_s7_a20_b30_p0_7/resultado.json) |
| 36 `reject_extra_words` | 7 | 20/30 | 0/7 | 1 | 4865 | [PASS](../Simulacao/etapa2_reg_02/036_reject_extra_words_s7_a20_b30_p0_7/resultado.json) |
| 37 `ordering_random` | 7 | 18/28 | 1/8 | 1 | 5372 | [PASS](../Simulacao/etapa2_reg_02/037_ordering_random_s7_a18_b28_p1_8/resultado.json) |
| 38 `restart_after_reset` | 7 | 20/30 | 0/7 | 2 | 9814 | [PASS](../Simulacao/etapa2_reg_02/038_restart_after_reset_s7_a20_b30_p0_7/resultado.json) |
| 39 `ratio_phase_sweep` | 7 | 22/14 | 5/1 | 1 | 4902 | [PASS](../Simulacao/etapa2_reg_02/039_ratio_phase_sweep_s7_a22_b14_p5_1/resultado.json) |
| 40 `ratio_phase_sweep` | 7 | 20/30 | 0/0 | 1 | 4893 | [PASS](../Simulacao/etapa2_reg_02/040_ratio_phase_sweep_s7_a20_b30_p0_0/resultado.json) |
| 41 `reset_initial` | 42 | 20/30 | 0/7 | 1 | 4927 | [PASS](../Simulacao/etapa2_reg_02/041_reset_initial_s42_a20_b30_p0_7/resultado.json) |
| 42 `capture_16_known` | 42 | 20/30 | 0/7 | 1 | 4865 | [PASS](../Simulacao/etapa2_reg_02/042_capture_16_known_s42_a20_b30_p0_7/resultado.json) |
| 43 `nominal_complete` | 42 | 20/30 | 0/7 | 1 | 4865 | [PASS](../Simulacao/etapa2_reg_02/043_nominal_complete_s42_a20_b30_p0_7/resultado.json) |
| 44 `input_valid_gaps` | 42 | 20/30 | 0/7 | 1 | 4941 | [PASS](../Simulacao/etapa2_reg_02/044_input_valid_gaps_s42_a20_b30_p0_7/resultado.json) |
| 45 `out_ready_long_low` | 42 | 20/30 | 0/7 | 1 | 7317 | [PASS](../Simulacao/etapa2_reg_02/045_out_ready_long_low_s42_a20_b30_p0_7/resultado.json) |
| 46 `backpressure_stability` | 42 | 20/30 | 0/7 | 1 | 7317 | [PASS](../Simulacao/etapa2_reg_02/046_backpressure_stability_s42_a20_b30_p0_7/resultado.json) |
| 47 `clk_a_faster` | 42 | 6/38 | 0/7 | 1 | 10525 | [PASS](../Simulacao/etapa2_reg_02/047_clk_a_faster_s42_a6_b38_p0_7/resultado.json) |
| 48 `clk_b_faster` | 42 | 46/6 | 0/1 | 1 | 10086 | [PASS](../Simulacao/etapa2_reg_02/048_clk_b_faster_s42_a46_b6_p0_1/resultado.json) |
| 49 `ratio_phase_sweep` | 42 | 14/22 | 3/5 | 1 | 5132 | [PASS](../Simulacao/etapa2_reg_02/049_ratio_phase_sweep_s42_a14_b22_p3_5/resultado.json) |
| 50 `reset_during_capture` | 42 | 20/30 | 0/7 | 1 | 5132 | [PASS](../Simulacao/etapa2_reg_02/050_reset_during_capture_s42_a20_b30_p0_7/resultado.json) |
| 51 `reset_during_handshake` | 42 | 20/30 | 0/7 | 1 | 6538 | [PASS](../Simulacao/etapa2_reg_02/051_reset_during_handshake_s42_a20_b30_p0_7/resultado.json) |
| 52 `reset_during_output` | 42 | 20/30 | 0/7 | 1 | 12992 | [PASS](../Simulacao/etapa2_reg_02/052_reset_during_output_s42_a20_b30_p0_7/resultado.json) |
| 53 `counter_boundaries` | 42 | 20/30 | 0/7 | 1 | 4865 | [PASS](../Simulacao/etapa2_reg_02/053_counter_boundaries_s42_a20_b30_p0_7/resultado.json) |
| 54 `rx_done_sticky` | 42 | 20/30 | 0/7 | 1 | 7317 | [PASS](../Simulacao/etapa2_reg_02/054_rx_done_sticky_s42_a20_b30_p0_7/resultado.json) |
| 55 `out_done_sticky` | 42 | 20/30 | 0/7 | 1 | 4865 | [PASS](../Simulacao/etapa2_reg_02/055_out_done_sticky_s42_a20_b30_p0_7/resultado.json) |
| 56 `reject_extra_words` | 42 | 20/30 | 0/7 | 1 | 4865 | [PASS](../Simulacao/etapa2_reg_02/056_reject_extra_words_s42_a20_b30_p0_7/resultado.json) |
| 57 `ordering_random` | 42 | 18/28 | 1/8 | 1 | 5361 | [PASS](../Simulacao/etapa2_reg_02/057_ordering_random_s42_a18_b28_p1_8/resultado.json) |
| 58 `restart_after_reset` | 42 | 20/30 | 0/7 | 2 | 9889 | [PASS](../Simulacao/etapa2_reg_02/058_restart_after_reset_s42_a20_b30_p0_7/resultado.json) |
| 59 `ratio_phase_sweep` | 42 | 22/14 | 5/1 | 1 | 4902 | [PASS](../Simulacao/etapa2_reg_02/059_ratio_phase_sweep_s42_a22_b14_p5_1/resultado.json) |
| 60 `ratio_phase_sweep` | 42 | 20/30 | 0/0 | 1 | 4893 | [PASS](../Simulacao/etapa2_reg_02/060_ratio_phase_sweep_s42_a20_b30_p0_0/resultado.json) |

## Formas de onda e GTKWave

Todos os 60 casos finais têm VCD e arquivo `.gtkw` próprio, com referências relativas ao VCD. As 28 referências de sinais de cada configuração foram cruzadas com as declarações do respectivo VCD: nenhuma ausente. A unidade registrada no VCD é 1 ps, coerente com a precisão declarada; os períodos nominais continuam 20 ns/30 ns.

A configuração nominal foi aberta realmente no GTKWave 3.3.116 em compositor Wayland privado: 138 facilidades carregadas, 37 linhas (28 sinais e 9 separadores/grupos), Zoom Full, marcador `PCID_GTKWAVE_OK` e saída normal. Logs: `../LOGS/gtkwave_etapa2_03`. Não se alega inspeção visual humana de cada amostra ou de todos os 60 casos.

Configurações incluem captura, clocks/reset externo/local, REQ/ACK e estágios CDC, dados internos/externos, FSMs e contadores, valid/ready e flags. A documentação README identifica ondas representativas de nominal, gaps, stalls e resets.

Figuras de formas de onda (nominal, handshake, RX_DONE/OUT_DONE, backpressure, reset inicial, reset durante captura, handshake e saída, restart após reset, clocks 6/38 e 46/6) estão em [Figuras/README.md](Figuras/README.md), renderizadas por `Scripts/gerar_figuras_ondas.py` a partir dos VCDs (seed 1, RTL com atraso zero; não substituem análise de CDC nem provam ausência de metaestabilidade).

## Checagem estrutural preliminar

A versão final também passou no Yosys 0.68+ com read_verilog -sv, hierarchy -check, proc, opt, check -assert, rejeição de células latch, memory_map e nova checagem. Foram encontrados 583 bits sequenciais genéricos: 512 bits dos dois bancos em 32 células $dffe de 16 bits, 63 bits $adffe e 8 bits $adff. Não restaram memórias não mapeadas ou latches. Logs: `../LOGS/precheck_02`.

Isso não é síntese mapeada de tecnologia: não houve ABC, Liberty alvo, SDC definitivo ou OpenROAD para o handshake. Área, frequência máxima, STA e layout definitivo não foram calculados.

## Erros e correções efetivas

| Ocorrência | Diagnóstico | Correção e evidência |
|---|---|---|
| Aviso de tempo no primeiro compile | Os RTL sem delays ainda não declaravam unidade/precisão | Cabeçalho 1ns/1ps em todos; regressão final 60/60 e stderr do compilador vazio |
| Script de visualização com CRLF | Escrita de texto no Windows introduziu carriage return incompatível com Bash | Normalização LF; bash -n posterior passou; log da tentativa preservado |
| Método Tcl inexistente | getNumTraces não é o nome da API disponível | Usado getTotalNumTraces, conforme documentação oficial e execução real; 37 linhas confirmadas |
| Escrita de JSON em D: no contexto restrito | Permissão do sandbox, não defeito de circuito | Repetida com acesso ao projeto já autorizado; JSON de conferência preservado |

A correção de API usa a [documentação primária GTKWave](https://gtkwave.github.io/gtkwave/tcl/commands.html). Não houve falha funcional observada nas execuções, nem remoção de testes para obter aprovação.

## Limites e atividades pendentes

A simulação verifica o modelo digital e os cenários planejados; não modela resolução analógica de metastabilidade, atrasos físicos, recovery/removal ou MTBF. A janela ideal de estabilização de 110 ns deve ser reavaliada com endpoints reais, clocks, bibliotecas, parasitas e incertezas. Não é restrição física pronta.

Ainda são necessárias síntese detalhada, SDC/CDC e implementação física em Nangate45/Sky130HD em etapas autorizadas futuras. Os registros desta etapa ficam preservados; nenhum fluxo físico definitivo foi executado.
