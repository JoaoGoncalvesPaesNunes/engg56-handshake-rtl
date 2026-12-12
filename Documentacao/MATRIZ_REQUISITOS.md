# Matriz de rastreabilidade dos requisitos

A referência histórica desta matriz continua válida para o RTL preservado. A verificação foi ampliada sem mudar os cinco módulos: [metodologia e resultados dos três testbenches](VERIFICACAO_FUNCIONAL.md), [matriz por execução](Verificacao/unit_20261210_01/MATRIZ_TESTES.csv). São 120 novas execuções aprovadas, separadas das 60 históricas. As situações de síntese/físico descritas abaixo referem-se à etapa original; a síntese lógica e a implementação física posteriores estão em `SinteseLogica/` e `SinteseFisica/`, com os limites declarados nos respectivos READMEs.

Esta matriz separa exigências do professor, decisões adicionais do usuário e atividades das etapas seguintes do trabalho. Fontes: [Enunciado](Referencias/README.md#enunciado), pp.1–4; [Guia](Referencias/README.md#guia), pp.1–8; pedido da etapa2. F01–F17/I01–I05 preservam os identificadores da consolidação inicial para permitir revisão cruzada.

Status final da etapa 2: **RTL implementado e regressão funcional real aprovada: 60/60 execuções, 18 cenários distintos, seeds 1/7/42**. As evidências por CASE estão em `RESULTADOS_TESTES.md` e `../Simulacao/etapa2_reg_02/resumo.json`. A aprovação se limita ao modelo RTL e aos cenários executados. No momento dessa etapa, os requisitos de síntese detalhada e físico ainda estavam pendentes; foram atendidos depois (`SinteseLogica/`, `SinteseFisica/`), com as limitações declaradas.

Figuras de formas de onda que ilustram F01–F17 (captura, REQ/ACK com sincronizadores, RX_DONE/OUT_DONE, backpressure, resets): [Figuras/README.md](Figuras/README.md). São evidência ilustrativa (seed 1, simulação RTL sem atraso), não prova de CDC.

## Funcionalidade do enunciado

| ID | Requisito e fonte | Implementação responsável | Verificação executada / limite |
|---|---|---|---|
| F01 | Aceitar DATA_IN apenas na borda ativa A com valid&&ready; p.1 §3.1 | sender/S_CAPTURE/capture_count | capture_16_known,input_valid_gaps; monitor P01 |
| F02 | Contar entradas e iniciar comunicação após 16 palavras; p.2 §3.2 | sender/S_CAPTURE→S_LOAD | capture_16_known,nominal_complete; P01,P02 |
| F03 | Manter dados durante REQ/ACK; p.2 §3.2 | sender/DATA_LINK e estados de espera | nominal_complete,ratio_phase_sweep; P04 |
| F04 | Avançar somente depois do ciclo completo; p.2 §3.2 | sender/S_WAIT_ACK_LOW/transfer_count | counter_boundaries,nominal_complete; P03 |
| F05 | Fase1: dados no enlace e REQ↑; p.2 §3.3 | sender/S_LOAD/S_ASSERT_REQ | nominal_complete; P02–P04 |
| F06 | Fase2: detectar REQ, capturar uma palavra e ACK↑; p.2 §3.3 | req_sync/receiver/R_CAPTURE | nominal_complete,clk_b_faster; P03,P05,P06 |
| F07 | Fase3: detectar ACK e REQ↓; p.2 §3.3 | ack_sync/sender/S_WAIT_ACK_HIGH | nominal_complete,clk_a_faster; P03 |
| F08 | Fase4: detectar REQ↓ e ACK↓; p.2 §3.3 | req_sync/receiver/R_WAIT_REQ_LOW | nominal_complete,rx_done_sticky; P03,P07 |
| F09 | Sincronizar controles cruzados adequadamente; p.2 §3.3,p.3 §4 | u_req_sync/u_ack_sync, dois FF e uso de FF2 | Revisão estrutural + clk_a_faster,clk_b_faster,ratio_phase_sweep; P12; análise física em `SinteseFisica/` |
| F10 | Bundled-data e consideração da estabilidade/temporização; p.2 §3.3 | DATA_LINK registrado, atraso antes REQ e R_CAPTURE separado | P04/P06 em clocks variados + RESET_E_CDC; STA/CDC física em `SinteseFisica/` |
| F11 | Receber/armazenar 16 palavras e indicar bloco completo; p.2 §3.4 | receiver/storage/receive_count/RX_DONE | nominal_complete,counter_boundaries,rx_done_sticky; P05–P07 |
| F12 | Saída sequencial 16 bits somente após recepção integral; p.2 §3.4,p.4 §9 | receiver/R_PREP_OUTPUT/R_OUTPUT | nominal_complete,out_ready_long_low; P06,P07 |
| F13 | Aceitar saída somente na borda ativa B com valid&&ready; p.2 §3.4 | receiver/R_OUTPUT/output_count | backpressure_stability,counter_boundaries; P09 |
| F14 | Manter DATA_OUT/OUT_VALID sob backpressure; p.2 §3.4 | Registradores de saída e R_OUTPUT | out_ready_long_low,backpressure_stability; P08 |
| F15 | RX_DONE persistente até reset; p.2 §3.4 | receiver/RX_DONE registrado | rx_done_sticky,restart_after_reset; P10,P11 |
| F16 | OUT_DONE após 16ª saída aceita; p.2 §3.4 | receiver/output_count/R_DONE | out_done_sticky,counter_boundaries; P09,P10 |
| F17 | Definir polaridade/comportamento e verificar resets locais; p.2 §3.5,p.3 §4 | reset_sync e resets das FSMs/CDC | reset_initial,reset_during_capture,reset_during_handshake,reset_during_output,restart_after_reset; P11,P12 |

As verificações funcionais dos itens F foram executadas e aprovadas no escopo dos 60 casos. F09/F10 foram tratadas depois na análise CDC/temporização física (`SinteseFisica/`, com os limites declarados lá); simulação digital não comprova ausência de metastabilidade. P01–P13 referem-se às propriedades documentadas em `PLANO_TESTES.md`, não a nomes de tasks presumidos.

## Estrutura e implementação RTL

| ID | Exigência e fonte | Artefato/evidência | Status |
|---|---|---|---|
| A 01 | Um die com dois blocos síncronos e clocks independentes; pp.1,4 | handshake_top, ARQUITETURA, blocos.mmd; clocks variados | Implementado e aprovado na regressão final |
| A 02 | Interfaces de 16 bits e palavras sequenciais; pp.1–2,4 | Portas do topo, INTERFACES, scoreboard | Implementado e aprovado na regressão final |
| I01 | SystemVerilog sintetizável; p.3 §4 | Cinco fontes RTL; compilação Icarus e checagem Yosys | Execução aprovada; evidência em RESULTADOS_TESTES |
| I02 | FSMs de Sender e Receiver; p.3 §4 | FSM_SENDER/FSM_RECEIVER e Diagramas/*.mmd | RTL conferido e simulado; FSMs documentadas |
| I03 | Armazenamento em registradores 16×16; p.3 §4,p.4 §9 | Dois storage[0:15] e netlist de síntese | 512 bits de bancos em registradores na checagem genérica; mapeamento tecnológico em `SinteseLogica/` |
| I04 | Contadores de captura/transferência/leitura; p.3 §4 | Quatro contadores de 5 bits; counter_boundaries | Contadores 0..16 conferidos nos monitores da regressão |
| I05 | Sem delays comportamentais/construções não sintetizáveis no RTL; p.3 §4 | Revisão dos cinco RTL e checagem Yosys | Revisão e Yosys preliminar aprovados, sem latches |

Delays de geração de clocks no testbench não fazem parte dos módulos sintetizáveis. Detalhes elétricos de pinos, encapsulamento, pad ring e biblioteca de I/O estão fora do escopo do professor, p.4 §9; a implementação física foi feita em `SinteseFisica/`.

## Atividades e entregáveis do trabalho completo

| ID | Requisito/fonte | Evidência ou destino | Situação na etapa2 |
|---|---|---|---|
| E 01 | Diagrama de blocos, FSMs, módulos/topo e interfaces; p.3 §5/Etapa1 | ARQUITETURA, INTERFACES, FSMs, Diagramas, RTL | Documentação presente; topo compilado e integração simulada |
| E 02 | TB completo, clocks distintos, dados conhecidos, ordem/conteúdo, flags, waits, ondas e resets; p.3 §5/Etapa2 | PLANO_TESTES, tb_handshake, regressão, VCD/GTKW e RESULTADOS_TESTES | Regressão final aprovada; VCD/GTKW e logs preservados |
| E 03 | Sintetizar topo em Yosys; células/recursos/netlist e discussão de registradores/FSMs/contadores/sincronizadores; p.3 §5/Etapa3 | SinteseLogica e relatório de síntese | Atendido em `SinteseLogica/` (Yosys/ORFS, duas plataformas); a checagem preliminar da etapa 2 tem escopo restrito |
| E 04 | OpenROAD em duas plataformas, incluindo Nangate45; p.3 §5/Etapa4 | SinteseFisica/nangate45 e sky130hd | Atendido, até o GDS, com DRC do roteador igual a 0; o contador da etapa1 não é o handshake |
| E 05 | SDC com clocks separados, características e exceções justificadas; pp.3–4 §§5–6 | SDC/relatório de STA e caminhos CDC | Atendido em `SinteseFisica/comum/restricoes_cdc.tcl`; riscos aceitos (REQ/ACK sem limite de atraso, um único corner) declarados nos READMEs; sem afirmação de signoff |
| E 06 | Floorplan, placement, CTS, global/detail route e finish; p.3 §5 | Logs e layouts finais reais das duas plataformas | Atendido (logs e layouts em `SinteseFisica/*/evidencias`) |
| E 07 | Área, temporização, utilização e limitações de STA/CDC; pp.3–4 | Relatórios finais e análise crítica | Atendido em `SinteseFisica/comum/tabela_comparativa.md`, com limitações de STA/CDC declaradas; não inferir a partir da simulação |
| T01 | Fontes SystemVerilog; p.4 §7 | SystemVerilog/ | Entregue e validado na etapa 2 |
| T02 | TB e arquivos necessários à simulação; p.4 §7 | TB, Makefile.simulation, runner/configuração | Entregue e validado na etapa 2 |
| T03 | Ondas e evidências dos cenários; p.4 §7 | Simulacao/, LOGS/, RESULTADOS_TESTES | Execução aprovada; evidência em RESULTADOS_TESTES |
| T04 | Scripts/Makefiles de síntese lógica/física; p.4 §7 | Scripts e Makefiles adaptados (`Makefile.physical`, `SinteseLogica/scripts/`) | Atendido |
| T05 | Relatórios Yosys/OpenROAD; p.4 §7 | SinteseLogica/, SinteseFisica/ e análise | Atendido; a checagem preliminar tem escopo restrito |
| T06 | Layout final; p.4 §7 | Layouts finais das duas plataformas | Atendido (logs e layouts em `SinteseFisica/*/evidencias`) |
| T07 | Relatório de arquitetura/decisões/resultados/dificuldades e tabela comparativa das duas plataformas; p.4 §7 | Documentacao/ e relatório consolidado | Documentação e tabela comparativa existem; o relatório técnico consolidado é um entregável à parte |
| S01 | Entrega 12/12/2026 às 23h59 via pasta Drive compartilhada; p.1 | Pacote final revisado e submissão pelo grupo | A submissão é feita pelo grupo, fora do repositório |
| S02 | Grupo de até 3 estudantes; possibilidade de entrevistas; p.1 | Identificação e domínio das decisões por todos | Requisito administrativo, sem teste RTL |

## Decisões e verificações adicionais da etapa2

| ID | Escolha ou exigência adicional do usuário | Artefato/verificação |
|---|---|---|
| U01 | Nominais 20/30 ns, posedge, reset alto | INTERFACES, DECISOES; parâmetros e logs de clocks |
| U02 | Reset assertado assíncrono/liberado por 2FF, liberações diferentes | RESET_E_CDC; casos de reset e P12 |
| U03 | REQ/ACK com 2FF; nunca usar FF1 funcionalmente | Topo/cdc_sync; revisão e P12 |
| U04 | Uma transação por reset, OUT_DONE sticky e rejeição de extras | FSMs; out_done_sticky,reject_extra_words,restart_after_reset |
| U05 | DATA_LINK estável por handshake inteiro e margem antes de REQ | FSM Sender/Receiver; P03,P04; derivação ideal de T_A+3T_B |
| U06 | Bancos sem reset permitidos apenas com invalidação segura | RESET_E_CDC; três resets intermediários e reinício |
| U07 | Scoreboard, timeout, sementes reproduzíveis e sem enfraquecer checagens | PLANO_TESTES; código TB/runner e logs individuais |
| U08 | 18 cenários obrigatórios atuais, incluindo ordem, limites e resets intermediários | 18 CASEs no PLANO_TESTES; manifesto real da regressão |
| U09 | Gerar VCD/GTKW com sinais internos e estados/contadores | Simulacao/ e inventário de ondas |
| U10 | Executar realmente na VM, adaptar cópia do Makefile e preservar originais | Makefile.simulation, comandos/versões/códigos e hashes |
| U11 | Não executar físico definitivo nesta etapa; Nangate45/Sky130HD depois | DECISOES; ausência de alegação de resultados físicos do handshake |
| U12 | Documentação acadêmica, diagramas, resultados e reprodução | Oito documentos desta matriz, RESULTADOS_TESTES e README finais |
| U13 | Resumo autossuficiente e ETAPA_2_RTL.zip com fontes/TB/logs/ondas relevantes | Entregáveis de revisão produzidos na consolidação da etapa2 |

## Critérios de avaliação preservados

O professor atribui 20% a projeto RTL, 25% a verificação funcional, 15% a síntese lógica, 25% a síntese física e 15% a relatório técnico, conforme p.4 §8. Não foram publicados subpesos, metas numéricas de frequência/área/cobertura, MTBF mínimo ou penalidades quantitativas. A presente etapa contribui para os itens RTL/verificação/documentação, sem encerrar os itens físicos do trabalho.
