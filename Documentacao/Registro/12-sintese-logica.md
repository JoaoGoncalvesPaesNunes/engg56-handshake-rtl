# PR #12 — Síntese lógica com Yosys e análise da netlist

## Issue

Closes #4

## O que foi feito

Análise da síntese Yosys do `handshake_top` nas duas plataformas (Nangate45 e Sky130HD): relatório de células e área por categoria, inventário dos 587 flip-flops por registrador do RTL e discussão de como foram implementados os registradores, os contadores, as máquinas de estados e os sincronizadores. Tudo em `SinteseLogica/README.md`.

## Como foi feito (passo a passo)

A VM não estava acessível, então foi usada a síntese que o ORFS já tinha rodado na VM nos PRs #9 e #10 (é a netlist que alimenta o fluxo físico). Os relatórios foram copiados das branches do João e analisados com um script novo.

```bash
git checkout -b etapa3/sintese-logica main

# relatórios de síntese do ORFS (PRs #9 e #10)
for p in nangate45 sky130hd; do
  R=SinteseFisica/$p/evidencias/artefatos
  git show origin/etapa4/sky130hd:$R/reports/$p/handshake_top/base/synth_stat.txt  > SinteseLogica/orfs_$p/synth_stat.txt
  git show origin/etapa4/sky130hd:$R/reports/$p/handshake_top/base/synth_check.txt > SinteseLogica/orfs_$p/synth_check.txt
  git show origin/etapa4/sky130hd:$R/logs/$p/handshake_top/base/1_2_yosys.log      > SinteseLogica/orfs_$p/1_2_yosys.log
  git show origin/etapa4/sky130hd:$R/results/$p/handshake_top/base/6_final.v       > /tmp/${p}_6_final.v
done

# tabelas por categoria e inventário de flip-flops
python Scripts/analisar_sintese.py --plataforma nangate45 \
  --stat SinteseLogica/orfs_nangate45/synth_stat.txt --netlist /tmp/nangate45_6_final.v \
  --saida SinteseLogica/orfs_nangate45/inventario.md
python Scripts/analisar_sintese.py --plataforma sky130hd \
  --stat SinteseLogica/orfs_sky130hd/synth_stat.txt --netlist /tmp/sky130hd_6_final.v \
  --saida SinteseLogica/orfs_sky130hd/inventario.md
```

Para classificar os multiplexadores da Nangate45, cada `MUX2` foi seguido até o que sua saída alimenta na netlist: pino D de `storage`, pino D de `DATA_LINK`/`DATA_OUT` ou outro mux.

## Resultados e evidências

| Métrica | Nangate45 | Sky130HD | Fonte |
|---|---:|---:|---|
| Células | 1.956 | 1.159 | `orfs_*/synth_stat.txt` |
| Área das células (µm²) | 5.049,7 | 22.756,8 | `orfs_*/synth_stat.txt` |
| Área sequencial | 53,8% | 75,8% | `orfs_*/synth_stat.txt` |
| Flip-flops | 587 | 587 | `orfs_*/inventario.md` |
| Multiplexadores | 1.049 | 162 | `orfs_*/inventario.md` |
| Problemas no `check` | 0 | 0 | `orfs_*/synth_check.txt` |

Principais conclusões:

- **512 dos 587 flip-flops são os dois bancos de armazenamento**, sem reset, como previsto no RTL.
- **Nangate45 não tem flip-flop com enable**: cada bit de `storage` ganhou um `MUX2` de realimentação (512 muxes). Os outros 537 muxes são as árvores de leitura 16:1 (505) e a carga de `DATA_LINK`/`DATA_OUT` (32).
- **Sky130HD usa `edfxtp_1`** (enable embutido): poucos muxes, mas área 4,5 vezes maior.
- **FSMs recodificadas pelo Yosys**: de 3 para 5 bits cada, com o bit do estado inicial em flip-flop com set. Isso explica os 587 bits contra 583 da checagem preliminar.
- **Sincronizadores preservados**: `sync_ff1` recebe REQ/ACK direto do outro domínio e alimenta só `sync_ff2`; os `reset_sync` usam flip-flops com set assíncrono.

## Decisões tomadas e por quê

- **Usar a síntese do ORFS em vez de rodar o Yosys de novo.** A VM não estava acessível e essa é a síntese que alimenta o fluxo físico, então os números batem com os PRs #9 e #10.
- **Inventário a partir da netlist final.** A netlist de saída da síntese (`1_synth.v`) não foi guardada no repositório. O conjunto de flip-flops da `6_final.v` é o mesmo do `synth_stat.txt` (587 nas duas plataformas).
- **Script para as tabelas.** `Scripts/analisar_sintese.py` gera as tabelas a partir dos arquivos, para não haver número digitado à mão.

## Problemas encontrados e como foram resolvidos

- **VM sem acesso**: a tela da VM ASIC ficou preta na captura e não havia como rodar comandos nela sem login. Resolvido usando os relatórios de síntese do ORFS já gerados na VM.
- **Linhas de resumo do `stat` lidas como célula**: a primeira versão do script quebrava em linhas como `2547 - 2547 - wires`. A expressão regular passou a exigir área numérica.
- **Log do ORFS resumido**: o `1_2_yosys.log` só lista os passos, sem o relatório `fsm_info`. A recodificação das FSMs foi deduzida da netlist (5 flip-flops por FSM, um com set), e o README diz isso explicitamente.

## O que ficou de fora

- Prints de `make -f Makefile.synth view_rtl` e `view_mapped` (síntese independente do Guia) e o `Makefile.synth` adaptado. Precisam da VM; o passo a passo está na seção "Limitações" do `SinteseLogica/README.md`.

## Como revisar / reproduzir

Rodar os comandos acima e comparar os `inventario.md` gerados com os do PR. Conferir a discussão em `SinteseLogica/README.md`.

## Checklist

- [x] Criei este registro
- [x] Não alterei `SystemVerilog/`
- [x] Não sobrescrevi `Simulacao/etapa2_reg_02/`
- [x] Não incluí arquivos da VM, PDFs do professor ou senhas
- [ ] Outro integrante revisou antes do merge
