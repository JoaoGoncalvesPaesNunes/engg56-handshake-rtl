## Issue

Closes #2

## O que foi feito

Implementado e executado o fluxo físico do handshake na Nangate45, da síntese do ORFS ao finish, com GDS, imagens e métricas finais. O SDC mantém os dois clocks separados e temporiza explicitamente o bundled-data, sem exclusão geral entre domínios. Escopo: Pessoa A (João); RTL, síntese lógica independente e tarefas das Pessoas B/C não foram alterados.

## Como foi feito (passo a passo)

Adaptado o fluxo do `Makefile.physical`, `config.mk`, `contador.sdc` e `io_constraints.tcl` de `/home/asic/ENGG56/Exemplo`, preservando esses originais. Foram usados os cinco RTL, sem o testbench, e configuração própria com dimensionamento automático de core.

Comando que gerou a execução final na VM:

```bash
python3 /media/sf_TrabalhoFinal/ETAPA_4_JOAO_20261208/projeto_02/Scripts/executar_fluxo_fisico.py --project-dir /media/sf_TrabalhoFinal/ETAPA_4_JOAO_20261208/projeto_02 --platform nangate45 --run-id joao_nangate45_02 --jobs 4 --stage-timeout 3600
```

O runner executou, nesta ordem, `synth floorplan place cts grt route finish`. Os comandos make completos, horários, códigos de saída e hashes antes/depois estão em `SinteseFisica/nangate45/evidencias/execucao.json`.

## Resultados e evidências

| Métrica | Valor | Fonte |
|---|---:|---|
| Períodos CLK_A / CLK_B | 20 / 30 ns | `6_final.sdc` |
| Área de células | 5.205,89 µm² | `evidencias/metricas_tratadas.json` |
| Área die / core | 22.422,1 / 16.508,5 µm² | mesmo JSON |
| Células stdcell / total com fillers | 2.271 / 5.919 | mesmo JSON |
| Utilização | 31,5346% | mesmo JSON |
| WNS/TNS de setup e hold, CLK_A e CLK_B | 0 / 0 ns | JSONs e RPTs por clock |
| WS setup A / B | +15,566543 / +23,604912 ns | `timing_CLK_A_max.rpt` / `timing_CLK_B_max.rpt` |
| Menor slack global de hold/removal | +0,00212452 ns | `6_report.json` |
| Potência estimada com atividade padrão | 0,365597 mW | `6_report.json`; sem VCD/SAIF aplicado |
| DRC do roteador | 0 | `5_2_route.json` |

GDS, DEF, ODB, netlist, SDC e SPEF finais estão nos artefatos selecionados de `SinteseFisica/nangate45/evidencias/`; imagens de layout e das duas árvores CTS estão nos relatórios exportados. `verificacao_entrega.json` registra 90 arquivos do manifesto conferidos, seis fontes idênticos aos simulados e GDS estruturalmente consistente. O README da plataforma aponta diretamente para as evidências.

## Decisões tomadas e por quê

False path somente nos dois D de FF1 de REQ/ACK e de RESET externo aos quatro pinos assíncronos das cadeias de reset. Recovery/removal dos resets locais continua ativo. O max-delay de 10 ns parte das 16 células DATA_LINK, inclui CK→Q e termina nos 256 D receptores; o min-delay é zero, sem pressupor relação de fase entre os clocks. Os oito FF e os endpoints são conferidos no início e no fim do fluxo.

I/O usa delays acadêmicos de 4/6 ns máximos e 0,5 ns mínimos; carga de 10 fF por saída. Nangate45 usa fF: `set_load 10.0`. O orçamento de 10 ns é conservador frente à janela digital ideal de 110 ns.

## Problemas encontrados e como foram resolvidos

Na tentativa inicial, Q como startpoint interno emitia STA-1554. A restrição foi reformulada a partir das células lançadoras, incluindo clock-to-Q, e o fluxo completo foi repetido em diretório novo. Também foram corrigidos o escopo global do flag de carregamento do hook e a unidade da carga externa. A execução final não tem STA-1554 e o hook não reaplica clocks/exceções. O limite de uso da revisão automática interrompeu a coleta; a execução terminou na VM e a coleta foi retomada pelo procedimento normal no dia seguinte.

## Como revisar / reproduzir

Abrir `SinteseFisica/nangate45/README.md`, conferir o SDC canônico, os relatórios por clock, bundled-data e recovery/removal, e os manifestos. Para nova execução, usar `make -f Makefile.physical finish PLATAFORMA=nangate45 RUN_ID=<novo_id>` na VM. Não reutilizar IDs com entradas alteradas.

Resultado de corner típico, sem MCMM, MTBF ou signoff DRC/LVS. A margem mínima de recovery/removal é pequena e está exposta nos relatórios. A potência é uma estimativa com atividade padrão. O PR aguarda revisão de outro integrante antes do merge.

## Checklist

- [x] Registro do PR adicionado em `Documentacao/Registro/09-nangate45.md` e no índice
- [x] Não alterei `SystemVerilog/`; hashes dos seis fontes conferidos
- [x] Não sobrescrevi `Simulacao/etapa2_reg_02/`
- [x] Não incluí imagem da VM, PDFs do professor, senhas ou configurações locais
- [ ] Outro integrante revisou antes do merge
