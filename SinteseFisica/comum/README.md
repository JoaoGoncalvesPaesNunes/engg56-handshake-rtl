# Restrições e auditoria dos dois domínios

`restricoes_cdc.tcl` identifica registradores e pinos reais depois do link da netlist. Coleções vazias ou contagens diferentes de 16 lançadores DATA_LINK, 256 D receptores, oito FF das quatro cadeias e quatro pinos de reset externo interrompem a execução.

## Clocks e interfaces

CLK_A e CLK_B têm declarações separadas de 20 e 30 ns. Não há `set_clock_groups` geral. DATA_IN/IN_VALID/IN_READY usam A; OUT_READY/DATA_OUT/OUT_VALID/RX_DONE/OUT_DONE usam B.

As hipóteses acadêmicas de integração são: delays máximos de 4/6 ns para A/B e mínimo de 0,5 ns; incertezas setup/hold de 0,10/0,05 ns; transição nominal de 0,10 ns; carga de 10 fF por saída. Não são especificações elétricas externas fornecidas pelo professor. A carga equivale a `set_load 10.0` na Nangate45 (unidade fF) e `0.01` na Sky130HD (pF). As duas usam ns. As unidades reais e suas fontes ficam nas métricas exportadas.

## Exceções precisas

- REQ/ACK: false path somente até o D de FF1 de cada controle. FF1→FF2 e FF2→lógica continuam temporizados. O fanout de FF1 é conferido.
- RESET externo: exceção apenas da porta RESET aos quatro pinos assíncronos das duas cadeias de reset. Ambos os FF de cada cadeia recebem RESET diretamente. FF2 do reset local→resets funcionais continua sujeito a recovery/removal.
- Bundled-data: `set_max_delay 10.0 -ignore_clock_latency` das 16 células lançadoras aos 256 D receptores. O caminho inclui CK→Q e rota. O orçamento é conservador frente ao ínfimo digital ideal T_A+3·T_B = 110 ns.
- No mesmo conjunto, `set_min_delay 0.0 -ignore_clock_latency` evita exigir uma fase periódica fictícia entre clocks independentes. A retenção pós-captura vem do protocolo e não substitui análise analógica de hold/metastabilidade.

As células lançadoras são startpoints legais. Isso elimina os avisos STA-1554 da tentativa inicial com Q tratado como um startpoint interno; Q/QN efetivamente conectados continuam registrados na auditoria. Não há false path no barramento.

## Auditoria final e interpretação

O hook `post_final.tcl` roda após a extração/leitura de parasitas, recarrega somente definições globais e não recria clocks ou exceções. Produz endpoints, setup/hold por clock, caminhos bundled-data, quatro cadeias FF1→FF2 e recovery/removal local. O `6_final.sdc` é a versão canônica, independente dos helpers.

Os slacks do JSON de caminhos OpenSTA usam segundos internos; o coletor converte para ns e cruza unidade/arredondamento com os relatórios textuais. WNS é `min(0, pior slack)`. TNS por clock soma o pior slack negativo de cada endpoint reportado, sem copiar o TNS global. O limite de 100.000 caminhos e a cobertura observada ficam registrados.

Os resultados são de um corner típico. Não constituem MCMM, MTBF, signoff CDC ou LVS do GDS. A potência usa atividade padrão, sem VCD/SAIF aplicado à análise. A pequena margem de recovery/removal encontrada deve ser considerada no relatório; sucesso da STA neste corner não garante margem em outros corners.
