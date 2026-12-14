# PR #11 — Figuras das formas de onda para o relatório

## Issue

Closes #5

## O que foi feito

Geradas 15 figuras PNG (as 11 originais mais as figuras 12 a 15 acrescentadas na correção após revisão) de formas de onda a partir dos VCDs já preservados em `Simulacao/etapa2_reg_02/`, cobrindo tudo o que o enunciado pede na Etapa 2: captura, handshake de quatro fases, RX_DONE, leitura externa, OUT_DONE, espera com IN_VALID e com OUT_READY inativos, reset inicial, reset em cada fase do handshake (com zoom e sincronizadores), reset durante a saída e a captura, restart após reset e relações de clock extremas. Nenhuma simulação nova foi rodada e nenhum arquivo de `SystemVerilog/` ou `Simulacao/` foi alterado.

## Como foi feito (passo a passo)

Em vez de capturar a tela do GTKWave, o script `Scripts/gerar_figuras_ondas.py` lê os VCDs e desenha as ondas. A janela de tempo de cada figura é calculada a partir dos eventos do próprio VCD (subida de REQ, RX_DONE, RESET etc.), então as figuras são reproduzíveis.

```bash
git checkout -b etapa2/figuras-ondas main
python Scripts/gerar_figuras_ondas.py
# saída: Documentacao/Figuras/onda_01 ... onda_15 e Documentacao/Figuras/README.md
```

Ambiente da versão atual: Linux, Python 3.14 e matplotlib 3.11.2 (`python3 -I Scripts/gerar_figuras_ondas.py`). A primeira versão do PR foi gerada no Windows; as figuras foram regeneradas depois da revisão. O script só usa a biblioteca padrão e o matplotlib.

## Resultados e evidências

| Figura | Caso | O que mostra |
|---|---|---|
| `onda_01_nominal_visao_geral.png` | 003 | Transação completa: 16 capturas, 16 handshakes, RX_DONE, 16 saídas, OUT_DONE |
| `onda_02_captura_entrada.png` | 003 | Captura com IN_VALID && IN_READY na borda de CLK_A |
| `onda_03_handshake_quatro_fases.png` | 003 | REQ↑ ACK↑ REQ↓ ACK↓ com os dois FF de cada sincronizador e data_link estável |
| `onda_04_rx_done.png` | 003 | RX_DONE só depois de receive_count=16 |
| `onda_05_out_done.png` | 003 | OUT_DONE após a 16ª saída aceita; RX_DONE continua alto |
| `onda_06_in_valid_inativo.png` | 004 | IN_VALID baixo: capture_count não avança |
| `onda_07_out_ready_inativo.png` | 006 | 3015 ns com OUT_READY baixo (OUT_VALID↑ até a aceitação) e zoom na troca de palavra |
| `onda_08_reset_inicial.png` | 001 | Liberação do reset em dois FF, em instantes diferentes para A e B |
| `onda_09_reset_durante_handshake.png` | 011 | RESET 123 ps depois de REQ↑, ACK↑, REQ↓ e ACK↓, com zoom de ±400 ps e FF dos sincronizadores |
| `onda_10_clk_a_rapido.png` | 007 | Handshake com CLK_A 6 ns e CLK_B 38 ns |
| `onda_11_clk_b_rapido.png` | 008 | Handshake com CLK_B 6 ns e CLK_A 46 ns |
| `onda_12_reset_durante_saida.png` | 012 | RESET com RX_DONE/OUT_VALID altos: flags, contadores e estados a 0 (dois resets, zoom) |
| `onda_13_restart_apos_reset.png` | 018 | RX_DONE/OUT_DONE persistem até o RESET, que os limpa; nova transação completa |
| `onda_14_reset_durante_captura.png` | 010 | RESET com capture_count=7: volta a 0 e a captura recomeça |
| `onda_15_out_ready_inativo_seed7.png` | 026 | Espera de 3015 ns com os dados da seed 7 |

As legendas completas estão em `Documentacao/Figuras/README.md`, gerado pelo script.

## Decisões tomadas e por quê

- **Script em vez de print do GTKWave.** A VM não estava acessível no momento, e o script dá janelas de tempo exatas e repetíveis, centradas nos eventos que o enunciado pede. Os arquivos `.gtkw` de cada caso continuam no repositório para quem quiser abrir no GTKWave.
- **Nomes dos estados no lugar de números.** O script traduz `state` (0 a 5) para os nomes das FSMs (`CAPTURE`, `WAIT_ACK_H` etc.), o que deixa as figuras legíveis no relatório.
- **As figuras 3, 10 e 11 mostram só o handshake da palavra 3**; a estabilidade de data_link nas 16 palavras vem do testbench e dos VCDs.
- **Um caso por cenário, seed 1**, a mesma usada como exemplo no README do projeto. As seeds 7 e 42 variam os intervalos de IN_VALID e OUT_READY, mas o comportamento mostrado é o mesmo; basta trocar o caso na lista `FIGURAS` do script para gerá-las.

## Problemas encontrados e como foram resolvidos

- **Janela do backpressure vazia.** A primeira versão mostrava só OUT_READY baixo, sem a retomada. A versão atual mostra a espera inteira (de OUT_VALID↑ até a aceitação, 3015 ns) em um painel e um zoom da aceitação em outro. Todos os VCDs de backpressure têm o mesmo padrão de OUT_READY (uma espera dirigida); a seed só muda os dados.
- **Reset inicial confundido com reset intermediário.** No caso 011 o primeiro RESET (t = 1 ps) era tomado como o reset no meio do handshake. O script passou a considerar só as subidas de RESET depois da primeira liberação de `reset_sender`, o que revelou que o teste aplica reset nas quatro fases. A figura mostra as quatro.
- **A VM ASIC não respondeu** (tela preta na captura do VirtualBox). Por isso as figuras são renderizadas por script a partir dos VCDs do repositório (não são capturas do GTKWave).

## Como revisar / reproduzir

```bash
python3 -I Scripts/gerar_figuras_ondas.py
```

Confira as figuras em `Documentacao/Figuras/README.md`. Para comparar com o GTKWave na VM, abra o mesmo caso com `make -f Makefile.simulation wave VCD=... GTKW=...`.

## Checklist

- [x] Criei este registro
- [x] Não alterei `SystemVerilog/`
- [x] Não sobrescrevi `Simulacao/etapa2_reg_02/`
- [x] Não incluí arquivos da VM, PDFs do professor ou senhas
- [ ] Outro integrante revisou antes do merge
