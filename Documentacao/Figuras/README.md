# Figuras das formas de onda

Geradas por `Scripts/gerar_figuras_ondas.py` a partir dos VCDs preservados em `Simulacao/etapa2_reg_02/` (nenhuma simulação nova). Para gerar de novo:

```bash
python Scripts/gerar_figuras_ondas.py
```

Cada janela de tempo é escolhida pelo próprio script a partir dos eventos do VCD (subida de REQ, RX_DONE, RESET etc.). As linhas tracejadas laranja marcam esses eventos. Trechos vermelhos indicam valor indefinido (x) antes do reset. Nos painéis de zoom o eixo está em ps.

**Dependência:** Python 3.9+ e matplotlib (`pip install matplotlib`; testado com Python 3.14 e matplotlib 3.11.2).

**Natureza da evidência.** As figuras são renderizadas por este script a partir dos VCDs; não são capturas do GTKWave. O GTKWave abre os mesmos VCDs (cada caso tem `waveform.vcd` e `.gtkw` em `Simulacao/etapa2_reg_02/`) e é a ferramenta indicada para inspeção interativa. O leitor de VCD do script guarda só o último valor de cada sinal por instante, então glitches de atraso zero no mesmo timestamp não aparecem. Os valores das figuras foram conferidos contra os VCDs.

**Limites.** Todas as figuras vêm da seed 1 e de simulação RTL com atraso zero. Elas ilustram o comportamento funcional e a ordem dos eventos; não substituem análise de CDC/temporização e não provam ausência de metaestabilidade. Não há figura do cenário `ratio_phase_sweep` (fases relativas dos clocks com bordas quase coincidentes); ele é coberto só pelo regressivo.

Este arquivo é gerado pelo script; não edite à mão.

## 1. Visão geral: captura das 16 palavras, 16 handshakes REQ/ACK e leitura externa

![Visão geral: captura das 16 palavras, 16 handshakes REQ/ACK e leitura externa](onda_01_nominal_visao_geral.png)

**Caso:** `003_nominal_complete_s1_a20_b30_p0_7`

Transação completa nos clocks nominais (CLK_A 20 ns, CLK_B 30 ns). Mostra a ordem das fases: captura em CLK_A (capture_count 0→16), 16 ciclos REQ/ACK (transfer_count e receive_count), RX_DONE só depois da 16ª palavra, leitura externa (output_count) e OUT_DONE no final. Os estados das FSMs ficam de fora desta visão geral (são fatias ilegíveis nesta escala; aparecem nas figuras 2 a 5). Perto do fim, IN_VALID sobe de novo com IN_READY=0: é uma oferta extra do testbench depois de OUT_DONE, que não é aceita (capture_count permanece 16).

## 2. Captura das palavras de entrada (IN_VALID && IN_READY na borda de CLK_A)

![Captura das palavras de entrada (IN_VALID && IN_READY na borda de CLK_A)](onda_02_captura_entrada.png)

**Caso:** `003_nominal_complete_s1_a20_b30_p0_7`

Após a liberação sincronizada de reset_sender, IN_READY sobe e cada borda de CLK_A com IN_VALID e IN_READY altos captura uma palavra e incrementa capture_count. Na 16ª captura IN_READY cai e o Sender passa para LOAD.

## 3. Um handshake REQ/ACK de quatro fases com sincronizadores de 2 FF (palavra 3)

![Um handshake REQ/ACK de quatro fases com sincronizadores de 2 FF (palavra 3)](onda_03_handshake_quatro_fases.png)

**Caso:** `003_nominal_complete_s1_a20_b30_p0_7`

data_link é carregado em LOAD e só depois REQ sobe (bundled-data). REQ passa por ff1→ff2 em CLK_B antes de o Receiver capturar e subir ACK; ACK passa por ff1→ff2 em CLK_A antes de o Sender baixar REQ. data_link permanece estável durante as quatro fases. A figura mostra só o handshake da palavra 3; a estabilidade de data_link nas 16 palavras foi checada no testbench e nos VCDs (16 subidas de REQ, sem mudança de data_link com REQ=1), não é visível aqui.

## 4. Último handshake, RX_DONE e início da leitura externa

![Último handshake, RX_DONE e início da leitura externa](onda_04_rx_done.png)

**Caso:** `003_nominal_complete_s1_a20_b30_p0_7`

RX_DONE só sobe depois que a 16ª palavra é recebida (receive_count=16). Em seguida o Receiver apresenta a primeira palavra em DATA_OUT com OUT_VALID.

## 5. Fim da leitura externa e OUT_DONE

![Fim da leitura externa e OUT_DONE](onda_05_out_done.png)

**Caso:** `003_nominal_complete_s1_a20_b30_p0_7`

Cada borda de CLK_B com OUT_VALID e OUT_READY altos entrega uma palavra. OUT_DONE sobe após a aceitação da 16ª palavra e permanece alto; RX_DONE continua alto até o reset.

## 6. Espera na entrada: IN_VALID inativo entre palavras

![Espera na entrada: IN_VALID inativo entre palavras](onda_06_in_valid_inativo.png)

**Caso:** `004_input_valid_gaps_s1_a20_b30_p0_7`

Com IN_VALID baixo nenhuma palavra é capturada e capture_count não avança, mesmo com IN_READY alto. A captura só ocorre nas bordas com IN_VALID && IN_READY.

## 7. Espera na saída: OUT_READY inativo (backpressure)

![Espera na saída: OUT_READY inativo (backpressure)](onda_07_out_ready_inativo.png)

**Caso:** `006_backpressure_stability_s1_a20_b30_p0_7`

A janela mostra a espera inteira, de OUT_VALID↑ até a aceitação: enquanto OUT_VALID está alto e OUT_READY baixo, DATA_OUT e OUT_VALID permanecem estáveis e output_count não avança. A palavra só é trocada depois da borda com OUT_READY alto. Painel de baixo: zoom na aceitação, onde se vê a troca de palavra e o avanço de output_count. Lacuna declarada: nos VCDs preservados (casos 005/006, 025/026, 045/046) OUT_READY tem sempre o mesmo padrão, uma única espera dirigida de 3015 ns; a seed só muda os dados (figura 15, seed 7), então não há VCD com outro padrão de OUT_READY.

## 8. Reset: assertion assíncrona (zoom em t = 0) e liberação sincronizada separada em cada domínio

![Reset: assertion assíncrona (zoom em t = 0) e liberação sincronizada separada em cada domínio](onda_08_reset_inicial.png)

**Caso:** `001_reset_initial_s1_a20_b30_p0_7`

Painel da esquerda: depois que RESET desce, cada reset_sync desloca 0 por dois FF no próprio clock; reset_sender e reset_receiver são liberados em instantes diferentes, cada um alinhado ao seu clock. A faixa amarela é intencional: neste cenário o testbench para CLK_B de propósito (`unequal_release`, `run_b=0` em `reset_epoch` de `tb_handshake.sv`) para provar a liberação desigual; não é defeito de clock. Painel da direita (zoom em 0 a 300 ps): RESET sobe em 1 ps, antes de qualquer borda de clock, e os FF e reset_sender/reset_receiver vão a 1 no mesmo instante, o que mostra a assertion assíncrona.

## 9. Reset assíncrono durante o handshake REQ/ACK (4 pontos, com zoom e sincronizadores)

![Reset assíncrono durante o handshake REQ/ACK (4 pontos, com zoom e sincronizadores)](onda_09_reset_durante_handshake.png)

**Caso:** `011_reset_during_handshake_s1_a20_b30_p0_7`

O testbench sobe RESET 123 ps depois de cada evento do handshake (fase 1: REQ↑; fase 2: ACK↑ com REQ=1; fase 3: REQ↓ com ACK=1; fase 4: ACK↓, com REQ=0, ou seja, o handshake já terminou e o reset cai na fronteira entre dois handshakes). Como 123 ps é minúsculo frente ao período dos clocks, cada fase tem um painel de contexto (centenas de ns) e um zoom de ±400 ps em que se vê o evento, o RESET↑ e, no mesmo instante, REQ, ACK, os FF dos sincronizadores (req_sync e ack_sync), estados e contadores indo a 0, sem esperar borda de clock. Depois da liberação o Sender volta a aceitar palavras (ver `restart_after_reset`, figura 13).

## 10. Handshake com CLK_A muito mais rápido (6 ns) que CLK_B (38 ns)

![Handshake com CLK_A muito mais rápido (6 ns) que CLK_B (38 ns)](onda_10_clk_a_rapido.png)

**Caso:** `007_clk_a_faster_s1_a6_b38_p0_7`

Com o Sender rápido, ele espera vários ciclos de CLK_A por ACK sincronizado; o protocolo não depende da relação entre os clocks. Mostra só a palavra 3; as demais 15 palavras estão no VCD e nas checagens do testbench.

## 11. Handshake com CLK_B muito mais rápido (6 ns) que CLK_A (46 ns)

![Handshake com CLK_B muito mais rápido (6 ns) que CLK_A (46 ns)](onda_11_clk_b_rapido.png)

**Caso:** `008_clk_b_faster_s1_a46_b6_p0_1`

Com o Receiver rápido, ele espera vários ciclos de CLK_B pela descida de REQ; data_link continua estável durante todo o ciclo. Mostra só a palavra 3; as demais 15 palavras estão no VCD e nas checagens do testbench.

## 12. Reset durante a leitura externa: RX_DONE, OUT_VALID e contadores limpos pelo RESET

![Reset durante a leitura externa: RX_DONE, OUT_VALID e contadores limpos pelo RESET](onda_12_reset_durante_saida.png)

**Caso:** `012_reset_during_output_s1_a20_b30_p0_7`

Dois resets intermediários do cenário `reset_during_output`, aplicados com RX_DONE=1 e OUT_VALID=1 (saída em andamento, OUT_DONE ainda 0; no 1º reset nenhuma palavra foi aceita, output_count=0, no 2º já foram aceitas 7). Em cada um, no instante do RESET (zoom de ±400 ps), RX_DONE e OUT_VALID caem, receiver/sender voltam ao estado inicial e receive_count, output_count, capture_count e transfer_count voltam a 0. O RESET sobe 123 ps depois de uma borda de descida de CLK_A; a limpeza é assíncrona.

## 13. Reset depois do fim: RX_DONE e OUT_DONE persistem até o RESET, que os limpa; nova transação completa

![Reset depois do fim: RX_DONE e OUT_DONE persistem até o RESET, que os limpa; nova transação completa](onda_13_restart_apos_reset.png)

**Caso:** `018_restart_after_reset_s1_a20_b30_p0_7`

Cenário `restart_after_reset`. Painel de cima: RX_DONE e OUT_DONE ficaram em 1 desde o fim da primeira transação e só caem no RESET (a persistência até o reset, afirmada nas figuras 4 e 5, fica demonstrada aqui). Painel de baixo: depois do reset o sistema refaz captura, 16 handshakes e leitura, e RX_DONE/OUT_DONE sobem de novo.

## 14. Reset durante a captura das palavras de entrada: capture_count volta a zero

![Reset durante a captura das palavras de entrada: capture_count volta a zero](onda_14_reset_durante_captura.png)

**Caso:** `010_reset_during_capture_s1_a20_b30_p0_7`

RESET aplicado no meio da captura (capture_count=7): no instante do RESET (zoom), IN_READY cai e capture_count volta a 0; o Sender já estava em CAPTURE e permanece nele. Depois da liberação sincronizada IN_READY sobe e a captura recomeça do zero.

## 15. Espera na saída (backpressure) com outros dados (seed 7)

![Espera na saída (backpressure) com outros dados (seed 7)](onda_15_out_ready_inativo_seed7.png)

**Caso:** `026_backpressure_stability_s7_a20_b30_p0_7`

Mesma verificação da figura 7 com os dados da seed 7 (caso 026). O padrão de OUT_READY é o mesmo (espera dirigida de 3015 ns): a seed muda os dados, não este padrão. Janela da espera inteira, de OUT_VALID↑ até a aceitação, e zoom na aceitação. DATA_OUT e OUT_VALID ficam estáveis enquanto OUT_READY está baixo.
