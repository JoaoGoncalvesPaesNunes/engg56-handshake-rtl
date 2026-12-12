# Evidencias visuais da verificacao ampliada

Estas figuras usam os VCDs da regressao real `unit_20261210_01`, aprovada em
120 execucoes na VM. Complementam as figuras historicas do PR #11, sem alterar
os arquivos ou a branch de outro integrante.

## Exportacoes reais do GTKWave

O GTKWave 3.3.116 abriu VCD e GTKW na VM, carregou os sinais e exportou o
PostScript com seu comando `Print_To_File`. Ghostscript/Poppler, ja instalados,
converteram esse PS em PDF e PNG, respeitando a orientacao da pagina. Os sinais
dessas imagens foram desenhados pelo proprio GTKWave. Nao foram reconstruidos
pelo script matplotlib.

| Nivel | CASE / seed | Sinais exibidos | Arquivos principais |
|---|---|---:|---|
| Sender | `ack_delay_sweep` / 1 | 11 | [PNG](GTKWave/sender/waveform_export.png), [PDF](GTKWave/sender/waveform_export.pdf), [PS](GTKWave/sender/waveform.ps) |
| Receiver | `backpressure_varied` / 1 | 13 | [PNG](GTKWave/receiver/waveform_export.png), [PDF](GTKWave/receiver/waveform_export.pdf), [PS](GTKWave/receiver/waveform.ps) |
| Integracao | `nominal_complete` / 1 | 28 sinais, 37 linhas com separadores | [PNG](GTKWave/integration/waveform_export.png), [PDF](GTKWave/integration/waveform_export.pdf), [PS](GTKWave/integration/waveform.ps) |

As tres exportacoes foram inspecionadas visualmente: nomes, eixos, dados,
handshake, estados/contadores e conclusao estao presentes. Os numeros dos estados
e dos contadores seguem os formatos do GTKW; `10` hexadecimal equivale a 16.
O enquadramento de uma transacao inteira torna alguns dados estreitos; use os
recortes abaixo ou abra o VCD para examinar cada palavra.

Cada subpasta preserva `inputs.sha256`, `render.sha256`, `tcl-result.txt`,
logs e a tentativa de captura direta `waveform.png`. **A captura direta pelo
backend Wayland apresentou regioes pretas ou zoom inicial incorreto durante as
tentativas. Ela nao e a figura recomendada para o relatorio.** O arquivo
`waveform_export.png` vem do PS completo, com nomes e ondas conferidos.
As falhas de portais auxiliares do GNOME ficaram nos logs; os processos GTKWave,
PS e renderizacao concluem com codigo zero. Nenhuma permissao grafica foi
desativada, nenhum programa foi instalado e a sessao GDM nao foi utilizada.

Reproducao dentro da VM, na raiz do repositorio, com destinos novos:

```bash
bash Scripts/capturar_ondas_gtkwave.sh \
 Simulacao/Sender/unit_20261210_01/005_ack_delay_sweep_s1/waveform.vcd \
 Simulacao/Sender/unit_20261210_01/005_ack_delay_sweep_s1/waveform.gtkw \
 /tmp/captura_sender_NOVO_ID
bash Scripts/renderizar_exportacao_gtkwave.sh \
 /tmp/captura_sender_NOVO_ID/waveform.ps \
 /tmp/captura_sender_NOVO_ID/waveform_export
```

O compositor e D-Bus sao temporarios e privados. Os scripts encerram somente o
compositor que criaram. A simulacao automatizada nao depende desses recursos:
`test_all` executa inteiramente sem GUI.

## Graficos derivados diretamente dos VCDs

Os cinco recortes abaixo sao graficos produzidos por matplotlib a partir dos
eventos reais, **nao capturas do GTKWave**. Os titulos e JSONs deixam essa origem
explicita. Cada JSON registra SHA-256 do VCD e das imagens, aliases, unidade de
tempo, intervalo e valores de todos os sinais. X/Z sao preservados; valores
anteriores ao primeiro evento sao marcados como nao definidos. Nao ha
interpolacao entre estados digitais.

| Figura | Intervalo (ns) | O que observar |
|---|---:|---|
| [Sender: handshake](Plots/sender_handshake.png) | 380–900 | Captura termina em 16; DATA_LINK e carregado antes de REQ e permanece durante REQ/ACK. O contador so avanca depois de ACK baixo. |
| [Receiver: backpressure](Plots/receiver_backpressure.png) | 1905–4995 | RX_DONE apos ultima recepcao; OUT_VALID e DATA_OUT retidos enquanto OUT_READY=0; 16 aceitacoes antes de OUT_DONE. |
| [Integracao nominal](Plots/integracao_nominal.png) | 0–6460,001 | Captura, dezesseis handshakes, recepcao integral e leitura externa. |
| [Reset: B libera primeiro](Plots/integracao_reset_b_primeiro.png) | 0–700 | Na liberacao dirigida, reset_receiver cai em 292,001 ns e reset_sender em 420,001 ns; nenhuma saida antiga fica valida. |
| [Reset nas quatro fases](Plots/integracao_reset_handshake.png) | 0–9280,001 | Quatro operacoes parciais canceladas por reset, seguidas por uma transacao completa. |

SVG e JSON correspondentes estao na mesma pasta `Plots`, com o mesmo prefixo.
Estados muito estreitos usam o codigo numerico para evitar sobreposicao de
rotulos; nomes completos e intervalos continuam no JSON.

Exemplo de reproducao, em Windows ou Linux com matplotlib ja disponivel:

```bash
python Scripts/plotar_formas_onda.py \
 --vcd Simulacao/Sender/unit_20261210_01/005_ack_delay_sweep_s1/waveform.vcd \
 --bench sender --output-prefix /tmp/sender_handshake_NOVO_ID \
 --start-ns 380 --end-ns 900
```

Os scripts recusam sobrescrever saidas. Os VCDs completos e os checks
autochecaveis, documentados na [matriz de testes](../../Verificacao/unit_20261210_01/MATRIZ_TESTES.md),
sao a evidencia principal de aprovacao; imagens isoladas nao comprovam toda a
regressao nem ausencia fisica de metastabilidade.
