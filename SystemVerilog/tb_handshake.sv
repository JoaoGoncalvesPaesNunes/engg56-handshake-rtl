`timescale 1ns/1ps
// Testbench do projeto ENGG56. Somente verificacao; nao sintetizavel.
module tb_handshake;
  logic CLK_A=0, CLK_B=0, RESET=1;
  logic [15:0] DATA_IN=0;
  logic IN_VALID=0, OUT_READY=0;
  wire IN_READY, RX_DONE, OUT_VALID, OUT_DONE;
  wire [15:0] DATA_OUT;
  handshake_top dut(.*);

  string case_name="nominal_complete", vcd_path="waveform.vcd";
  integer seed=1, half_a=10, half_b=15, phase_a=0, phase_b=7;
  bit configured=0, run_a=1, run_b=1, ready_enable=0;
  integer ready_mode=0, epoch=0;
  integer accepted=0, captured=0, delivered=0, tx_completed=0;
  integer req_rises=0, ack_rises=0, cycles_completed=0;
  integer total_inputs=0,total_captures=0,total_outputs=0,completed_transactions=0;
  integer checks=0, resets=0, stall_checks=0, tested_hs_resets=0, tested_output_resets=0;
  integer a_edges=0,b_edges=0,launch_edge=-1,protocol_phase=0;
  integer reset_release_checks_a=0,reset_release_checks_b=0,reset_async_checks=0;
  integer reset_release_events_a=0,reset_release_events_b=0;
  integer reset_release_transition_checks_a=0,reset_release_transition_checks_b=0;
  integer reset_release_falls_a=0,reset_release_falls_b=0;
  integer release_edges_a=0,release_edges_b=0,release_epoch_a=-1,release_epoch_b=-1;
  integer directed_a_first_checks=0,directed_b_first_checks=0;
  integer cdc_functional_checks=0,control_reset_checks=0,protocol_cause_checks=0;
  integer req_ff_disagreements=0,ack_ff_disagreements=0;
  integer expected_hs_reset_phase=0,expected_output_reset_words=-1;
  integer measured_hs_resets=0,measured_output_resets=0;
  logic [3:0] measured_hs_reset_mask=4'b0000;
  bit release_pending_a=0,release_pending_b=0;
  realtime last_a_rise=-1.0,last_b_rise=-1.0,release_a_time=-1.0,release_b_time=-1.0;
  logic [15:0] expected [0:15];
  logic [15:0] locked_data=0;
  bit bus_locked=0;
  reg [31:0] input_rng=1,ready_rng=2;

  function automatic [31:0] rng_next(input [31:0] x);
    reg [31:0] y;
    begin y=x^(x<<13); y=y^(y>>17); rng_next=y^(y<<5); end
  endfunction
  function automatic [15:0] pattern(input integer index,input integer tag);
    reg [15:0] base;
    begin
      case(index)
        0:base=16'h0000;1:base=16'hffff;2:base=16'h8000;3:base=16'h0001;
        4:base=16'ha55a;5:base=16'h5aa5;6:base=16'h1234;7:base=16'hfedc;
        8:base=16'h00ff;9:base=16'hff00;10:base=16'h5555;11:base=16'haaaa;
        12:base=16'h7fff;13:base=16'h8001;14:base=16'h0f0f;default:base=16'hf0f0;
      endcase
      pattern=base ^ (tag*16'h0317) ^ (seed*16'h004d);
    end
  endfunction
  task automatic fail(input string message);
    begin
      $display("FAIL CASE=%s SEED=%0d TIME_NS=%0.3f %s",case_name,seed,$realtime,message);
      $display("DIAG_CONTEXT epoch=%0d CLK_A=%b CLK_B=%b RESET=%b reset_A=%b reset_B=%b protocol_phase=%0d",epoch,CLK_A,CLK_B,RESET,dut.reset_sender,dut.reset_receiver,protocol_phase);
      $display("DIAG_INTERFACES IN_VALID=%b IN_READY=%b DATA_IN=%h OUT_VALID=%b OUT_READY=%b DATA_OUT=%h RX_DONE=%b OUT_DONE=%b",IN_VALID,IN_READY,DATA_IN,OUT_VALID,OUT_READY,DATA_OUT,RX_DONE,OUT_DONE);
      $display("DIAG_SENDER FSM_actual=%0d next_actual=%0d valid_state_range=0..5 capture_expected=%0d capture_actual=%0d transfer_expected=%0d transfer_actual=%0d",dut.u_sender.state,dut.u_sender.next_state,accepted,dut.u_sender.capture_count,tx_completed,dut.u_sender.transfer_count);
      $display("DIAG_RECEIVER FSM_actual=%0d next_actual=%0d valid_state_range=0..5 receive_expected=%0d receive_actual=%0d output_expected=%0d output_actual=%0d",dut.u_receiver.state,dut.u_receiver.next_state,captured,dut.u_receiver.receive_count,delivered,dut.u_receiver.output_count);
      $display("DIAG_PROTOCOL REQ=%b ACK=%b REQ_SYNC=%b ACK_SYNC=%b req_rises=%0d ack_rises=%0d cycles=%0d sender_completed=%0d expected_complete_counts=16",dut.req,dut.ack,dut.req_sync_b,dut.ack_sync_a,req_rises,ack_rises,cycles_completed,tx_completed);
      $display("DIAG_SYNC REQ_FF1=%b REQ_FF2=%b receiver_REQ_SYNC=%b ACK_FF1=%b ACK_FF2=%b sender_ACK_SYNC=%b reset_A_FF1=%b reset_A_FF2=%b reset_B_FF1=%b reset_B_FF2=%b",dut.u_req_sync.sync_ff1,dut.u_req_sync.sync_ff2,dut.u_receiver.REQ_SYNC,dut.u_ack_sync.sync_ff1,dut.u_ack_sync.sync_ff2,dut.u_sender.ACK_SYNC,dut.u_reset_a.reset_ff1,dut.u_reset_a.reset_ff2,dut.u_reset_b.reset_ff1,dut.u_reset_b.reset_ff2);
      $display("DIAG_RELEASE edges_A=%0d edges_B=%0d pending_A=%b pending_B=%b release_epoch_A=%0d release_epoch_B=%0d last_release_A=%0.3f last_release_B=%0.3f",release_edges_a,release_edges_b,release_pending_a,release_pending_b,release_epoch_a,release_epoch_b,release_a_time,release_b_time);
      $display("DIAG_HELD_DATA active=%b expected_locked=%h actual_DATA_LINK=%h",bus_locked,locked_data,dut.data_link);
      // Uma referencia so existe para indices aceitos na epoca atual. Apos
      // reset/finalizacao, nao acessar expected[16] nem palavras ainda invalidas.
      if(delivered>=0 && delivered<16 && delivered<accepted)
        $display("DIAG_OUTPUT_DATA index=%0d expected=%h actual=%h OUT_VALID=%b",delivered,expected[delivered],DATA_OUT,OUT_VALID);
      else $display("DIAG_OUTPUT_DATA no_valid_reference index=%0d accepted=%0d actual=%h",delivered,accepted,DATA_OUT);
      if(captured>=0 && captured<16 && captured<accepted)
        $display("DIAG_NEXT_CAPTURE_DATA index=%0d expected=%h actual_DATA_LINK=%h receiver_state=%0d",captured,expected[captured],dut.data_link,dut.u_receiver.state);
      else $display("DIAG_NEXT_CAPTURE_DATA no_valid_reference index=%0d accepted=%0d actual_DATA_LINK=%h",captured,accepted,dut.data_link);
      $display("DIAG_NOTE snapshot_is_at_failure; model_counters_may_already_include_current_edge_while_RTL_waits_for_NBA");
      $display("TB_RESULT {\"case\":\"%s\",\"seed\":%0d,\"status\":\"FAIL\",\"accepted\":%0d,\"captured\":%0d,\"delivered\":%0d,\"checks\":%0d}",case_name,seed,accepted,captured,delivered,checks);
      $fatal(1,"Testbench autochecavel detectou falha");
    end
  endtask
  task automatic check(input logic condition,input string message);
    begin checks=checks+1; if(condition !== 1'b1) fail(message); end
  endtask

  initial begin
    CLK_A=0; wait(configured); #(phase_a);
    forever begin #(half_a); if(run_a) CLK_A=~CLK_A; else CLK_A=0; end
  end
  initial begin
    CLK_B=0; wait(configured); #(phase_b);
    forever begin #(half_b); if(run_b) CLK_B=~CLK_B; else CLK_B=0; end
  end

  // Todos os estimulos valid/ready/dados mudam na borda oposta a sua aceitacao.
  always @(negedge CLK_B) begin
    if(RESET || !ready_enable) OUT_READY=0;
    else begin
      ready_rng=rng_next(ready_rng);
      if(ready_mode==1) OUT_READY=(ready_rng[2:0]!=0 && ready_rng[4:3]!=0);
      else if(ready_mode==2) OUT_READY=((b_edges%29)>=21);
      // Para o reset dirigido: nenhuma oitava aceitacao pode ocorrer enquanto
      // a tarefa espera uma borda A para assertar RESET.
      else if(ready_mode==3) OUT_READY=(delivered<7);
      // Backpressure em todas as palavras: OUT_READY baixo 5 de cada 6 bordas.
      else if(ready_mode==4) OUT_READY=((b_edges%6)==0);
      else OUT_READY=1;
    end
  end

  // Reset externo encerra a epoca corrente; nao transfere seu scoreboard a proxima.
  always @(posedge RESET) begin
    // Mede a precondicao ANTES de apagar os contadores da epoca. A cobertura
    // representa a assertion real, nao somente o wait anterior da sequencia.
    if(configured && expected_hs_reset_phase!=0) begin
      case(expected_hs_reset_phase)
        1:check(dut.req===1 && dut.ack===0,"Reset handshake fase1: esperado REQ/ACK=10");
        2:check(dut.req===1 && dut.ack===1,"Reset handshake fase2: esperado REQ/ACK=11");
        3:check(dut.req===0 && dut.ack===1,"Reset handshake fase3: esperado REQ/ACK=01");
        4:check(dut.req===0 && dut.ack===0 && dut.u_sender.state==4 && dut.ack_sync_a===1,
                "Reset handshake fase4: esperado REQ/ACK=00, Sender aguarda ACK_SYNC baixo");
        default:fail("Fase de reset handshake invalida no estimulo");
      endcase
      measured_hs_resets=measured_hs_resets+1;
      measured_hs_reset_mask=measured_hs_reset_mask | (4'b0001 << (expected_hs_reset_phase-1));
      expected_hs_reset_phase=0;
    end
    if(configured && expected_output_reset_words>=0) begin
      check(delivered==expected_output_reset_words,
            $sformatf("Reset saida: esperado delivered=%0d obtido=%0d",expected_output_reset_words,delivered));
      check(OUT_VALID===1 && RX_DONE===1 && OUT_DONE===0,
            $sformatf("Reset saida: esperado VALID/RX_DONE/OUT_DONE=110 obtido=%b%b%b",OUT_VALID,RX_DONE,OUT_DONE));
      measured_output_resets=measured_output_resets+1;
      expected_output_reset_words=-1;
    end
    resets=resets+1; epoch=epoch+1;
    accepted=0; captured=0; delivered=0; tx_completed=0;
    req_rises=0; ack_rises=0; cycles_completed=0;
    protocol_phase=0; bus_locked=0; launch_edge=-1;
    release_pending_a=0; release_pending_b=0;
    release_edges_a=0; release_edges_b=0;
    release_epoch_a=-1; release_epoch_b=-1;
    release_a_time=-1.0; release_b_time=-1.0;
  end
  always @(negedge RESET) begin
    if(configured) begin
      release_pending_a=1; release_pending_b=1;
      release_edges_a=0; release_edges_b=0;
    end
  end
  always @(negedge dut.reset_sender) begin
    if(configured && !RESET) begin
      check(release_pending_a && release_edges_a==2,
            $sformatf("ResetA caiu: esperado 2 bordas locais, obtido=%0d epoca=%0d",release_edges_a,epoch));
      check(($realtime-last_a_rise)>-0.0001 && ($realtime-last_a_rise)<0.0001,
            $sformatf("ResetA liberado fora da subida A: agora=%0.3f ultima=%0.3f",$realtime,last_a_rise));
      reset_release_falls_a=reset_release_falls_a+1;
      release_epoch_a=epoch; release_a_time=$realtime;
    end
  end
  always @(negedge dut.reset_receiver) begin
    if(configured && !RESET) begin
      check(release_pending_b && release_edges_b==2,
            $sformatf("ResetB caiu: esperado 2 bordas locais, obtido=%0d epoca=%0d",release_edges_b,epoch));
      check(($realtime-last_b_rise)>-0.0001 && ($realtime-last_b_rise)<0.0001,
            $sformatf("ResetB liberado fora da subida B: agora=%0.3f ultima=%0.3f",$realtime,last_b_rise));
      reset_release_falls_b=reset_release_falls_b+1;
      release_epoch_b=epoch; release_b_time=$realtime;
    end
  end
  always @(posedge RESET) begin : monitor_reset_assincrono
    #0.010;
    if(configured && RESET) begin
      reset_async_checks=reset_async_checks+1;
      check(dut.u_reset_a.reset_ff1===1 && dut.u_reset_a.reset_ff2===1 && dut.u_reset_b.reset_ff1===1 && dut.u_reset_b.reset_ff2===1,"Dois FF de reset nao assertaram assincronamente");
      check(dut.reset_sender===1 && dut.reset_receiver===1,"Reset local nao esta na segunda etapa");
      check(dut.req===0 && dut.ack===0 && IN_READY===0 && OUT_VALID===0 && RX_DONE===0 && OUT_DONE===0,"Assertion assincrona deixou interfaces inseguras");
      control_reset_checks=control_reset_checks+1;
      check(dut.u_req_sync.sync_ff1===0 && dut.u_req_sync.sync_ff2===0 &&
            dut.u_ack_sync.sync_ff1===0 && dut.u_ack_sync.sync_ff2===0,
            $sformatf("Reset controles: esperado REQff/ACKff=00/00 obtido=%b%b/%b%b",dut.u_req_sync.sync_ff1,dut.u_req_sync.sync_ff2,dut.u_ack_sync.sync_ff1,dut.u_ack_sync.sync_ff2));
    end
  end
  always @(posedge CLK_A) begin : monitor_liberacao_reset_a
    logic old_ff1,old_external,old_local;
    old_ff1=dut.u_reset_a.reset_ff1; old_external=RESET; old_local=dut.reset_sender;
    if(configured && old_external===0 && release_pending_a) release_edges_a=release_edges_a+1;
    #0.001;
    if(configured && old_external===0 && RESET===0) begin
      reset_release_checks_a=reset_release_checks_a+1;
      check(dut.u_reset_a.reset_ff1===0 && dut.u_reset_a.reset_ff2===old_ff1,"Liberacao resetA nao atravessou exatamente doisFF");
      check(dut.reset_sender===dut.u_reset_a.reset_ff2,"ResetA funcional nao usa segunda etapa");
      if(old_local===1) begin
        control_reset_checks=control_reset_checks+1;
        check(dut.u_ack_sync.sync_ff1===0 && dut.u_ack_sync.sync_ff2===0,
              "ResetA local: esperado ACK FF1/FF2=00 enquanto a logica ainda observa reset");
      end
      if(release_pending_a) begin
        reset_release_transition_checks_a=reset_release_transition_checks_a+1;
        check(release_edges_a==1 || release_edges_a==2,
              $sformatf("ReleaseA: esperado 1 ou 2 bordas, obtido=%0d",release_edges_a));
        if(release_edges_a==1)
          check(dut.u_reset_a.reset_ff1===0 && dut.reset_sender===1,"ReleaseA primeira borda: esperado FF1/reset=01");
        else begin
          check(dut.u_reset_a.reset_ff1===0 && dut.reset_sender===0,"ReleaseA segunda borda: esperado FF1/reset=00");
          reset_release_events_a=reset_release_events_a+1; release_pending_a=0;
        end
      end
    end
  end
  always @(posedge CLK_B) begin : monitor_liberacao_reset_b
    logic old_ff1,old_external,old_local;
    old_ff1=dut.u_reset_b.reset_ff1; old_external=RESET; old_local=dut.reset_receiver;
    if(configured && old_external===0 && release_pending_b) release_edges_b=release_edges_b+1;
    #0.001;
    if(configured && old_external===0 && RESET===0) begin
      reset_release_checks_b=reset_release_checks_b+1;
      check(dut.u_reset_b.reset_ff1===0 && dut.u_reset_b.reset_ff2===old_ff1,"Liberacao resetB nao atravessou exatamente doisFF");
      check(dut.reset_receiver===dut.u_reset_b.reset_ff2,"ResetB funcional nao usa segunda etapa");
      if(old_local===1) begin
        control_reset_checks=control_reset_checks+1;
        check(dut.u_req_sync.sync_ff1===0 && dut.u_req_sync.sync_ff2===0,
              "ResetB local: esperado REQ FF1/FF2=00 enquanto a logica ainda observa reset");
      end
      if(release_pending_b) begin
        reset_release_transition_checks_b=reset_release_transition_checks_b+1;
        check(release_edges_b==1 || release_edges_b==2,
              $sformatf("ReleaseB: esperado 1 ou 2 bordas, obtido=%0d",release_edges_b));
        if(release_edges_b==1)
          check(dut.u_reset_b.reset_ff1===0 && dut.reset_receiver===1,"ReleaseB primeira borda: esperado FF1/reset=01");
        else begin
          check(dut.u_reset_b.reset_ff1===0 && dut.reset_receiver===0,"ReleaseB segunda borda: esperado FF1/reset=00");
          reset_release_events_b=reset_release_events_b+1; release_pending_b=0;
        end
      end
    end
  end

  // Monitor de protocolo independente dos clocks. ACK deve seguir a captura.
  always @(dut.req or dut.ack) begin
    #0.002;
    if(!RESET && configured) begin
      check((dut.req===0 || dut.req===1) && (dut.ack===0 || dut.ack===1),"REQ/ACK desconhecidos");
      case(protocol_phase)
        0: if(dut.req===1 && dut.ack===0) begin
             check(accepted==16,"REQ antes de aceitar as 16 entradas");
             check(req_rises<16,"17a requisicao");
             check(a_edges>launch_edge && launch_edge>=0,"DATA_LINK nao lancado um ciclo A antes de REQ");
             check(!bus_locked,"Nova requisicao antes de concluir ACK_SYNC baixo");
             protocol_cause_checks=protocol_cause_checks+1;
             check(dut.ack_sync_a===0,"REQ subiu sem ACK sincronizado baixo");
             req_rises=req_rises+1; locked_data=dut.data_link; bus_locked=1; protocol_phase=1;
           end else check(dut.req===0 && dut.ack===0,"ACK sem requisicao");
        1: if(dut.req===1 && dut.ack===1) begin
             ack_rises=ack_rises+1;
             check(captured==ack_rises,"ACK sem exatamente uma captura");
             protocol_cause_checks=protocol_cause_checks+1;
             check(dut.req_sync_b===1,"ACK subiu sem REQ sincronizado alto");
             protocol_phase=2;
           end else check(dut.req===1 && dut.ack===0,"REQ caiu antes de ACK alto");
        2: if(dut.req===0 && dut.ack===1) begin
             protocol_cause_checks=protocol_cause_checks+1;
             check(dut.ack_sync_a===1,"REQ caiu sem ACK sincronizado alto");
             protocol_phase=3;
           end
           else check(dut.req===1 && dut.ack===1,"ACK caiu antes de REQ baixo");
        3: if(dut.req===0 && dut.ack===0) begin
             cycles_completed=cycles_completed+1; protocol_phase=0;
             protocol_cause_checks=protocol_cause_checks+1;
             check(dut.req_sync_b===0,"ACK caiu sem REQ sincronizado baixo");
             check(cycles_completed<=16,"17o ciclo de handshake");
           end else check(dut.req===0 && dut.ack===1,"Nova REQ antes de ACK baixo");
        default: fail("Estado invalido no monitor de protocolo");
      endcase
    end
  end
  // Mantem a janela ate o Sender observar o ACK sincronizado baixo, inclusive.
  always @(dut.data_link) begin
    if(configured && !RESET && bus_locked)
      check(dut.data_link===locked_data,"DATA_LINK mudou durante ciclo completo do handshake");
  end

  always @(posedge CLK_A) begin : monitor_a
    integer old_state,old_capture,old_transfer;
    logic old_reset,old_ack,old_ff1;
    a_edges=a_edges+1;
    last_a_rise=$realtime;
    old_state=dut.u_sender.state; old_capture=dut.u_sender.capture_count;
    old_transfer=dut.u_sender.transfer_count; old_reset=dut.reset_sender;
    old_ack=dut.ack; old_ff1=dut.u_ack_sync.sync_ff1;
    if(!RESET && !old_reset) begin
      check(IN_READY === ((old_state==0)&&(old_capture<16)),"IN_READY fora da captura permitida");
      if(IN_VALID && IN_READY) begin
        check(accepted<16,"17a entrada aceita");
        expected[accepted]=DATA_IN; accepted=accepted+1; total_inputs=total_inputs+1;
      end
      if(old_state==4 && dut.ack_sync_a===0) begin
        check(dut.req===0 && dut.ack===0,"Sender avancou antes da fase ACK baixo");
        check(cycles_completed==old_transfer+1,"Sender avancou sem handshake completo");
        tx_completed=tx_completed+1; bus_locked=0;
      end
      #0.001;
      if(!RESET) begin
        check(dut.u_sender.capture_count===accepted,"Contador de captura diverge das aceitacoes");
        check(dut.u_sender.transfer_count===tx_completed,"Contador de transferencia diverge dos handshakes");
        check(dut.u_sender.capture_count<=16 && dut.u_sender.transfer_count<=16,"Limite de contador Sender");
        check(dut.u_sender.state<=5,"Estado Sender invalido");
        check(dut.u_ack_sync.sync_ff1===old_ack && dut.u_ack_sync.sync_ff2===old_ff1,"ACK nao atravessou os dois FF corretamente");
        cdc_functional_checks=cdc_functional_checks+1;
        check(dut.ack_sync_a===dut.u_ack_sync.sync_ff2 && dut.u_sender.ACK_SYNC===dut.u_ack_sync.sync_ff2,
              $sformatf("ACK funcional: esperado FF2=%b top=%b Sender=%b",dut.u_ack_sync.sync_ff2,dut.ack_sync_a,dut.u_sender.ACK_SYNC));
        if((dut.u_ack_sync.sync_ff1===1 && dut.u_ack_sync.sync_ff2===0) ||
           (dut.u_ack_sync.sync_ff1===0 && dut.u_ack_sync.sync_ff2===1)) ack_ff_disagreements=ack_ff_disagreements+1;
        if(IN_VALID && old_state==0 && old_capture<16)
          check(dut.u_sender.storage[old_capture]===expected[old_capture],"Armazenamento Sender incorreto");
        if(old_state==1) begin
          launch_edge=a_edges;
          check(dut.data_link===expected[old_transfer],"Lancamento DATA_LINK fora de ordem");
          check(dut.req===0,"DATA_LINK e REQ lancados na mesma borda");
        end
        if(accepted==16) check(IN_READY===0,"IN_READY permite captura adicional");
      end
    end
  end

  always @(posedge CLK_B) begin : monitor_b
    integer old_state,old_receive,old_output;
    logic old_reset,old_req,old_ff1,old_valid,old_ready,old_rx_done,old_out_done;
    logic [15:0] old_data;
    b_edges=b_edges+1;
    last_b_rise=$realtime;
    old_state=dut.u_receiver.state; old_receive=dut.u_receiver.receive_count;
    old_output=dut.u_receiver.output_count; old_reset=dut.reset_receiver;
    old_req=dut.req; old_ff1=dut.u_req_sync.sync_ff1;
    old_valid=OUT_VALID; old_ready=OUT_READY; old_data=DATA_OUT;
    old_rx_done=RX_DONE; old_out_done=OUT_DONE;
    if(!RESET && !old_reset) begin
      if(old_state==1) begin
        check(accepted==16,"Captura interna antes do bloco completo");
        check(captured<16 && captured==old_receive,"Captura interna extra ou contador inconsistente");
        check(dut.req_sync_b===1 && dut.req===1,"Captura interna sem requisicao valida");
        check(dut.data_link===expected[captured],"Captura interna perdeu/duplicou/inverteu dados");
        captured=captured+1; total_captures=total_captures+1;
      end
      if(old_valid && old_ready) begin
        check(RX_DONE===1 && captured==16,"Saida aceita antes de RX_DONE/bloco completo");
        check(delivered<16,"17a saida aceita");
        check(old_data===expected[delivered],$sformatf("Saida %0d: obtido %h esperado %h",delivered,old_data,expected[delivered]));
        delivered=delivered+1; total_outputs=total_outputs+1;
      end
      if(old_valid && !old_ready) stall_checks=stall_checks+1;
      #0.001;
      if(!RESET) begin
        check(dut.u_receiver.receive_count===captured,"receive_count diverge das capturas");
        check(dut.u_receiver.output_count===delivered,"output_count diverge das aceitacoes");
        check(dut.u_receiver.receive_count<=16 && dut.u_receiver.output_count<=16,"Limite de contador Receiver");
        check(dut.u_receiver.state<=5,"Estado Receiver invalido");
        check(dut.u_req_sync.sync_ff1===old_req && dut.u_req_sync.sync_ff2===old_ff1,"REQ nao atravessou os dois FF corretamente");
        cdc_functional_checks=cdc_functional_checks+1;
        check(dut.req_sync_b===dut.u_req_sync.sync_ff2 && dut.u_receiver.REQ_SYNC===dut.u_req_sync.sync_ff2,
              $sformatf("REQ funcional: esperado FF2=%b top=%b Receiver=%b",dut.u_req_sync.sync_ff2,dut.req_sync_b,dut.u_receiver.REQ_SYNC));
        if((dut.u_req_sync.sync_ff1===1 && dut.u_req_sync.sync_ff2===0) ||
           (dut.u_req_sync.sync_ff1===0 && dut.u_req_sync.sync_ff2===1)) req_ff_disagreements=req_ff_disagreements+1;
        if(old_state==1) check(dut.u_receiver.storage[old_receive]===expected[old_receive],"Armazenamento Receiver incorreto");
        if(OUT_VALID) check(RX_DONE===1 && captured==16,"OUT_VALID antes de RX_DONE");
        if(RX_DONE) check(captured==16 && dut.ack===0 && dut.req_sync_b===0,"RX_DONE prematuro ou ultimo handshake incompleto");
        if(OUT_DONE) check(delivered==16 && OUT_VALID===0,"OUT_DONE antes da 16a aceitacao");
        if(old_rx_done) check(RX_DONE===1,"RX_DONE nao persistiu");
        if(old_out_done) check(OUT_DONE===1,"OUT_DONE nao persistiu");
        if(old_valid && !old_ready) check(OUT_VALID===1 && DATA_OUT===old_data,"DATA_OUT/OUT_VALID instaveis sob backpressure");
      end
    end
  end

  // 0: clocks livres; 1: pausa B e libera A primeiro; 2: caso simetrico, pausa A.
  task automatic reset_epoch(input integer unequal_release);
    begin
      @(negedge CLK_A); IN_VALID=0; ready_enable=0;
      #0.123; RESET=1;
      #0.010;
      check(dut.reset_sender===1 && dut.reset_receiver===1,"Reset local nao assertou assincronamente");
      check(dut.req===0 && dut.ack===0 && RX_DONE===0 && OUT_DONE===0 && OUT_VALID===0 && IN_READY===0,"Interfaces/flags inseguras durante reset");
      check(dut.u_sender.capture_count===0 && dut.u_sender.transfer_count===0 && dut.u_receiver.receive_count===0 && dut.u_receiver.output_count===0,"Contadores nao zeraram");
      check(dut.u_sender.state===0 && dut.u_receiver.state===0,"FSM nao voltou ao estado inicial");
      if(unequal_release==2) begin
        @(negedge CLK_A); run_a=0;
        repeat(3) @(negedge CLK_B);
        #0.271; RESET=0;
        repeat(5) @(negedge CLK_B);
        check(dut.reset_sender===1 && dut.reset_receiver===0,
              $sformatf("B primeiro: esperado resetA/B=10 obtido=%b%b",dut.reset_sender,dut.reset_receiver));
        check(IN_READY===0 && dut.req===0 && dut.ack===0 && OUT_VALID===0 && RX_DONE===0 && OUT_DONE===0,
              "A pausado: interfaces/flags devem permanecer sem transacao ficticia");
        directed_b_first_checks=directed_b_first_checks+1;
        run_a=1;
      end else begin
        if(unequal_release==1) begin @(negedge CLK_B); run_b=0; end
        repeat(3) @(negedge CLK_A);
        #0.271; RESET=0;
        if(unequal_release==1) begin
          repeat(5) @(negedge CLK_A);
          check(dut.reset_sender===0 && dut.reset_receiver===1,"Liberacao desigual/clock pausado nao respeitada");
          check(OUT_VALID===0 && RX_DONE===0 && OUT_DONE===0,"Dado antigo valido com dominio B ainda em reset");
          directed_a_first_checks=directed_a_first_checks+1;
          run_b=1;
        end
      end
      wait(dut.reset_sender===0 && dut.reset_receiver===0);
      repeat(2) @(negedge CLK_A);
      check(dut.req===0 && dut.ack===0 && OUT_VALID===0 && RX_DONE===0 && OUT_DONE===0,"Estado inicial apos liberacao de reset");
      check(release_epoch_a==epoch && release_epoch_b==epoch,
            $sformatf("Release por epoca: esperado=%0d observado A=%0d B=%0d",epoch,release_epoch_a,release_epoch_b));
      if(unequal_release==1) check(release_a_time<release_b_time,
          $sformatf("Esperado A antes de B: tempos A=%0.3f B=%0.3f",release_a_time,release_b_time));
      if(unequal_release==2) check(release_b_time<release_a_time,
          $sformatf("Esperado B antes de A: tempos A=%0.3f B=%0.3f",release_a_time,release_b_time));
    end
  endtask
  task automatic send_words(input integer target,input bit gaps);
    begin
      while(accepted<target) begin
        @(negedge CLK_A);
        input_rng=rng_next(input_rng);
        IN_VALID=(!gaps || (input_rng[2:0]!=0 && input_rng[4:3]!=0));
        DATA_IN=pattern(accepted,epoch);
      end
      IN_VALID=0;
    end
  endtask
  task automatic finish_transaction;
    begin
      wait(OUT_DONE===1 && tx_completed==16);
      #0.010;
      check(accepted==16 && captured==16 && delivered==16,"Transacao nao terminou exatamente 16/16/16");
      check(req_rises==16 && ack_rises==16 && cycles_completed==16,"Nao houve exatamente16 handshakes4fases");
      check(protocol_phase==0 && !bus_locked && dut.req===0 && dut.ack===0,"Ultimo handshake nao retornou ao repouso");
      check(IN_READY===0 && OUT_VALID===0 && RX_DONE===1 && OUT_DONE===1,"Interfaces finais incorretas");
      completed_transactions=completed_transactions+1;
      // Tenta entradas extras e mantem consumidor pronto: nenhum 17o evento.
      @(negedge CLK_A); IN_VALID=1; DATA_IN=16'hdead; ready_enable=1; ready_mode=0;
      repeat(24) @(negedge CLK_B);
      #0.010;
      check(accepted==16 && captured==16 && delivered==16 && req_rises==16 && tx_completed==16,"Aceitacao/transferencia adicional apos conclusao");
      check(RX_DONE===1 && OUT_DONE===1 && OUT_VALID===0 && IN_READY===0,"Flags finais nao persistiram");
      @(negedge CLK_A); IN_VALID=0;
    end
  endtask
  task automatic full_transaction(input bit gaps,input integer stalls);
    begin
      ready_enable=(stalls==0);
      send_words(16,gaps);
      if(stalls>0) begin
        wait(RX_DONE===1 && OUT_VALID===1);
        repeat(stalls) @(negedge CLK_B);
        check(delivered==0 && OUT_DONE===0 && RX_DONE===1,"Backpressure nao reteve bloco/flags");
        ready_enable=1;
      end
      finish_transaction();
    end
  endtask

  integer hs,part;
  bit gaps;
  initial begin : test_sequence
    if($value$plusargs("CASE=%s",case_name)) begin end
    if($value$plusargs("SEED=%d",seed)) begin end
    if($value$plusargs("VCD=%s",vcd_path)) begin end
    if($value$plusargs("A_HALF=%d",half_a)) begin end
    if($value$plusargs("B_HALF=%d",half_b)) begin end
    if($value$plusargs("PHASE_A=%d",phase_a)) begin end
    if($value$plusargs("PHASE_B=%d",phase_b)) begin end
    if(half_a<1 || half_b<1 || phase_a<0 || phase_b<0) fail("Parametros de clock invalidos");
    input_rng=32'h13579bdf^seed; ready_rng=32'h2468ace1^seed;
    if(input_rng==0) input_rng=32'h1;
    if(ready_rng==0) ready_rng=32'h1;
    $dumpfile(vcd_path); $dumpvars(0,tb_handshake);
    $display("TB_START CASE=%s SEED=%0d A_PERIOD_NS=%0d B_PERIOD_NS=%0d PHASE_A_NS=%0d PHASE_B_NS=%0d",case_name,seed,2*half_a,2*half_b,phase_a,phase_b);
    // Pulso explicito garante evento de assertion mesmo com inicializacao estatica.
    RESET=0; #0.001; RESET=1; configured=1;
    reset_epoch(case_name=="reset_initial");
    gaps=(case_name=="input_valid_gaps" || case_name=="ordering_random");
    if(case_name=="ordering_random") ready_mode=1;
    if(case_name=="reset_release_b_first") begin
      reset_epoch(2); full_transaction(0,0);
      check(directed_b_first_checks>0,"Caso B primeiro nao exerceu a ordem dirigida");
    end else if(case_name=="reset_during_capture") begin
      send_words(7,1); check(accepted==7 && captured==0 && RX_DONE===0,"Precondicao reset durante captura");
      reset_epoch(0); full_transaction(1,0);
    end else if(case_name=="reset_during_handshake") begin
      for(hs=1;hs<=4;hs=hs+1) begin
        ready_enable=0; send_words(16,0);
        case(hs)
          1:wait(dut.req===1 && dut.ack===0);
          2:wait(dut.req===1 && dut.ack===1);
          3:wait(dut.req===0 && dut.ack===1);
          4:wait(dut.req===0 && dut.ack===0 && dut.u_sender.state==4 && dut.ack_sync_a===1);
        endcase
        $display("COVER RESET_HANDSHAKE_PHASE=%0d",hs); tested_hs_resets=tested_hs_resets+1;
        expected_hs_reset_phase=hs;
        // Assertion assincrona enquanto a subfase ainda esta ativa.
        #0.123; RESET=1; IN_VALID=0; ready_enable=0;
        reset_epoch(0);
      end
      full_transaction(1,0);
      check(tested_hs_resets==4,"Nao exercitou quatro subfases de reset");
      check(measured_hs_resets==4 && measured_hs_reset_mask===4'b1111,
            $sformatf("Reset handshake medido: esperado 4/mask1111 obtido=%0d/%b",measured_hs_resets,measured_hs_reset_mask));
    end else if(case_name=="reset_during_output") begin
      ready_enable=0; send_words(16,0); wait(OUT_VALID===1); repeat(5) @(negedge CLK_B);
      check(delivered==0,"Precondicao reset na primeira palavra retida");
      tested_output_resets=tested_output_resets+1; expected_output_reset_words=0; reset_epoch(0);
      ready_mode=3; ready_enable=1; send_words(16,0); wait(delivered==7);
      @(negedge CLK_B); ready_enable=0;
      check(delivered==7 && OUT_DONE===0,"Precondicao reset apos exatamente sete saidas");
      tested_output_resets=tested_output_resets+1; expected_output_reset_words=7; reset_epoch(0);
      ready_mode=0;
      full_transaction(1,0);
      check(tested_output_resets==2,"Nao exercitou duas posicoes de reset na saida");
      check(measured_output_resets==2,"Reset saida: nao mediu as duas precondicoes na assertion real");
    end else if(case_name=="restart_after_reset") begin
      full_transaction(0,0); reset_epoch(1); full_transaction(1,0);
      check(completed_transactions==2,"Reinicio nao concluiu duas transacoes separadas por reset");
    end else if(case_name=="out_ready_long_low" || case_name=="backpressure_stability" || case_name=="rx_done_sticky") begin
      // backpressure_stability tambem segura cada palavra do meio do bloco (nao so a 1a).
      if(case_name=="backpressure_stability") ready_mode=4;
      full_transaction(gaps,100);
      check(stall_checks>=90,"Backpressure prolongado insuficiente");
    end else if(case_name=="reset_initial" || case_name=="capture_16_known" || case_name=="nominal_complete" || case_name=="input_valid_gaps" || case_name=="clk_a_faster" || case_name=="clk_b_faster" || case_name=="ratio_phase_sweep" || case_name=="counter_boundaries" || case_name=="out_done_sticky" || case_name=="reject_extra_words" || case_name=="ordering_random") begin
      full_transaction(gaps,0);
    end else fail("CASE desconhecido; nenhum cenario pode ser ignorado");
    check(completed_transactions>=1,"Nenhuma transacao completa verificada");
    check(reset_release_checks_a>0 && reset_release_checks_b>0 && reset_async_checks>0,"Monitores de reset nao exercitados");
    check(reset_release_events_a>0 && reset_release_events_b>0 &&
          reset_release_falls_a==reset_release_events_a && reset_release_falls_b==reset_release_events_b,
          $sformatf("Eventos release: A eventos/falls=%0d/%0d B=%0d/%0d",reset_release_events_a,reset_release_falls_a,reset_release_events_b,reset_release_falls_b));
    check(reset_release_transition_checks_a>=2*reset_release_events_a &&
          reset_release_transition_checks_b>=2*reset_release_events_b,
          "Release sem conferir primeira e segunda bordas locais");
    check(cdc_functional_checks>0 && control_reset_checks>0 && protocol_cause_checks>0,
          "Monitores funcionais CDC/reset/causas nao exercitados");
    check(req_ff_disagreements>0 && ack_ff_disagreements>0,
          $sformatf("CDC sem exercitar FF1 diferente FF2: REQ=%0d ACK=%0d",req_ff_disagreements,ack_ff_disagreements));
    $display("RESET_CHECKS A=%0d B=%0d ASYNC=%0d",reset_release_checks_a,reset_release_checks_b,reset_async_checks);
    $display("PASS CASE=%s SEED=%0d",case_name,seed);
    $display("TB_RESULT {\"case\":\"%s\",\"seed\":%0d,\"status\":\"PASS\",\"accepted\":%0d,\"captured\":%0d,\"delivered\":%0d,\"req_rises\":%0d,\"ack_rises\":%0d,\"handshake_cycles\":%0d,\"sender_completed\":%0d,\"completed_transactions\":%0d,\"total_inputs\":%0d,\"total_captures\":%0d,\"total_outputs\":%0d,\"checks\":%0d,\"stall_checks\":%0d,\"resets\":%0d,\"handshake_reset_phases\":%0d,\"output_reset_positions\":%0d,\"a_period_ns\":%0d,\"b_period_ns\":%0d,\"phase_a_ns\":%0d,\"phase_b_ns\":%0d,\"reset_release_events_a\":%0d,\"reset_release_events_b\":%0d,\"reset_release_transition_checks_a\":%0d,\"reset_release_transition_checks_b\":%0d,\"reset_release_falls_a\":%0d,\"reset_release_falls_b\":%0d,\"directed_a_first_checks\":%0d,\"directed_b_first_checks\":%0d,\"cdc_functional_checks\":%0d,\"control_reset_checks\":%0d,\"protocol_cause_checks\":%0d,\"req_ff_disagreements\":%0d,\"ack_ff_disagreements\":%0d,\"measured_handshake_reset_phases\":%0d,\"measured_handshake_reset_mask\":%0d,\"measured_output_reset_positions\":%0d}",case_name,seed,accepted,captured,delivered,req_rises,ack_rises,cycles_completed,tx_completed,completed_transactions,total_inputs,total_captures,total_outputs,checks,stall_checks,resets,tested_hs_resets,tested_output_resets,2*half_a,2*half_b,phase_a,phase_b,reset_release_events_a,reset_release_events_b,reset_release_transition_checks_a,reset_release_transition_checks_b,reset_release_falls_a,reset_release_falls_b,directed_a_first_checks,directed_b_first_checks,cdc_functional_checks,control_reset_checks,protocol_cause_checks,req_ff_disagreements,ack_ff_disagreements,measured_hs_resets,measured_hs_reset_mask,measured_output_resets);
    $finish;
  end
  initial begin #2000000; fail("TIMEOUT global: ausencia de progresso"); end
endmodule
