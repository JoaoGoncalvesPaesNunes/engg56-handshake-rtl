# Decisões e limites do projeto

As exigências textuais do professor prevalecem. O pedido aprovado da etapa2 complementa pontos deixados à escolha do grupo. O contrato de integração fixa nomes e ciclos para manter RTL, teste e documentação coerentes. Este documento distingue essas três origens.

Fontes: [Enunciado](Referencias/README.md#enunciado), quatro páginas; [Guia](Referencias/README.md#guia), oito páginas; pedido da etapa2; `CONTRATO_ARQUITETURA.md`; investigação inicial e diagnóstico da etapa1. O plano antigo é histórico: as pendências de instalação e validação do contador nele descritas foram resolvidas na etapa1.

## Decisões adotadas

| ID | Decisão | Origem e justificativa |
|---|---|---|
| D01 | Um único die, Sender em CLK_A e Receiver em CLK_B independentes | Exigência do professor, pp.1 e 4 |
| D02 | Bloco fixo 16×16 bits e armazenamento com registradores em cada lado | Exigência, pp.1–3; macros SRAM não exigidas |
| D03 | CLK_A nominal 20 ns/50 MHz; CLK_B nominal 30 ns/aproximadamente 33,33 MHz | Escolha explícita do usuário na etapa2; professor deixa períodos ao grupo, p.3 |
| D04 | Borda de subida nas duas interfaces e FSMs | Escolha do usuário; enunciado fala em borda ativa, pp.1–2 |
| D05 | RESET externo ativo alto | Escolha do usuário; polaridade livre no enunciado, p.2 §3.5 |
| D06 | Assertion assíncrona e deassertion por dois FF em cada domínio | Recomendação do professor tornada decisão explícita pelo usuário; permite liberações em instantes diferentes |
| D07 | Dois FF para REQ e dois para ACK, com uso funcional apenas do segundo | Implementação típica citada pelo professor e fixada pelo usuário; não elimina toda metastabilidade |
| D08 | Bundled-data sem sincronizadores independentes por bit | Exigência de estratégia, p.2; decisão de estabilidade prolongada pelo protocolo |
| D09 | Separar S_LOAD de S_ASSERT_REQ por um ciclo A e detectar REQ antes de um estado R_CAPTURE separado | Contrato arquitetural; amplia janela nominal para estabilização e facilita auditoria |
| D10 | Manter DATA_LINK até observar ACK baixo sincronizado | Satisfaz estabilidade e avanço após ciclo completo; adota retenção por toda a sequência |
| D11 | Uma transação por reset, sem rearme automático | Escolha do usuário; o enunciado não especifica nova transação sem reset |
| D12 | RX_DONE persistente até reset | Exigência explícita, p.2 §3.4 |
| D13 | OUT_DONE persistente até reset | Escolha do usuário; o enunciado define instante de ativação, mas não duração |
| D14 | RX_DONE após baixar ACK no último handshake; OUT_VALID na preparação seguinte | Contrato; conclui a quarta fase antes da apresentação externa, sem exigir que o Sender já observe ACK baixo |
| D15 | Bancos storage sem reset; interfaces e controles reinicializados | Escolha autorizada pelo usuário; conteúdo antigo permanece inválido e não pode gerar saída válida |
| D16 | Contadores de 5 bits e índices de 4 bits somente dentro de 0..15 | Contrato; representa a contagem terminal 16 sem wrap para 0 |
| D17 | Módulos simples, always_ff/always_comb, enum e larguras explícitas | Pedido da etapa2 e compatibilidade com Icarus/Yosys da VM; sem delays no RTL |
| D18 | Icarus/vvp para simulação; Makefile.simulation adaptado do professor; GTKWave para ondas | Guia pp.1–3 e pedido; ferramentas executadas na etapa1 |
| D19 | Nangate45 e Sky130HD para a implementação física | Professor exige duas plataformas, incluindo Nangate45, p.3; segunda plataforma escolhida pelo usuário e validada no contador |
| D20 | A etapa 2 limitou-se a RTL/verificação e síntese preliminar estrutural; síntese lógica e implementação física foram feitas depois (`SinteseLogica/`, `SinteseFisica/`) | Limite do pedido da etapa2; as etapas seguintes foram executadas sobre o RTL preservado, com os limites declarados nos respectivos READMEs |
| D21 | Resultados pesados na cópia de execução em D:, materiais originais preservados | Pedido do usuário e limitação de armazenamento medida na etapa1; caminhos de staging não substituem a cópia operacional |

## Consequências e alternativas descartadas

O projeto privilegia clareza de controle e rastreabilidade, com dois bancos completos e uma palavra por handshake. Não implementa FIFO assíncrona, Gray pointers, pipeline com múltiplas requisições pendentes ou transmissão externa durante a recepção. Essas mudanças aumentariam o escopo e a complexidade sem serem necessárias ao protocolo especificado.

OUT_DONE sticky e uma transação por reset tornam o encerramento observável sem definir um protocolo adicional de rearme. A desvantagem é exigir reset para novo bloco. Isso deve constar do relatório, sem atribuir essa limitação ao enunciado.

Não resetar os bancos reduz a rede de reset dos dados, mas exige validade controlada por estados/contadores. Essa escolha não autoriza ignorar valores desconhecidos no testbench: qualquer palavra marcada válida deve ter origem num novo bloco aceito e ser comparada pelo scoreboard.

As fases de controle são sincronizadas; a palavra agrupada não é sincronizada por bit. A implementação física precisará verificar caminhos e margens do barramento. A referência nominal de 110 ns deriva de 20/30 ns e dos estados escolhidos, sem garantir atraso físico ou MTBF. Ver [RESET_E_CDC.md](RESET_E_CDC.md).

## Ferramentas e evidências prévias

A etapa1 executou Icarus/vvp12.0, GTKWave3.3.116, Yosys0.68+ e OpenROAD26Q4-518-gbc739caf43 na VM. Os dois fluxos do contador chegaram ao final em Nangate45/Sky130HD. Esses resultados demonstram disponibilidade do ambiente; não demonstram funcionamento, área ou temporização do handshake.

A regressão roda localmente na VM, sem SSH, portas externas ou login gráfico; credenciais não pertencem ao projeto, Makefile, JSON, documentação ou ZIP. A visualização automatizada pode reutilizar a sessão Wayland temporária validada na etapa1.

## Estado e limites remanescentes

As decisões de clock, reset, protocolo e modularização estão fechadas para o RTL atual. A regressão funcional final foi executada e aprovada em 60/60 casos, e a checagem preliminar de sintetizabilidade foi aprovada no Yosys, sem latches (etapa2_reg_02 e precheck_02). A síntese lógica (`SinteseLogica/`) e a implementação física nas duas tecnologias, com SDC, comparação de área/temporização/utilização e DRC do roteador igual a zero (`SinteseFisica/`), existem e estão documentadas. Permanecem como limites declarados: análise de um único corner (típico), estimativa de potência com atividade padrão (indicativa), fechamento de removal da Nangate45 sensível à versão da ferramenta, REQ/ACK sem limite de atraso no SDC (risco aceito) e ausência de LVS, signoff de foundry e MTBF; o relatório técnico final é um entregável à parte. O status de cada requisito está em [MATRIZ_REQUISITOS.md](MATRIZ_REQUISITOS.md); os resultados executados pertencem a `RESULTADOS_TESTES.md`.

O trabalho completo vence em 12/12/2026 às 23h59, em pasta Google Drive compartilhada com o professor; grupo máximo de três estudantes e possibilidade de entrevistas. O fuso não está explícito no PDF; o planejamento usa America/Bahia conforme contexto do usuário. Não há envio automático autorizado pela criação destes documentos.
