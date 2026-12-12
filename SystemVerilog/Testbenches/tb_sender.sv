`timescale 1ns/1ps
`default_nettype none

// Unidade Sender: RESET_A e ACK_SYNC ja sao sinais do dominio local.
// O modelo de receptor mantem ACK ate observar REQ baixo. Nao modela CDC.
module tb_sender;
  logic CLK_A = 1'b0;
  logic RESET_A = 1'b0;
  logic [15:0] DATA_IN = 16'd0;
  logic IN_VALID = 1'b0;
  logic ACK_SYNC = 1'b0;
  wire IN_READY, REQ;
  wire [15:0] DATA_LINK;

  sender dut (.*);
  always #10 CLK_A = ~CLK_A;

  localparam integer S_CAPTURE=0, S_LOAD=1, S_ASSERT_REQ=2;
  localparam integer S_WAIT_ACK_HIGH=3, S_WAIT_ACK_LOW=4, S_DONE=5;
  localparam [35:0] REQUIRED_TRANSITIONS =
      (36'd1<<1) | (36'd1<<8) | (36'd1<<15) |
      (36'd1<<22) | (36'd1<<25) | (36'd1<<29);

  string case_name = "capture_consecutive";
  string vcd_path = "waveform.vcd";
  integer seed=1, epoch=0, checks=0, resets=0;
  integer accepted=0, transferred=0, request_count=0, ack_count=0;
  integer total_accepted=0, total_transferred=0, completed_transactions=0;
  integer states_visited=0, state_hits [0:5], transition_hits [0:35];
  logic [35:0] transitions_visited=36'd0;
  integer wait_ack_high_cycles=0, wait_ack_low_cycles=0;
  integer rejected_offers=0, input_gap_cycles=0, stability_checks=0;
  integer reset_transfer_phases=0, reset_transfer_phase_mask=0;
  integer ack_high_delay_seen=0, ack_low_delay_seen=0;
  integer clock_edges=0, launch_edge=-1, protocol_phase=0;
  integer ack_model_state=0, ack_model_wait=0, model_request_index=0;
  integer selected_high_delay=1, selected_low_delay=1;
  bit configured=0, epoch_complete_counted=0, bus_locked=0;
  logic [15:0] expected [0:15];
  logic [15:0] locked_data=16'd0;
  reg [31:0] input_rng=32'h1;

  function automatic string state_name(input integer value);
    case (value)
      S_CAPTURE: state_name="S_CAPTURE";
      S_LOAD: state_name="S_LOAD";
      S_ASSERT_REQ: state_name="S_ASSERT_REQ";
      S_WAIT_ACK_HIGH: state_name="S_WAIT_ACK_HIGH";
      S_WAIT_ACK_LOW: state_name="S_WAIT_ACK_LOW";
      S_DONE: state_name="S_DONE";
      default: state_name="INVALID";
    endcase
  endfunction

  function automatic [31:0] rng_next(input [31:0] value);
    reg [31:0] x;
    begin
      x=value^(value<<13); x=x^(x>>17); rng_next=x^(x<<5);
    end
  endfunction

  function automatic [15:0] pattern(input integer index, input integer tag);
    reg [15:0] value;
    begin
      case(index)
        0:value=16'h0000; 1:value=16'hffff;
        2:value=16'h8000; 3:value=16'h0001;
        4:value=16'ha55a; 5:value=16'h5aa5;
        6:value=16'h1234; 7:value=16'hfedc;
        8:value=16'h00ff; 9:value=16'hff00;
        10:value=16'h5555; 11:value=16'haaaa;
        12:value=16'h7fff; 13:value=16'h8001;
        14:value=16'h0f0f; default:value=16'hf0f0;
      endcase
      pattern=value ^ (tag*16'h0317) ^ (seed*16'h004d);
    end
  endfunction

  task automatic fail(input string message);
    integer capture_index, transfer_index;
    string model_label;
    begin
      $display("FAIL MODULE=sender CASE=%s SEED=%0d TIME_NS=%0.3f %s",case_name,seed,$realtime,message);
      // Diagnostico sem atrasos ou novas checagens: preserva exatamente o
      // instante/region em que a verificacao original encontrou o problema.
      $display("DIAG_COUNTER capture_count expected=%0d actual=%0d transfer_count expected=%0d actual=%0d",accepted,dut.capture_count,transferred,dut.transfer_count);
      $display("DIAG_FSM state=%s(%0d) next_state=%s(%0d) protocol_phase=%0d bus_locked=%0d",state_name(dut.state),dut.state,state_name(dut.next_state),dut.next_state,protocol_phase,bus_locked);
      $display("DIAG_PORTS RESET_A=%b CLK_A=%b IN_VALID=%b IN_READY=%b DATA_IN=%h REQ=%b ACK_SYNC=%b DATA_LINK=%h",RESET_A,CLK_A,IN_VALID,IN_READY,DATA_IN,REQ,ACK_SYNC,DATA_LINK);
      case (ack_model_state)
        0: model_label="WAIT_REQ";
        1: model_label="DELAY_ACK_HIGH";
        2: model_label="WAIT_REQ_LOW";
        3: model_label="DELAY_ACK_LOW";
        default: model_label="INVALID";
      endcase
      $display("DIAG_ACK_MODEL state=%s(%0d) remaining_cycles=%0d request_index=%0d high_delay=%0d low_delay=%0d req_rises=%0d ack_rises=%0d",model_label,ack_model_state,ack_model_wait,model_request_index,selected_high_delay,selected_low_delay,request_count,ack_count);
      // Nunca indexar a referencia com16, valores negativos ou DUT comX.
      // Sem entrada aceita, o conteudo antigo do banco e propositalmente invalido.
      capture_index=accepted-1;
      if (capture_index<0) capture_index=0;
      if (capture_index>15) capture_index=15;
      if (accepted>0)
        $display("DIAG_CAPTURE index=%0d expected=%h actual_storage=%h current_input=%h",capture_index,expected[capture_index],dut.storage[capture_index],DATA_IN);
      else
        $display("DIAG_CAPTURE index=0 expected=UNAVAILABLE_NO_ACCEPTED_WORD actual_storage=%h current_input=%h",dut.storage[0],DATA_IN);
      transfer_index=transferred;
      if (bus_locked && request_count>0) transfer_index=request_count-1;
      else if (dut.state==S_DONE && transferred>0) transfer_index=transferred-1;
      if (transfer_index<0) transfer_index=0;
      if (transfer_index>15) transfer_index=15;
      if (accepted>transfer_index)
        $display("DIAG_TRANSFER index=%0d expected=%h actual_DATA_LINK=%h locked_data=%h reference_valid=1 (interpret_with_FSM_and_protocol_phase)",transfer_index,expected[transfer_index],DATA_LINK,locked_data);
      else
        $display("DIAG_TRANSFER index=%0d expected=UNAVAILABLE_NOT_ACCEPTED actual_DATA_LINK=%h locked_data=%h reference_valid=0",transfer_index,DATA_LINK,locked_data);
      $display("TB_RESULT {\"case\":\"%s\",\"seed\":%0d,\"status\":\"FAIL\",\"accepted\":%0d,\"transferred\":%0d,\"checks\":%0d,\"completed_transactions\":%0d,\"states_visited\":%0d}",case_name,seed,accepted,transferred,checks,completed_transactions,states_visited);
      $fatal(1,"Falha autochecavel no Sender");
    end
  endtask

  task automatic check(input logic condition, input string message);
    begin
      checks=checks+1;
      if (condition !== 1'b1) fail(message);
    end
  endtask

  // Uma epoca parcial e cancelada por reset; as metricas historicas continuam.
  always @(posedge RESET_A) begin
    resets=resets+1; epoch=epoch+1;
    accepted=0; transferred=0; request_count=0; ack_count=0;
    protocol_phase=0; launch_edge=-1; bus_locked=0;
    epoch_complete_counted=0;
  end

  // Dono unico de ACK_SYNC. Cada atraso configurado acrescenta ciclos locais
  // completos a uma latencia minima de um ciclo apos observar a fase anterior.
  always @(negedge CLK_A or posedge RESET_A) begin
    if (RESET_A) begin
      ACK_SYNC=0; ack_model_state=0; ack_model_wait=0;
      model_request_index=0; selected_high_delay=1; selected_low_delay=1;
    end else if (configured) begin
      case (ack_model_state)
        0: if (REQ===1'b1) begin
          if (case_name=="ack_delay_sweep") begin
            selected_high_delay=model_request_index%5;
            selected_low_delay=(model_request_index*3)%4;
          end else begin
            selected_high_delay=1;
            selected_low_delay=(case_name=="hold_ack_high") ? 24 : 1;
          end
          ack_high_delay_seen=ack_high_delay_seen | (1<<selected_high_delay);
          ack_low_delay_seen=ack_low_delay_seen | (1<<selected_low_delay);
          model_request_index=model_request_index+1;
          ack_model_wait=selected_high_delay; ack_model_state=1;
        end
        1: if (ack_model_wait==0) begin
          check(REQ===1'b1,"Receptor modelo: REQ esperado=1 antes de ACK, obtido outro valor");
          ACK_SYNC=1; ack_model_state=2;
        end else ack_model_wait=ack_model_wait-1;
        2: if (REQ===1'b0) begin
          ack_model_wait=selected_low_delay; ack_model_state=3;
        end
        3: if (ack_model_wait==0) begin
          check(REQ===1'b0,"Receptor modelo: REQ esperado=0 antes de baixar ACK");
          ACK_SYNC=0; ack_model_state=0;
        end else ack_model_wait=ack_model_wait-1;
        default: fail("Estado invalido no receptor modelo");
      endcase
    end
  end

  // Scoreboard de transferencia baseado somente nas fases observadas nas portas,
  // sem usar transfer_count ou a FSM do DUT para decidir que houve transferencia.
  always @(REQ or ACK_SYNC) begin
    #0.002;
    if (configured && !RESET_A) begin
      check((REQ===0 || REQ===1) && (ACK_SYNC===0 || ACK_SYNC===1),"REQ/ACK_SYNC contem X/Z");
      case (protocol_phase)
        0: if (REQ===1 && ACK_SYNC===0) begin
          check(accepted==16,$sformatf("REQ antes do bloco: accepted esperado=16 obtido=%0d",accepted));
          check(transferred<16,"17a requisicao observada");
          check(!bus_locked,"Nova REQ antes de observar ACK baixo do handshake anterior");
          check(clock_edges>launch_edge && launch_edge>=0,"DATA_LINK nao antecedeu REQ por um ciclo A");
          check(DATA_LINK===expected[transferred],$sformatf("Palavra na REQ[%0d]: esperado=%h obtido=%h",transferred,expected[transferred],DATA_LINK));
          request_count=request_count+1; locked_data=DATA_LINK;
          bus_locked=1; protocol_phase=1;
        end else check(REQ===0 && ACK_SYNC===0,"Fase repouso esperada REQ/ACK=00");
        1: if (REQ===1 && ACK_SYNC===1) begin
          check(DATA_LINK===expected[transferred],$sformatf("Palavra reconhecida[%0d]: esperado=%h obtido=%h",transferred,expected[transferred],DATA_LINK));
          ack_count=ack_count+1; protocol_phase=2;
        end else check(REQ===1 && ACK_SYNC===0,"REQ caiu antes de ACK alto");
        2: if (REQ===0 && ACK_SYNC===1) protocol_phase=3;
           else check(REQ===1 && ACK_SYNC===1,"ACK caiu antes de REQ baixo");
        3: if (REQ===0 && ACK_SYNC===0) begin
          transferred=transferred+1; total_transferred=total_transferred+1;
          check(transferred<=16,"17o handshake concluido"); protocol_phase=0;
        end else check(REQ===0 && ACK_SYNC===1,"Nova REQ antes de ACK baixo");
        default: fail("Estado invalido no monitor independente do protocolo");
      endcase
    end
  end

  always @(DATA_LINK) begin
    if (configured && !RESET_A && bus_locked) begin
      stability_checks=stability_checks+1;
      check(DATA_LINK===locked_data,$sformatf("Barramento mudou em handshake: esperado=%h obtido=%h",locked_data,DATA_LINK));
    end
  end

  always @(posedge CLK_A) begin : monitor_sender
    integer old_state, new_state, old_capture, old_transfer, expected_state;
    logic old_valid, old_ready, old_ack;
    logic [15:0] old_input;
    clock_edges=clock_edges+1;
    old_state=dut.state; old_capture=dut.capture_count;
    old_transfer=dut.transfer_count; old_valid=IN_VALID;
    old_ready=IN_READY; old_ack=ACK_SYNC; old_input=DATA_IN;
    if (configured && !RESET_A) begin
      check(old_state>=0 && old_state<=5,"FSM Sender fora do intervalo 0..5");
      check(old_ready===((old_state==S_CAPTURE)&&(old_capture<16)),"IN_READY diverge da disponibilidade de captura");
      if (old_valid && old_ready) begin
        check(accepted<16,"17a entrada aceita");
        expected[accepted]=old_input; accepted=accepted+1;
        total_accepted=total_accepted+1;
      end
      if (old_valid && !old_ready) rejected_offers=rejected_offers+1;
      if (!old_valid && old_ready) input_gap_cycles=input_gap_cycles+1;
      if (old_state==S_WAIT_ACK_HIGH && !old_ack) wait_ack_high_cycles=wait_ack_high_cycles+1;
      if (old_state==S_WAIT_ACK_LOW && old_ack) wait_ack_low_cycles=wait_ack_low_cycles+1;
      expected_state=old_state;
      case (old_state)
        S_CAPTURE: if (old_valid && old_ready && old_capture==15) expected_state=S_LOAD;
        S_LOAD: expected_state=(old_transfer<16) ? S_ASSERT_REQ : S_DONE;
        S_ASSERT_REQ: expected_state=S_WAIT_ACK_HIGH;
        S_WAIT_ACK_HIGH: if (old_ack) expected_state=S_WAIT_ACK_LOW;
        S_WAIT_ACK_LOW: if (!old_ack) expected_state=(old_transfer==15) ? S_DONE : S_LOAD;
        S_DONE: expected_state=S_DONE;
      endcase
      // Ler registradores apos NBA, preservando os valores usados na aceitacao.
      #0.001;
      if (!RESET_A) begin
        if (bus_locked) begin
          stability_checks=stability_checks+1;
          check(DATA_LINK===locked_data,$sformatf("Dado retido esperado=%h obtido=%h",locked_data,DATA_LINK));
        end
        new_state=dut.state;
        check(new_state===expected_state,$sformatf("FSM: anterior=%s esperado=%s obtido=%s",state_name(old_state),state_name(expected_state),state_name(new_state)));
        states_visited=states_visited | (1<<new_state); state_hits[new_state]=state_hits[new_state]+1;
        transitions_visited[old_state*6+new_state]=1'b1;
        transition_hits[old_state*6+new_state]=transition_hits[old_state*6+new_state]+1;
        if (new_state!=old_state)
          $display("FSM_TRANSITION MODULE=sender CASE=%s TIME_NS=%0.3f from=%s to=%s accepted=%0d transferred=%0d",case_name,$realtime,state_name(old_state),state_name(new_state),accepted,transferred);
        check(dut.capture_count===accepted,$sformatf("capture_count esperado=%0d obtido=%0d",accepted,dut.capture_count));
        check(dut.transfer_count===transferred,$sformatf("transfer_count esperado=%0d obtido=%0d",transferred,dut.transfer_count));
        check(dut.capture_count<=16 && dut.transfer_count<=16,"Contador ultrapassou 16");
        if (old_valid && old_ready)
          check(dut.storage[old_capture]===old_input,$sformatf("storage[%0d] esperado=%h obtido=%h",old_capture,old_input,dut.storage[old_capture]));
        if (old_state==S_LOAD) begin
          launch_edge=clock_edges;
          check(DATA_LINK===expected[old_transfer],$sformatf("LOAD[%0d] esperado=%h obtido=%h",old_transfer,expected[old_transfer],DATA_LINK));
          check(REQ===0,"LOAD nao pode ativar REQ na mesma borda");
        end
        if (old_state==S_ASSERT_REQ) check(REQ===1,"ASSERT_REQ nao ativou REQ");
        if (old_state==S_WAIT_ACK_HIGH)
          check(REQ===!old_ack,"REQ nao respeitou a observacao de ACK alto");
        if (old_state==S_WAIT_ACK_LOW) begin
          check(REQ===0,"REQ deve ficar baixo durante retorno de ACK");
          if (!old_ack) bus_locked=0;
        end
        if (accepted==16) check(IN_READY===0,"IN_READY permite 17a entrada");
        if (new_state==S_DONE) check(IN_READY===0 && REQ===0,"Estado DONE nao manteve interfaces inativas");
      end
    end
  end

  task automatic reset_epoch;
    begin
      // Assertion deliberadamente fora da borda para provar reset assincrono.
      #0.123; RESET_A=1; IN_VALID=0;
      #0.010;
      check(dut.state===S_CAPTURE && dut.capture_count===0 && dut.transfer_count===0,"Reset: estados/contadores esperados=0");
      check(REQ===0 && IN_READY===0 && DATA_LINK===16'd0,"Reset: REQ/READY/DATA_LINK esperados=0");
      check(accepted==0 && transferred==0 && ACK_SYNC===0,"Reset nao cancelou a epoca/modelo receptor");
      repeat (3) @(negedge CLK_A);
      #0.001; RESET_A=0;
      @(negedge CLK_A); #0.001;
      check(IN_READY===1 && REQ===0,"Estado inicial apos reset: READY=1, REQ=0");
    end
  endtask

  task automatic send_words(input integer target, input bit gaps);
    integer attempts;
    begin
      attempts=0;
      while (accepted<target) begin
        @(negedge CLK_A); #0.001;
        if (accepted<target) begin
          attempts=attempts+1;
          input_rng=rng_next(input_rng);
          // Alem do PRNG, uma lacuna dirigida a cada cinco tentativas garante
          // exercitar IN_VALID baixo mesmo em uma seed particularmente favoravel.
          IN_VALID=(!gaps || (attempts%5!=0 && input_rng[1:0]!=0));
          DATA_IN=pattern(accepted,epoch);
        end
      end
      IN_VALID=0;
    end
  endtask

  task automatic offer_extras(input integer cycles);
    integer k;
    begin
      for (k=0;k<cycles;k=k+1) begin
        @(negedge CLK_A); #0.001;
        IN_VALID=1; DATA_IN=16'hdead ^ k;
      end
      @(negedge CLK_A); #0.001; IN_VALID=0;
    end
  endtask

  task automatic finish_transaction;
    integer k;
    begin
      wait (dut.state==S_DONE && transferred==16); #0.010;
      check(accepted==16 && transferred==16,"Operacao deve terminar em 16 entradas/16 handshakes");
      check(request_count==16 && ack_count==16 && protocol_phase==0,"Operacao nao teve exatamente 16 ciclos completos");
      check(!bus_locked && REQ===0 && ACK_SYNC===0 && IN_READY===0,"Ultimo handshake nao voltou ao repouso");
      if (!epoch_complete_counted) begin
        completed_transactions=completed_transactions+1; epoch_complete_counted=1;
      end
      offer_extras(12);
      check(accepted==16 && transferred==16 && request_count==16,"Entrada ou transferencia extra apos DONE");
      for (k=0;k<16;k=k+1)
        check(dut.storage[k]===expected[k],$sformatf("Banco apos extras[%0d]: esperado=%h obtido=%h",k,expected[k],dut.storage[k]));
    end
  endtask

  task automatic full_transaction(input bit gaps);
    begin send_words(16,gaps); finish_transaction(); end
  endtask

  integer k, from_state, to_state, reset_phase;
  initial begin : test_sequence
    for (k=0;k<6;k=k+1) state_hits[k]=0;
    for (k=0;k<36;k=k+1) transition_hits[k]=0;
    if ($value$plusargs("CASE=%s",case_name)) begin end
    if ($value$plusargs("SEED=%d",seed)) begin end
    if ($value$plusargs("VCD=%s",vcd_path)) begin end
    if (seed<1) fail("SEED deve ser positivo");
    if (!(case_name=="reset_initial" || case_name=="capture_consecutive" ||
          case_name=="capture_valid_gaps" || case_name=="reject_extra_word" ||
          case_name=="ack_delay_sweep" || case_name=="hold_ack_high" ||
          case_name=="reset_during_capture" || case_name=="reset_during_transfer" ||
          case_name=="restart_after_reset")) fail("CASE desconhecido");
    input_rng=32'h13579bdf ^ seed;
    if (input_rng==0) input_rng=1;
    $dumpfile(vcd_path); $dumpvars(0,tb_sender);
    $display("TB_START MODULE=sender CASE=%s SEED=%0d PERIOD_NS=20",case_name,seed);
    configured=1; reset_epoch();
    if (case_name=="reset_during_capture") begin
      send_words(7,1);
      check(accepted==7 && transferred==0 && REQ===0,"Precondicao reset captura: esperado 7 entradas e nenhuma REQ");
      reset_epoch(); full_transaction(1);
    end else if (case_name=="reset_during_transfer") begin
      for (reset_phase=1;reset_phase<=4;reset_phase=reset_phase+1) begin
        send_words(16,0);
        case (reset_phase)
          1: wait (REQ===1 && ACK_SYNC===0 && protocol_phase==1);
          2: wait (REQ===1 && ACK_SYNC===1 && protocol_phase==2);
          3: wait (REQ===0 && ACK_SYNC===1 && protocol_phase==3);
          4: wait (REQ===0 && ACK_SYNC===0 && transferred>=1 && dut.state==S_WAIT_ACK_LOW);
        endcase
        $display("COVER RESET_TRANSFER_PHASE=%0d REQ=%b ACK_SYNC=%b transferred=%0d",reset_phase,REQ,ACK_SYNC,transferred);
        reset_transfer_phases=reset_transfer_phases+1;
        reset_transfer_phase_mask=reset_transfer_phase_mask | (1<<(reset_phase-1));
        reset_epoch();
      end
      full_transaction(1);
      check(reset_transfer_phase_mask==15,"Reset de transferencia nao cobriu as quatro subfases");
    end else if (case_name=="restart_after_reset") begin
      full_transaction(0); reset_epoch(); full_transaction(1);
      check(completed_transactions==2,"Reinicio deve completar exatamente duas transacoes");
    end else if (case_name=="reject_extra_word") begin
      send_words(16,0); offer_extras(12); finish_transaction();
      check(rejected_offers>=24,"Poucas tentativas adicionais exercitadas");
    end else full_transaction(case_name=="capture_valid_gaps");

    check(accepted==16 && transferred==16 && completed_transactions>=1,"Contagens finais incompletas");
    check(states_visited==63,$sformatf("Mascara de estados esperada=63 obtida=%0d",states_visited));
    check((transitions_visited & REQUIRED_TRANSITIONS)==REQUIRED_TRANSITIONS,"Transicoes funcionais obrigatorias ausentes");
    if (case_name=="capture_valid_gaps") check(input_gap_cycles>0,"Nao houve lacunas de IN_VALID");
    if (case_name=="ack_delay_sweep") begin
      check((ack_high_delay_seen & 31)==31,"Sweep nao cobriu atrasos ACK alto 0..4");
      check((ack_low_delay_seen & 15)==15,"Sweep nao cobriu atrasos ACK baixo 0..3");
    end
    if (case_name=="hold_ack_high") check(wait_ack_low_cycles>=320,"ACK alto nao foi prolongado suficientemente");
    for (k=0;k<6;k=k+1) $display("COVER_STATE MODULE=sender state=%s observations=%0d",state_name(k),state_hits[k]);
    for (from_state=0;from_state<6;from_state=from_state+1)
      for (to_state=0;to_state<6;to_state=to_state+1)
        if (transition_hits[from_state*6+to_state]>0)
          $display("COVER_TRANSITION MODULE=sender from=%s to=%s count=%0d",state_name(from_state),state_name(to_state),transition_hits[from_state*6+to_state]);
    $display("PASS MODULE=sender CASE=%s SEED=%0d",case_name,seed);
    $display("TB_RESULT {\"case\":\"%s\",\"seed\":%0d,\"status\":\"PASS\",\"accepted\":%0d,\"transferred\":%0d,\"checks\":%0d,\"completed_transactions\":%0d,\"states_visited\":%0d,\"transitions_visited\":%0d,\"total_accepted\":%0d,\"total_transferred\":%0d,\"req_rises\":%0d,\"ack_rises\":%0d,\"wait_ack_high_cycles\":%0d,\"wait_ack_low_cycles\":%0d,\"rejected_offers\":%0d,\"input_gap_cycles\":%0d,\"resets\":%0d,\"reset_transfer_phases\":%0d,\"reset_transfer_phase_mask\":%0d,\"stability_checks\":%0d,\"ack_high_delay_seen\":%0d,\"ack_low_delay_seen\":%0d}",case_name,seed,accepted,transferred,checks,completed_transactions,states_visited,transitions_visited,total_accepted,total_transferred,request_count,ack_count,wait_ack_high_cycles,wait_ack_low_cycles,rejected_offers,input_gap_cycles,resets,reset_transfer_phases,reset_transfer_phase_mask,stability_checks,ack_high_delay_seen,ack_low_delay_seen);
    $finish;
  end

  initial begin #2000000; fail("TIMEOUT global: Sender/modelo nao fizeram progresso"); end
endmodule

`default_nettype wire
