`timescale 1ns/1ps
`default_nettype none

// Unitario do reset_sync: assertion assincrona imediata, liberacao somente
// apos 2 flancos de CLK, glitch, reassertion durante a liberacao, sem X.
// Autochecante: $fatal ao primeiro erro; imprime PASS ao final.
module tb_reset_sync;
  logic CLK = 1'b0;
  logic ASYNC_RESET = 1'b0;
  wire  SYNC_RESET;
  integer checks = 0;
  bit watch = 1'b0;

  reset_sync dut (.*);
  always #10 CLK = ~CLK;   // posedge em 10, 30, 50, ...

  task automatic ck(input bit c, input string m);
    checks++;
    if (!c) begin
      $display("FAIL: %s (t=%0t SYNC_RESET=%b ff1=%b ff2=%b)", m, $time,
               SYNC_RESET, dut.reset_ff1, dut.reset_ff2);
      $fatal(1, "tb_reset_sync falhou");
    end
  endtask

  // Sem X na saida nem nos FFs depois da primeira assertion.
  always @(SYNC_RESET or dut.reset_ff1 or dut.reset_ff2 or CLK or ASYNC_RESET)
    if (watch) begin
      #0.01;
      ck((^{SYNC_RESET, dut.reset_ff1, dut.reset_ff2}) !== 1'bx, "X detectado");
    end

  // Libera o reset 'off' ns depois de um posedge e exige a sequencia 1,1,0.
  task automatic release_and_check(input real off);
    @(posedge CLK); #(off);
    ASYNC_RESET = 1'b0;
    #0.1 ck(SYNC_RESET === 1'b1, "liberou sem clock (liberacao nao pode ser assincrona)");
    @(posedge CLK); #1;
    ck(SYNC_RESET === 1'b1, "ainda deve estar 1 apos o 1o flanco");
    #8 ck(SYNC_RESET === 1'b1, "ainda deve estar 1 antes do 2o flanco");
    @(posedge CLK); #1;
    ck(SYNC_RESET === 1'b0, "deve liberar apos o 2o flanco");
    repeat (3) begin @(posedge CLK); #1 ck(SYNC_RESET === 1'b0, "deve permanecer liberado"); end
  endtask

  task automatic assert_async(input real off);
    @(posedge CLK); #(off);
    ASYNC_RESET = 1'b1;
    #0.1 ck(SYNC_RESET === 1'b1, "assertion deve ser imediata, sem esperar CLK");
  endtask

  initial begin
    // 1) Assertion inicial (estado inicial X -> 1) sem depender de borda.
    #3 ASYNC_RESET = 1'b1; watch = 1'b1;
    #0.1 ck(SYNC_RESET === 1'b1, "assertion inicial imediata");
    repeat (3) begin @(posedge CLK); #1 ck(SYNC_RESET === 1'b1, "mantem 1 com reset ativo"); end

    // 2) Liberacao: 2 flancos, em varias fases (logo apos borda e 1ns antes).
    release_and_check(3.0);
    // 3) Assertion assincrona em varias fases, com saida em 0.
    assert_async(3.0);
    repeat (2) begin @(posedge CLK); #1 ck(SYNC_RESET === 1'b1, "mantem 1 no reset"); end
    release_and_check(19.0);        // libera 1 ns antes do flanco
    assert_async(12.0);             // fase de CLK baixo
    release_and_check(6.0);
    assert_async(0.5);              // logo apos o flanco
    release_and_check(10.0);

    // 4) Glitch curto (1 ns) entre flancos, saida em 0: deve capturar e levar 2 flancos.
    @(posedge CLK); #3 ASYNC_RESET = 1'b1;
    #1 ASYNC_RESET = 1'b0;
    #0.1 ck(SYNC_RESET === 1'b1, "glitch deve afirmar o reset de imediato");
    @(posedge CLK); #1 ck(SYNC_RESET === 1'b1, "glitch: 1 apos 1o flanco");
    @(posedge CLK); #1 ck(SYNC_RESET === 1'b0, "glitch: 0 apos 2o flanco");
    @(posedge CLK); #1 ck(SYNC_RESET === 1'b0, "glitch: permanece 0");

    // 5) Reassertion entre o 1o e o 2o flanco da liberacao.
    assert_async(3.0);
    @(posedge CLK); #3 ASYNC_RESET = 1'b0;      // 1 ns apos liberar
    @(posedge CLK); #1 ck(SYNC_RESET === 1'b1, "1o flanco da liberacao");
    #4 ASYNC_RESET = 1'b1;                      // reassert antes do 2o flanco
    #0.1 ck(SYNC_RESET === 1'b1, "reassert mantem 1");
    #2.9 ASYNC_RESET = 1'b0;
    @(posedge CLK); #1 ck(SYNC_RESET === 1'b1, "reassert: ainda 1 (ff1 foi reafirmado)");
    @(posedge CLK); #1 ck(SYNC_RESET === 1'b0, "reassert: libera so 2 flancos apos a nova liberacao");
    @(posedge CLK); #1 ck(SYNC_RESET === 1'b0, "reassert: permanece 0");

    // 6) Reassertion com reset ativo por varios ciclos sobre pulso longo, depois liberar.
    assert_async(5.0);
    repeat (5) @(posedge CLK);
    release_and_check(4.0);

    $display("PASS: tb_reset_sync (%0d checks)", checks);
    $finish;
  end

  initial begin #5000; $display("FAIL: timeout"); $fatal(1, "timeout"); end
endmodule

`default_nettype wire
