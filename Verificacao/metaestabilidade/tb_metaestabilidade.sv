`timescale 1ns/1ps
// Etapa 4e - Emulacao de resolucao metaestavel do 1o FF de cada cdc_sync.
// Somente verificacao; nao sintetizavel. NAO altera RTL: usa force/release
// hierarquico em dut.u_req_sync.sync_ff1 e dut.u_ack_sync.sync_ff1.
//
// Modelo: janela de abertura simetrica de largura W (ps) em torno de cada
// borda de subida do clock DESTINO do sincronizador.
//  - Janela de setup: ASYNC_IN mudou ate W antes da borda (ou seja, o FF
//    "amostrou" o valor novo). Com probabilidade (100-P_NEW)% o FF resolve
//    para o valor ANTIGO (force sync_ff1 = antigo) -> propagacao +1 ciclo.
//  - Janela de hold: ASYNC_IN mudou ate W depois da borda, incluindo bordas
//    coincidentes (mesmo instante). Com probabilidade P_NEW% o FF resolve
//    para o valor NOVO (force sync_ff1 = novo logo apos a mudanca).
// O valor forcado e sempre 0 ou 1 (nunca X). Fora da janela, nada e tocado.
//
// Plusargs: +SEED=n +TA_PS=n +TB_PS=n +PHA_PS=n +PHB_PS=n +WIN_PCT=n
//           +P_NEW=n (0..100) +RDY=n (0 sempre pronto, 1 aleatorio)
//           +STRICT_SYNC=0 (so no autoteste com mutante de 1 FF)
module tb_metaestabilidade;
  logic CLK_A=0, CLK_B=0, RESET=1;
  logic [15:0] DATA_IN=0;
  logic IN_VALID=0, OUT_READY=0;
  wire IN_READY, RX_DONE, OUT_VALID, OUT_DONE;
  wire [15:0] DATA_OUT;
  handshake_top dut(.*);

  integer seed=1, ta_ps=10000, tb_ps=15000, pha_ps=0, phb_ps=0;
  integer win_pct=25, p_new=50, rdy_mode=1, strict_sync=1;
  integer rng;                       // estado do $random (deterministico)
  realtime ta=10.0, tb=15.0, win_a=0.0, win_b=0.0; // em ns
  bit started=0, finished=0;

  logic [15:0] expected [0:15];
  integer accepted=0, captured=0, delivered=0, checks=0;
  integer proto_state=0, proto_cycles=0, proto_events=0;
  realtime last_progress=0.0;

  task automatic fail(input string msg);
    begin
      $display("FAIL SEED=%0d TA_PS=%0d TB_PS=%0d PHA_PS=%0d PHB_PS=%0d WIN_PCT=%0d P_NEW=%0d RDY=%0d T=%0.3f ns: %s",
               seed,ta_ps,tb_ps,pha_ps,phb_ps,win_pct,p_new,rdy_mode,$realtime,msg);
      $display("DIAG req=%b req_ff1=%b req_sync_b=%b ack=%b ack_ff1=%b ack_sync_a=%b snd_state=%0d rcv_state=%0d accepted=%0d captured=%0d delivered=%0d proto_cycles=%0d proto_state=%0d RX_DONE=%b OUT_DONE=%b",
               dut.req,dut.u_req_sync.sync_ff1,dut.req_sync_b,dut.ack,dut.u_ack_sync.sync_ff1,dut.ack_sync_a,
               dut.u_sender.state,dut.u_receiver.state,accepted,captured,delivered,proto_cycles,proto_state,RX_DONE,OUT_DONE);
      $display("TB_RESULT status=FAIL");
      $fatal(1,"tb_metaestabilidade: falha");
    end
  endtask
  task automatic check(input bit cond, input string msg);
    begin checks=checks+1; if(cond!==1'b1) fail(msg); end
  endtask
  function automatic integer coin_pct(); // 0..99
    integer r; begin r=$random(rng); if(r<0) r=-r; coin_pct=r%100; end
  endfunction

  // ---------------------------------------------------------------------
  // Injetor de metaestabilidade (uma instancia por sincronizador).
  //   N = prefixo, P = caminho da instancia cdc_sync, W = janela (ns)
  // ---------------------------------------------------------------------
`define META_INJ(N, P, W)                                                         \
  realtime N``_last_edge=-1.0e9, N``_tchg=-1.0e9;                                 \
  integer  N``_edges=0, N``_in_chg=0, N``_out_chg=0;                              \
  integer  N``_setup_ev=0, N``_setup_old=0, N``_hold_ev=0, N``_hold_new=0;        \
  integer  N``_coinc=0, N``_lat0=0, N``_lat1=0, N``_lat2=0, N``_lat3=0, N``_latx=0;\
  integer  N``_meta_to_fsm=0;                                                     \
  integer  N``_chg_edge=0, N``_event_edge=-1;                                     \
  logic    N``_old;                                                               \
  always @(posedge P.CLK) begin                                                   \
    N``_last_edge = $realtime;                                                    \
    N``_edges = N``_edges + 1;                                                    \
    N``_old = P.sync_ff1; /* valor antes da borda (NBA ainda nao aplicado) */     \
    if (!P.RESET_SYNC && started && (P.ASYNC_IN !== N``_old) &&                   \
        ($realtime - N``_tchg) < W) begin                                         \
      N``_setup_ev = N``_setup_ev + 1;                                            \
      N``_event_edge = N``_edges;                                                 \
      if (coin_pct() >= p_new) begin /* resolve para o valor ANTIGO */            \
        N``_setup_old = N``_setup_old + 1;                                        \
        if (N``_old) force P.sync_ff1 = 1'b1; else force P.sync_ff1 = 1'b0;       \
        #0.001 release P.sync_ff1;                                                \
      end                                                                         \
    end                                                                           \
  end                                                                             \
  always @(P.ASYNC_IN) if (started) begin                                         \
    N``_tchg = $realtime;                                                         \
    N``_in_chg = N``_in_chg + 1;                                                  \
    N``_chg_edge = N``_edges;                                                     \
    N``_event_edge = -1;                                                          \
    check(N``_in_chg - N``_out_chg <= 1,                                          \
        `"N: entrada mudou de novo antes da saida sincronizada acompanhar`");     \
    if (!P.RESET_SYNC && ($realtime - N``_last_edge) < W) begin                   \
      N``_hold_ev = N``_hold_ev + 1;                                              \
      if ($realtime == N``_last_edge) N``_coinc = N``_coinc + 1;                  \
      N``_event_edge = N``_edges;                                                 \
      if (coin_pct() < p_new) begin /* resolve para o valor NOVO */               \
        N``_hold_new = N``_hold_new + 1;                                          \
        if (P.ASYNC_IN) force P.sync_ff1 = 1'b1; else force P.sync_ff1 = 1'b0;    \
        #0.001 release P.sync_ff1;                                                \
      end                                                                         \
    end                                                                           \
  end                                                                             \
  always @(P.SYNC_OUT) if (started) begin                                         \
    N``_out_chg = N``_out_chg + 1;                                                \
    check(N``_out_chg <= N``_in_chg,                                              \
        `"N: saida sincronizada mudou sem mudanca correspondente na entrada`");   \
    check(P.SYNC_OUT === N``_out_chg[0],                                          \
        `"N: valor da saida sincronizada fora de sequencia (glitch)`");           \
    case (N``_edges - N``_chg_edge)                                               \
      0: N``_lat0 = N``_lat0 + 1;                                                 \
      1: N``_lat1 = N``_lat1 + 1;                                                 \
      2: N``_lat2 = N``_lat2 + 1;                                                 \
      3: N``_lat3 = N``_lat3 + 1;                                                 \
      default: N``_latx = N``_latx + 1;                                           \
    endcase                                                                       \
    /* zero ciclos de resolucao: valor metaestavel visivel na FSM */              \
    if (N``_event_edge >= 0 && N``_edges == N``_event_edge)                       \
      N``_meta_to_fsm = N``_meta_to_fsm + 1;                                      \
  end

  `META_INJ(rq, dut.u_req_sync, win_b)
  `META_INJ(ak, dut.u_ack_sync, win_a)

  // ---------------------------------------------------------------------
  // Clocks
  // ---------------------------------------------------------------------
  initial begin
    if(!$value$plusargs("SEED=%d",seed)) seed=1;
    void'($value$plusargs("TA_PS=%d",ta_ps));
    void'($value$plusargs("TB_PS=%d",tb_ps));
    void'($value$plusargs("PHA_PS=%d",pha_ps));
    void'($value$plusargs("PHB_PS=%d",phb_ps));
    void'($value$plusargs("WIN_PCT=%d",win_pct));
    void'($value$plusargs("P_NEW=%d",p_new));
    void'($value$plusargs("RDY=%d",rdy_mode));
    void'($value$plusargs("STRICT_SYNC=%d",strict_sync));
    rng = seed*7919 + 17;
    ta = ta_ps/1000.0; tb = tb_ps/1000.0;
    win_a = ta*win_pct/100.0; win_b = tb*win_pct/100.0;
  end
  initial begin #0; #(pha_ps/1000.0); forever begin #(ta/2.0) CLK_A=~CLK_A; end end
  initial begin #0; #(phb_ps/1000.0); forever begin #(tb/2.0) CLK_B=~CLK_B; end end

  // ---------------------------------------------------------------------
  // Estimulos: entrada (dominio A) e OUT_READY (dominio B), na borda oposta
  // ---------------------------------------------------------------------
  always @(negedge CLK_A) if(started && !RESET) begin
    if(accepted<16) begin
      if(coin_pct() < 70) begin IN_VALID=1; DATA_IN=expected[accepted]; end
      else IN_VALID=0;
    end else IN_VALID=0;
  end
  always @(posedge CLK_A) if(started && !RESET && IN_VALID && IN_READY) accepted=accepted+1;

  always @(negedge CLK_B) if(started && !RESET)
    OUT_READY = (rdy_mode==0) ? 1'b1 : (coin_pct() < 60);

  // ---------------------------------------------------------------------
  // Verificadores
  // ---------------------------------------------------------------------
  // (1) Ordem ciclica dos 8 eventos de 4 fases, vistos nos fios reais e
  //     nas saidas sincronizadas que alimentam as FSMs.
  logic p_req=0, p_rqs=0, p_ack=0, p_aks=0;
  always @(dut.req or dut.req_sync_b or dut.ack or dut.ack_sync_a) if(started) begin
    integer ev, nchg;
    nchg = (dut.req!==p_req)+(dut.req_sync_b!==p_rqs)+(dut.ack!==p_ack)+(dut.ack_sync_a!==p_aks);
    if(nchg>1) fail("protocolo: mais de um sinal REQ/ACK mudou no mesmo instante");
    if(nchg==1) begin
      ev = -1;
      if(dut.req!==p_req)             ev = dut.req        ? 0 : 4;
      else if(dut.req_sync_b!==p_rqs) ev = dut.req_sync_b ? 1 : 5;
      else if(dut.ack!==p_ack)        ev = dut.ack        ? 2 : 6;
      else                            ev = dut.ack_sync_a ? 3 : 7;
      check(ev==proto_state, $sformatf("protocolo: evento %0d fora de ordem (esperado %0d; 0=REQ+ 1=REQs+ 2=ACK+ 3=ACKs+ 4=REQ- 5=REQs- 6=ACK- 7=ACKs-)",ev,proto_state));
      proto_events = proto_events+1;
      proto_state = (proto_state+1)%8;
      if(proto_state==0) proto_cycles = proto_cycles+1;
      last_progress = $realtime;
    end
    p_req=dut.req; p_rqs=dut.req_sync_b; p_ack=dut.ack; p_aks=dut.ack_sync_a;
  end
  always @(dut.req or dut.ack or dut.req_sync_b or dut.ack_sync_a)
    if(started) check(dut.req!==1'bx && dut.ack!==1'bx && dut.req_sync_b!==1'bx && dut.ack_sync_a!==1'bx,
                      "X em REQ/ACK ou nas saidas sincronizadas");

  // (2) Dados no instante da captura (bundled-data estavel) e na saida.
  always @(posedge CLK_B) if(started && !RESET) begin
    if(dut.u_receiver.state==3'd1 && dut.u_receiver.receive_count<16) begin
      check(dut.u_receiver.receive_count==captured, "captura: indice fora de ordem");
      check(dut.data_link===expected[captured],
            $sformatf("captura %0d: DATA_LINK=%h esperado=%h",captured,dut.data_link,expected[captured]));
      captured=captured+1; last_progress=$realtime;
    end
    if(OUT_VALID && OUT_READY) begin
      check(delivered<16, "saida: mais de 16 palavras");
      check(RX_DONE===1'b1, "saida: OUT_VALID antes de RX_DONE");
      check(DATA_OUT===expected[delivered],
            $sformatf("saida %0d: DATA_OUT=%h esperado=%h",delivered,DATA_OUT,expected[delivered]));
      delivered=delivered+1; last_progress=$realtime;
    end
  end

  // (3) RX_DONE / OUT_DONE
  always @(RX_DONE) if(started) begin
    check(RX_DONE===1'b1, "RX_DONE caiu ou ficou X");
    check(captured==16 && dut.u_receiver.receive_count==16, "RX_DONE subiu antes de 16 capturas");
    check(dut.req_sync_b===1'b0, "RX_DONE subiu com REQ sincronizado alto");
  end
  always @(OUT_DONE) if(started) begin
    check(OUT_DONE===1'b1, "OUT_DONE caiu ou ficou X");
    check(delivered==16 && RX_DONE===1'b1, "OUT_DONE subiu antes de 16 entregas");
  end

  // (4) Travamento: nenhum progresso por 64 ciclos do clock mais lento.
  always begin
    wait(started);
    #((ta>tb ? ta : tb)*8.0);
    if(started && !finished && ($realtime-last_progress) > 64.0*(ta>tb ? ta : tb))
      fail("TIMEOUT: travamento (sem progresso em 64 ciclos do clock mais lento)");
  end

  // ---------------------------------------------------------------------
  // Sequencia
  // ---------------------------------------------------------------------
  initial begin : main
    integer i; realtime tmax;
    #0.0001;
    for(i=0;i<16;i=i+1) expected[i] = $random(rng);
    RESET=1; IN_VALID=0;
    repeat(4) @(posedge CLK_A); repeat(4) @(posedge CLK_B);
    @(negedge CLK_A); RESET=0;
    repeat(4) @(posedge CLK_A); repeat(4) @(posedge CLK_B);
    started=1; last_progress=$realtime;
    $display("TB_START SEED=%0d TA_PS=%0d TB_PS=%0d PHA_PS=%0d PHB_PS=%0d WIN_PCT=%0d P_NEW=%0d RDY=%0d",
             seed,ta_ps,tb_ps,pha_ps,phb_ps,win_pct,p_new,rdy_mode);
    tmax = 4000.0*(ta+tb);
    fork
      begin wait(OUT_DONE===1'b1); end
      begin #(tmax); fail("TIMEOUT global: transferencia nao terminou"); end
    join_any
    disable fork;
    repeat(8) @(posedge CLK_A); repeat(8) @(posedge CLK_B);
    finished=1;
    check(accepted==16 && captured==16 && delivered==16, "contagens finais != 16");
    check(proto_cycles==16 && proto_state==0, $sformatf("protocolo: %0d ciclos completos (esperado 16), fase %0d",proto_cycles,proto_state));
    check(RX_DONE===1 && OUT_DONE===1 && OUT_VALID===0, "RX_DONE/OUT_DONE/OUT_VALID finais incorretos");
    check(dut.u_sender.state==3'd5 && IN_READY===1'b0, "Sender nao terminou em S_DONE");
    check(dut.u_receiver.state==3'd5, "Receiver nao terminou em R_DONE");
    // Propriedade do sincronizador de 2 FF: todo evento metaestavel tem pelo
    // menos 1 ciclo inteiro para resolver antes de chegar a FSM, e a latencia
    // fica em 1..3 bordas. STRICT_SYNC=0 so e usado no autoteste com mutante.
    if(strict_sync) begin
      check(rq_lat0==0 && ak_lat0==0 && rq_latx==0 && ak_latx==0, "latencia de sincronizacao fora de 1..3 bordas");
      check(rq_meta_to_fsm==0 && ak_meta_to_fsm==0, "valor metaestavel chegou a FSM sem ciclo de resolucao");
    end
    $display("TB_STATS req: in=%0d out=%0d setup_ev=%0d setup_old=%0d hold_ev=%0d hold_new=%0d coinc=%0d lat0=%0d lat1=%0d lat2=%0d lat3=%0d latx=%0d meta_to_fsm=%0d",
             rq_in_chg,rq_out_chg,rq_setup_ev,rq_setup_old,rq_hold_ev,rq_hold_new,rq_coinc,rq_lat0,rq_lat1,rq_lat2,rq_lat3,rq_latx,rq_meta_to_fsm);
    $display("TB_STATS ack: in=%0d out=%0d setup_ev=%0d setup_old=%0d hold_ev=%0d hold_new=%0d coinc=%0d lat0=%0d lat1=%0d lat2=%0d lat3=%0d latx=%0d meta_to_fsm=%0d",
             ak_in_chg,ak_out_chg,ak_setup_ev,ak_setup_old,ak_hold_ev,ak_hold_new,ak_coinc,ak_lat0,ak_lat1,ak_lat2,ak_lat3,ak_latx,ak_meta_to_fsm);
    $display("TB_RESULT status=PASS checks=%0d end_ns=%0.3f",checks,$realtime);
    $finish;
  end
endmodule
