# PR #12 — Síntese lógica com Yosys e análise da netlist

## Issue

Closes #4

## O que foi feito

Síntese lógica do `handshake_top` com o Yosys nas duas plataformas (Nangate45 e Sky130HD), em duas visões: **síntese genérica** (sem biblioteca, com e sem o passo `fsm`, com os tipos de recursos inferidos) e **mapeamento tecnológico** (etapa `synth` do ORFS). Relatório de células e área por categoria, inventário dos 587 flip-flops por registrador do RTL, classificação dos multiplexadores pela carga, codificação das FSMs (`fsm_info`) e discussão de registradores, contadores, FSMs e sincronizadores. Tudo em `SinteseLogica/README.md`.

## Como foi feito (passo a passo)

Um único script reproduz tudo (Docker `openroad/orfs:latest`, Yosys 0.68+post sha1 a5af9d690; não roda o fluxo físico). Os scripts e configurações de síntese que ele usa estão no repositório: `SinteseLogica/scripts/` e `SinteseFisica/{nangate45,sky130hd}/{config.mk,handshake_top.sdc}`.

```bash
bash SinteseLogica/scripts/sintese_logica.sh
```

O script faz: (1) `yosys -s SinteseLogica/scripts/sintese_generica.ys` (`synth -top handshake_top -flatten`, com e sem `-nofsm`, mais `stat` dos recursos de nível de palavra e das portas genéricas), extraindo o `fsm_info` do log; (2) `make synth` do ORFS para cada plataforma, com o `config.mk` de `SinteseFisica/`, copiando `synth_stat.txt`, `synth_check.txt`, `1_2_yosys.log`, `abc.constr`, a netlist `1_2_yosys.v` e as áreas unitárias da Liberty para `SinteseLogica/orfs_<plataforma>/`; (3) `Scripts/analisar_sintese.py` sobre a netlist de síntese (`inventario.md`) e sobre a `6_final.v` pós-física (`inventario_pos_fisico.md`).

Os `synth_stat.txt` regenerados são idênticos aos trazidos pelos PRs #9/#10 (só muda a numeração do passo no título, 21 para 23). Uma única fonte por arquivo: o script acima, a partir do RTL e do `config.mk` deste repositório.

## Resultados e evidências

| Métrica | Nangate45 | Sky130HD | Fonte |
|---|---:|---:|---|
| Células | 1.956 | 1.159 | `orfs_*/synth_stat.txt` |
| Área das células (µm²) | 5.049,7 | 22.756,8 | `orfs_*/synth_stat.txt` |
| Área sequencial (µm²) | 2.714,3 (53,8%) | 17.259,1 (75,8%) | `orfs_*/synth_stat.txt` |
| Flip-flops | 587 | 587 | `orfs_*/inventario.md` |
| Multiplexadores | 1.049 | 162 | `orfs_*/inventario.md` |
| Problemas no `check` | 0 | 0 | `orfs_*/synth_check.txt` |
| Flip-flops na síntese genérica sem / com `fsm` | 583 / 587 | 583 / 587 | `generica/generica_B*_portas_*.txt` |

Principais conclusões:

- **512 dos 587 flip-flops são os dois bancos de armazenamento**, sem reset, como previsto no RTL.
- **Nangate45 não tem flip-flop com enable**: cada bit de `storage` ganhou um `MUX2` de realimentação (512 muxes). Os outros 537 `MUX2` são: 496 nas árvores de leitura 16:1, 32 na carga de `DATA_LINK`/`DATA_OUT`, 6 de enable dos contadores e 3 de enable de `REQ`/`ACK`/`OUT_VALID`.
- **Sky130HD usa `edfxtp_1`** (enable embutido): poucos muxes, mas área 4,5 vezes maior.
- **FSMs recodificadas em one-hot de 6 bits**, com o bit do estado DONE removido (estado sumidouro sem saída observável): 5 flip-flops por FSM, o do estado de reset com set. Explica os 587 bits contra 583 sem o passo `fsm`. Prova em `SinteseLogica/generica/fsm_info.txt`.
- **`transfer_count[1]` seleciona 128 muxes** na árvore de leitura da Nangate45 e o bit 0 seleciona 64.
- **Sincronizadores preservados**: `sync_ff1` recebe REQ/ACK direto do outro domínio e alimenta só `sync_ff2`; os `reset_sync` usam flip-flops com set assíncrono.
- **O período de clock não chega ao ABC** nesta versão do ORFS (`abc.constr` só tem driver e carga; o comando não tem `-D`), então a síntese não depende do SDC; o timing é avaliado na STA física.

## Decisões tomadas e por quê

- **Rodar a síntese de novo, no Docker, em vez de copiar relatórios.** Os arquivos ficam reproduzíveis a partir do repositório e da imagem; o resultado bate com o que a VM gerou.
- **Síntese genérica e mapeada, lado a lado.** O Guia do professor pede a distinção; ela é feita em números (recursos inferidos, portas genéricas, células da biblioteca).
- **Inventário a partir da netlist de síntese**, com o inventário pós-físico (`6_final.v`) gerado à parte para comparação; a única diferença é o tamanho de dois FFs de `transfer_count` na Sky130HD (`dfrtp_2`, artefato do físico).
- **Áreas pela Liberty.** O `stat` do Yosys imprime a coluna de área com 3 algarismos nas linhas grandes (`2.32E+03`); o script usa quantidade × área unitária da Liberty e confere a soma com o `Chip area` e a área sequencial do Yosys.
- **Script para as tabelas.** `Scripts/analisar_sintese.py` gera as tabelas a partir dos arquivos, para não haver número digitado à mão.

## Problemas encontrados e como foram resolvidos

- **Áreas de flip-flop erradas na primeira versão** (2.719,0 e 17.287,7 µm²) e categorias que não somavam o total, por ler a coluna de área arredondada. Corrigido: 2.714,3 e 17.259,1 µm², iguais à área sequencial do Yosys.
- **Contradição 76,0% contra 75,8%** no README: resolvida pela mesma correção (75,8%).
- **Leitura do Receiver descrita errado**: o RTL lê `storage[0]` e `storage[output_count+1]` (não `storage[output_count]`); README corrigido, e o script de classificação passou a atravessar também inversores.
- **Classificação dos muxes imprecisa** (9 muxes de enable de contadores/controle contados como árvore de leitura, e bit 0 apontado como o que seleciona 128 muxes): agora o script classifica cada mux pela carga da saída.
- **Linhas de resumo do `stat` lidas como célula**: a expressão regular exige área numérica.

## O que ficou de fora

- Não há `Makefile.synth` do professor no repositório nem esquemáticos `view_rtl`/`view_mapped` (a comparação genérica × mapeada é numérica); existe `SinteseLogica/scripts/sintese_logica.sh` (e `Makefile.synth` mínimo ao lado, que só o chama).
- Estimativa de caminho crítico: a síntese não recebe o período de clock; o timing é da STA física (PRs #9/#10).

## Como revisar / reproduzir

Rodar `bash SinteseLogica/scripts/sintese_logica.sh` e comparar com `git diff`; conferir a discussão em `SinteseLogica/README.md`.

## Checklist

- [x] Criei este registro
- [x] Não alterei `SystemVerilog/`
- [x] Não sobrescrevi `Simulacao/etapa2_reg_02/`
- [x] Não incluí arquivos da VM, PDFs do professor ou senhas
- [ ] Outro integrante revisou antes do merge
