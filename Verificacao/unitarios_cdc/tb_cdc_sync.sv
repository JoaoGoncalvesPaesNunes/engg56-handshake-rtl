`timescale 1ns/1ps
`default_nettype none

// Unitario do cdc_sync: latencia de 2 flancos de CLK destino, nivel estavel,
// pulso de 1 ciclo, mudanca em fase arbitraria, reset assincrono, sem X.
// Autochecante: $fatal ao primeiro erro; imprime PASS ao final.
module tb_cdc_sync;
  logic CLK = 1'b0;
  logic RESET_SYNC = 1'b0;
  logic ASYNC_IN = 1'b0;
  wire  SYNC_OUT;
  integer checks = 0;
  bit watch = 1'b0;

  cdc_sync dut (.*);
  always #10 CLK = ~CLK;   // posedge em 10, 30, 50, ...

  task automatic ck(input bit c, input string m);
    checks++;
    if (!c) begin
      $display("FAIL: %s (t=%0t in=%b ff1=%b out=%b rst=%b)", m, $time,
               ASYNC_IN, dut.sync_ff1, SYNC_OUT, RESET_SYNC);
      $fatal(1, "tb_cdc_sync falhou");
    end
  endtask

  always @(SYNC_OUT or dut.sync_ff1 or dut.sync_ff2 or CLK or RESET_SYNC)
    if (watch) begin
      #0.01;
      ck((^{SYNC_OUT, dut.sync_ff1, dut.sync_ff2}) !== 1'bx, "X detectado");
    end

  // Muda ASYNC_IN 'off' ns apos um posedge; saida so muda apos o 2o flanco.
  task automatic change_and_check(input bit v, input real off);
    @(posedge CLK); #(off);
    ASYNC_IN = v;
    #0.1 ck(SYNC_OUT === !v, "saida nao pode mudar sem flanco");
    @(posedge CLK); #1 ck(SYNC_OUT === !v, "1o flanco: saida ainda no valor antigo");
    #8 ck(SYNC_OUT === !v, "antes do 2o flanco: saida ainda antiga");
    @(posedge CLK); #1 ck(SYNC_OUT === v, "2o flanco: saida deve refletir a entrada");
    repeat (3) begin @(posedge CLK); #1 ck(SYNC_OUT === v, "nivel estavel propagado"); end
  endtask

  integer k, n_high;
  initial begin
    // 1) Reset inicial assincrono (X -> 0), sem borda.
    #3 RESET_SYNC = 1'b1; watch = 1'b1;
    #0.1 ck(SYNC_OUT === 1'b0, "reset inicial: saida 0 de imediato");
    repeat (2) begin @(posedge CLK); #1 ck(SYNC_OUT === 1'b0, "reset ativo: saida 0"); end
    @(posedge CLK); #3 RESET_SYNC = 1'b0;
    repeat (3) begin @(posedge CLK); #1 ck(SYNC_OUT === 1'b0, "entrada 0 estavel: saida 0"); end

    // 2) Latencia de 2 flancos para subida e descida, em fases variadas
    //    (de 0.5 ns ate 1 ns antes do flanco, passo 0.5 ns).
    for (k = 1; k <= 38; k++) begin
      change_and_check(1'b1, k * 0.5);
      change_and_check(1'b0, (39 - k) * 0.5);
    end

    // 3) Pulso de exatamente 1 ciclo de CLK (cobre um unico flanco).
    @(posedge CLK); #5 ASYNC_IN = 1'b1;
    @(posedge CLK); #1 ck(SYNC_OUT === 1'b0, "pulso: 0 apos o flanco que amostra");
    #4 ASYNC_IN = 1'b0;
    n_high = 0;
    repeat (4) begin
      @(posedge CLK); #1;
      if (SYNC_OUT === 1'b1) n_high++;
      if (n_high == 1 && SYNC_OUT === 1'b1)
        ck(dut.sync_ff1 === 1'b0, "pulso: ff1 ja deve ter voltado a 0");
    end
    ck(n_high == 1, "pulso de 1 ciclo deve gerar exatamente 1 ciclo de saida");
    // ordem exata: bordas E, E+1 (saida=1), E+2 (saida=0)
    @(posedge CLK); #5 ASYNC_IN = 1'b1;
    @(posedge CLK); #5 ASYNC_IN = 1'b0;
    @(posedge CLK); #1 ck(SYNC_OUT === 1'b1, "pulso: saida 1 no 2o flanco");
    @(posedge CLK); #1 ck(SYNC_OUT === 1'b0, "pulso: saida volta a 0 no 3o flanco");

    // 4) Reset assincrono com saida em 1 e entrada em 1.
    change_and_check(1'b1, 5.0);
    @(posedge CLK); #5 RESET_SYNC = 1'b1;
    #0.1 ck(SYNC_OUT === 1'b0 && dut.sync_ff1 === 1'b0 && dut.sync_ff2 === 1'b0,
            "reset limpa os 2 FFs de imediato");
    repeat (3) begin @(posedge CLK); #1 ck(SYNC_OUT === 1'b0, "reset domina entrada=1"); end
    @(posedge CLK); #5 RESET_SYNC = 1'b0;
    @(posedge CLK); #1 ck(SYNC_OUT === 1'b0, "pos-reset: 1o flanco ainda 0");
    @(posedge CLK); #1 ck(SYNC_OUT === 1'b1, "pos-reset: 2o flanco propaga 1");

    // 5) Reset deve limpar ff1 (dado em transito nao pode vazar).
    change_and_check(1'b0, 5.0);
    @(posedge CLK); #5 ASYNC_IN = 1'b1;
    @(posedge CLK); #1 ck(dut.sync_ff1 === 1'b1 && SYNC_OUT === 1'b0, "ff1 capturou");
    #4 RESET_SYNC = 1'b1;
    #0.1 ck(dut.sync_ff1 === 1'b0, "reset limpa ff1");
    #2.9 ASYNC_IN = 1'b0;
    #1 RESET_SYNC = 1'b0;
    repeat (4) begin @(posedge CLK); #1 ck(SYNC_OUT === 1'b0, "dado em transito nao vaza apos reset"); end

    // 6) Reset assincrono como glitch de 1 ns com saida em 1.
    change_and_check(1'b1, 7.0);
    @(posedge CLK); #3 RESET_SYNC = 1'b1;
    #1 RESET_SYNC = 1'b0;
    #0.1 ck(SYNC_OUT === 1'b0, "glitch de reset zera a saida de imediato");
    @(posedge CLK); #1 ck(SYNC_OUT === 1'b0, "glitch de reset: 1o flanco");
    @(posedge CLK); #1 ck(SYNC_OUT === 1'b1, "glitch de reset: reidrata em 2 flancos");

    $display("PASS: tb_cdc_sync (%0d checks)", checks);
    $finish;
  end

  initial begin #20000; $display("FAIL: timeout"); $fatal(1, "timeout"); end
endmodule

`default_nettype wire
