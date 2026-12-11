# Figuras das formas de onda

Geradas por `Scripts/gerar_figuras_ondas.py` a partir dos VCDs preservados em `Simulacao/etapa2_reg_02/` (nenhuma simulação nova). Para gerar de novo:

```bash
python Scripts/gerar_figuras_ondas.py
```

Cada janela de tempo é escolhida pelo próprio script a partir dos eventos do VCD (subida de REQ, RX_DONE, RESET etc.). As linhas tracejadas laranja marcam esses eventos. Trechos vermelhos indicam valor indefinido (x) antes do reset.

Este arquivo é gerado pelo script; não edite à mão.

## 1. Visão geral: captura das 16 palavras, 16 handshakes REQ/ACK e leitura externa

![Visão geral: captura das 16 palavras, 16 handshakes REQ/ACK e leitura externa](onda_01_nominal_visao_geral.png)

**Caso:** `003_nominal_complete_s1_a20_b30_p0_7`

Transação completa nos clocks nominais (CLK_A 20 ns, CLK_B 30 ns). Mostra a ordem das fases: captura em CLK_A (capture_count 0→16), 16 ciclos REQ/ACK (transfer_count e receive_count), RX_DONE só depois da 16ª palavra, leitura externa (output_count) e OUT_DONE no final.

## 2. Captura das palavras de entrada (IN_VALID && IN_READY na borda de CLK_A)

![Captura das palavras de entrada (IN_VALID && IN_READY na borda de CLK_A)](onda_02_captura_entrada.png)

**Caso:** `003_nominal_complete_s1_a20_b30_p0_7`

Após a liberação sincronizada de reset_sender, IN_READY sobe e cada borda de CLK_A com IN_VALID e IN_READY altos captura uma palavra e incrementa capture_count. Na 16ª captura IN_READY cai e o Sender passa para LOAD.

## 3. Um handshake REQ/ACK de quatro fases com sincronizadores de 2 FF (palavra 3)

![Um handshake REQ/ACK de quatro fases com sincronizadores de 2 FF (palavra 3)](onda_03_handshake_quatro_fases.png)

**Caso:** `003_nominal_complete_s1_a20_b30_p0_7`

data_link é carregado em LOAD e só depois REQ sobe (bundled-data). REQ passa por ff1→ff2 em CLK_B antes de o Receiver capturar e subir ACK; ACK passa por ff1→ff2 em CLK_A antes de o Sender baixar REQ. data_link permanece estável durante as quatro fases.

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

Enquanto OUT_VALID está alto e OUT_READY baixo, DATA_OUT e OUT_VALID permanecem estáveis e output_count não avança. A palavra só é trocada depois da borda com OUT_READY alto.

## 8. Reset: assertion assíncrona e liberação sincronizada separadamente em cada domínio

![Reset: assertion assíncrona e liberação sincronizada separadamente em cada domínio](onda_08_reset_inicial.png)

**Caso:** `001_reset_initial_s1_a20_b30_p0_7`

Depois que RESET desce, cada reset_sync desloca 0 por dois FF no próprio clock. reset_sender e reset_receiver são liberados em instantes diferentes, cada um alinhado ao seu clock.

## 9. Reset assíncrono em cada fase do handshake REQ/ACK

![Reset assíncrono em cada fase do handshake REQ/ACK](onda_09_reset_durante_handshake.png)

**Caso:** `011_reset_during_handshake_s1_a20_b30_p0_7`

O teste aplica RESET em cada uma das quatro fases do handshake. Em todas, RESET alto zera reset_sender e reset_receiver na hora, sem esperar borda de clock: REQ, ACK, estados e contadores voltam ao início, e depois da liberação o Sender volta a aceitar palavras.

## 10. Handshake com CLK_A muito mais rápido (6 ns) que CLK_B (38 ns)

![Handshake com CLK_A muito mais rápido (6 ns) que CLK_B (38 ns)](onda_10_clk_a_rapido.png)

**Caso:** `007_clk_a_faster_s1_a6_b38_p0_7`

Com o Sender rápido, ele espera vários ciclos de CLK_A por ACK sincronizado; o protocolo não depende da relação entre os clocks.

## 11. Handshake com CLK_B muito mais rápido (6 ns) que CLK_A (46 ns)

![Handshake com CLK_B muito mais rápido (6 ns) que CLK_A (46 ns)](onda_11_clk_b_rapido.png)

**Caso:** `008_clk_b_faster_s1_a46_b6_p0_1`

Com o Receiver rápido, ele espera vários ciclos de CLK_B pela descida de REQ; data_link continua estável durante todo o ciclo.
