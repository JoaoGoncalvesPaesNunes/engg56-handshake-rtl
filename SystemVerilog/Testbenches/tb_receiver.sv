`timescale 1ns/1ps
`default_nettype none

// Teste isolado: REQ_SYNC já pertence ao domínio B. O modelo de Sender
// respeita as quatro fases e não deriva o conteúdo esperado do RTL observado.
module tb_receiver;
  logic CLK_B = 1'b0;
  logic RESET_B = 1'b0;
  logic REQ_SYNC = 1'b0;
  logic [15:0] DATA_LINK = 16'd0;
  logic OUT_READY = 1'b0;
  wire ACK, RX_DONE, OUT_VALID, OUT_DONE;
  wire [15:0] DATA_OUT;

  receiver dut (
    .CLK_B(CLK_B), .RESET_B(RESET_B), .REQ_SYNC(REQ_SYNC),
    .DATA_LINK(DATA_LINK), .OUT_READY(OUT_READY), .ACK(ACK),
    .RX_DONE(RX_DONE), .DATA_OUT(DATA_OUT), .OUT_VALID(OUT_VALID),
    .OUT_DONE(OUT_DONE)
  );

  string case_name = "receive_consecutive";
  string vcd_path = "waveform.vcd";
  integer seed = 1;
  integer arg_status;
  bit configured = 0;
  bit ready_enable = 0;
  integer ready_mode = 0;
  reg [31:0] ready_rng = 32'd1;
  integer b_edges = 0;
  integer epoch = 0;
  integer received = 0, delivered = 0;
  integer requests = 0, acknowledgements = 0, handshake_cycles = 0;
  integer protocol_phase = 0;
  integer checks = 0, completed_transactions = 0;
  integer resets = 0, reset_async_checks = 0;
  integer states_visited = 0, transitions = 0;
  integer stall_checks = 0, ready_transitions = 0;
  integer req_high_hold_checks = 0, extra_req_attempts = 0;
  integer handshake_reset_phases = 0, output_reset_positions = 0;
  integer total_received = 0, total_delivered = 0;
  bit epoch_completed = 0, bus_locked = 0;
  bit allow_extra_req = 0, extra_active = 0;
  logic [15:0] locked_data = 16'd0;
  logic [15:0] golden [0:15];

  always #15 CLK_B = ~CLK_B;

  function automatic string state_name(input integer value);
    case (value)
      0: state_name = "R_WAIT_REQ";
      1: state_name = "R_CAPTURE";
      2: state_name = "R_WAIT_REQ_LOW";
      3: state_name = "R_PREP_OUTPUT";
      4: state_name = "R_OUTPUT";
      5: state_name = "R_DONE";
      default: state_name = "INVALID";
    endcase
  endfunction

  function automatic [31:0] rng_next(input [31:0] value);
    reg [31:0] x;
    begin
      x = value ^ (value << 13);
      x = x ^ (x >> 17);
      rng_next = x ^ (x << 5);
    end
  endfunction

  // Dezesseis padrões distintos expõem inversão, duplicação e perda de bits.
  // XOR com seed/época altera o bloco sem mudar a unicidade dos dezesseis dados.
  function automatic [15:0] word_pattern(input integer index, input integer tag);
    reg [15:0] base;
    begin
      case (index)
        0: base=16'h0000; 1: base=16'hffff; 2: base=16'h8000; 3: base=16'h0001;
        4: base=16'ha55a; 5: base=16'h5aa5; 6: base=16'h1234; 7: base=16'hfedc;
        8: base=16'h00ff; 9: base=16'hff00; 10: base=16'h5555; 11: base=16'haaaa;
        12: base=16'h7fff; 13: base=16'h8001; 14: base=16'h0f0f; default: base=16'hf0f0;
      endcase
      word_pattern = base ^ seed[15:0] ^ {tag[7:0],tag[7:0]};
    end
  endfunction

  task automatic emit_result(input string status);
    $display("TB_RESULT {\"case\":\"%s\",\"seed\":%0d,\"status\":\"%s\",\"received\":%0d,\"delivered\":%0d,\"completed_transactions\":%0d,\"checks\":%0d,\"states_visited\":%0d,\"stall_checks\":%0d,\"resets\":%0d,\"transitions\":%0d,\"handshake_reset_phases\":%0d,\"output_reset_positions\":%0d,\"req_high_hold_checks\":%0d,\"extra_req_attempts\":%0d,\"req_rises\":%0d,\"handshake_cycles\":%0d,\"total_received\":%0d,\"total_delivered\":%0d,\"reset_async_checks\":%0d,\"ready_transitions\":%0d}", case_name,seed,status,received,delivered,completed_transactions,checks,states_visited,stall_checks,resets,transitions,handshake_reset_phases,output_reset_positions,req_high_hold_checks,extra_req_attempts,requests,handshake_cycles,total_received,total_delivered,reset_async_checks,ready_transitions);
  endtask

  task automatic fail(input string message);
    begin
      $display("FAIL module=receiver CASE=%s SEED=%0d TIME_NS=%0.3f %s",case_name,seed,$realtime,message);
      $display("FAIL_SNAPSHOT expected_receive_count=%0d actual_receive_count=%0d expected_output_count=%0d actual_output_count=%0d",received,dut.receive_count,delivered,dut.output_count);
      if (delivered>=0 && delivered<16)
        $display("FAIL_SNAPSHOT output_index=%0d expected_DATA_OUT=golden[%0d]=%h actual_DATA_OUT=%h actual_OUT_VALID=%b actual_OUT_READY=%b",delivered,delivered,golden[delivered],DATA_OUT,OUT_VALID,OUT_READY);
      else
        $display("FAIL_SNAPSHOT output_index=%0d expected_DATA_OUT=NA_no_next_word_valid_index_range_0_to_15 actual_DATA_OUT=%h actual_OUT_VALID=%b actual_OUT_READY=%b",delivered,DATA_OUT,OUT_VALID,OUT_READY);
      $display("FAIL_SNAPSHOT actual_state=%s(%0d) actual_next_state=%s(%0d) protocol_phase=%0d RESET_B=%b REQ_SYNC=%b ACK=%b DATA_LINK=%h RX_DONE=%b OUT_DONE=%b requests=%0d acknowledgements=%0d handshake_cycles=%0d epoch=%0d",state_name(dut.state),dut.state,state_name(dut.next_state),dut.next_state,protocol_phase,RESET_B,REQ_SYNC,ACK,DATA_LINK,RX_DONE,OUT_DONE,requests,acknowledgements,handshake_cycles,epoch);
      emit_result("FAIL");
      $fatal(1,"Falha no testbench isolado do Receiver");
    end
  endtask

  task automatic check(input logic condition, input string message);
    begin
      checks = checks + 1;
      if (condition !== 1'b1) fail(message);
    end
  endtask

  task automatic prepare_golden;
    integer i, j;
    begin
      for (i=0; i<16; i=i+1) golden[i] = word_pattern(i,epoch);
      for (i=0; i<16; i=i+1)
        for (j=i+1; j<16; j=j+1)
          check(golden[i] !== golden[j],"Padrões de referência não são distintos");
    end
  endtask

  // OUT_READY só muda em negedge, antes da borda em que a saída é aceita.
  always @(negedge CLK_B) begin : ready_driver
    logic previous_ready;
    previous_ready = OUT_READY;
    if (RESET_B || !ready_enable) OUT_READY = 1'b0;
    else begin
      ready_rng = rng_next(ready_rng);
      if (ready_mode==1)
        OUT_READY = ((b_edges % 17)>=7) && (ready_rng[0] || ready_rng[3]);
      else OUT_READY = 1'b1;
    end
    if (configured && OUT_READY !== previous_ready) ready_transitions = ready_transitions+1;
  end

  // Cada reset inicia uma época: transações parciais não contaminam a referência.
  // As métricas globais e a cobertura de estados permanecem acumuladas no CASE.
  always @(posedge RESET_B) begin : reset_monitor
    integer previous_state;
    previous_state = dut.state;
    resets = resets+1;
    epoch = epoch+1;
    received = 0; delivered = 0;
    requests = 0; acknowledgements = 0; handshake_cycles = 0;
    protocol_phase = 0; epoch_completed = 0; bus_locked = 0;
    allow_extra_req = 0; extra_active = 0;
    #0.001;
    if (configured && RESET_B) begin
      reset_async_checks = reset_async_checks+1;
      check(dut.state===3'd0,"Reset assíncrono não levou a R_WAIT_REQ");
      check(dut.receive_count===5'd0 && dut.output_count===5'd0,"Reset não zerou os contadores");
      check(ACK===0 && RX_DONE===0 && OUT_DONE===0 && OUT_VALID===0 && DATA_OUT===16'd0,"Reset deixou saídas inseguras");
      states_visited = states_visited | 1;
      if (previous_state>=1 && previous_state<=5) begin
        transitions = transitions+1;
        $display("FSM_TRANSITION module=receiver CASE=%s SEED=%0d epoch=%0d TIME_NS=%0.3f from=%s to=R_WAIT_REQ condition=RESET_B_asserted",case_name,seed,epoch,$realtime,state_name(previous_state));
      end
    end
  end

  // Observador externo das quatro fases. ACK alto é o evento de recepção;
  // nenhum estado ou conteúdo interno do DUT define os dados do scoreboard.
  always @(REQ_SYNC or ACK) begin : protocol_monitor
    if (configured && !RESET_B) begin
      check((REQ_SYNC===0 || REQ_SYNC===1) && (ACK===0 || ACK===1),"REQ_SYNC/ACK desconhecido");
      if (allow_extra_req && handshake_cycles==16) begin
        check(ACK===0,"Receiver reconheceu uma requisição extra");
        if (REQ_SYNC && !extra_active) begin
          extra_active = 1;
          extra_req_attempts = extra_req_attempts+1;
        end
        if (!REQ_SYNC) extra_active = 0;
      end else begin
        case (protocol_phase)
          0: begin
            if (REQ_SYNC===1 && ACK===0) begin
              check(requests<16,"17ª requisição em uma transação normal");
              check(!bus_locked,"Requisição nova antes do retorno de ACK");
              locked_data = DATA_LINK;
              bus_locked = 1;
              requests = requests+1;
              protocol_phase = 1;
            end else check(REQ_SYNC===0 && ACK===0,"ACK sem requisição");
          end
          1: begin
            if (REQ_SYNC===1 && ACK===1) begin
              check(received<16,"Mais de 16 palavras recebidas");
              check(DATA_LINK===golden[received],"Recepção fora de ordem/conteúdo esperado");
              received = received+1;
              total_received = total_received+1;
              acknowledgements = acknowledgements+1;
              check(acknowledgements==requests,"ACK duplicado ou sem REQ correspondente");
              protocol_phase = 2;
            end else check(REQ_SYNC===1 && ACK===0,"REQ caiu antes de ACK alto");
          end
          2: begin
            if (REQ_SYNC===0 && ACK===1) protocol_phase = 3;
            else check(REQ_SYNC===1 && ACK===1,"ACK caiu antes de REQ baixo");
          end
          3: begin
            if (REQ_SYNC===0 && ACK===0) begin
              handshake_cycles = handshake_cycles+1;
              check(handshake_cycles<=16,"17º handshake concluído");
              bus_locked = 0;
              protocol_phase = 0;
            end else check(REQ_SYNC===0 && ACK===1,"REQ nova antes do último ACK baixo");
          end
          default: fail("Fase inválida do observador de protocolo");
        endcase
      end
    end
  end

  always @(DATA_LINK) begin
    if (configured && !RESET_B && bus_locked)
      check(DATA_LINK===locked_data,"Modelo Sender alterou dados durante o handshake");
  end

  // Valores pré-borda determinam a aceitação; os valores pós-NBA são observados
  // um passo de precisão depois. O scoreboard não lê DATA_OUT após ele avançar.
  always @(posedge CLK_B) begin : clock_monitor
    integer old_state, old_receive, old_output, i;
    logic old_reset, old_req, old_ack, old_valid, old_ready;
    logic old_rx_done, old_out_done;
    logic [15:0] old_data;
    b_edges = b_edges+1;
    old_state=dut.state; old_receive=dut.receive_count; old_output=dut.output_count;
    old_reset=RESET_B; old_req=REQ_SYNC; old_ack=ACK;
    old_valid=OUT_VALID; old_ready=OUT_READY; old_data=DATA_OUT;
    old_rx_done=RX_DONE; old_out_done=OUT_DONE;
    if (configured && !old_reset) begin
      check((^dut.state)!==1'bx && old_state>=0 && old_state<=5,"Estado Receiver inválido/desconhecido");
      states_visited = states_visited | (1 << old_state);
      if (old_valid && old_ready) begin
        check(old_rx_done===1 && received==16 && handshake_cycles==16,"Saída antes da recepção completa");
        check(delivered<16,"17ª palavra externa aceita");
        check(old_data===golden[delivered],$sformatf("Saída %0d incorreta: obtido=%h esperado=%h",delivered,old_data,golden[delivered]));
        delivered = delivered+1;
        total_delivered = total_delivered+1;
      end
      if (old_valid && !old_ready) stall_checks=stall_checks+1;
      if (old_state==2 && old_req) req_high_hold_checks=req_high_hold_checks+1;
      #0.001;
      if (!RESET_B) begin
        check(dut.receive_count===received,"receive_count difere dos ACKs de recepção observados");
        check(dut.output_count===delivered,"output_count difere das aceitações externas");
        check(dut.receive_count<=16 && dut.output_count<=16,"Contador ultrapassou 16");
        check((^dut.state)!==1'bx && dut.state<=5,"Estado pós-NBA inválido");
        states_visited = states_visited | (1 << dut.state);
        if (old_state==1) begin
          check(old_req===1 && old_ack===0 && old_receive<16,"Captura sem requisição válida");
          check(dut.receive_count==old_receive+1 && ACK===1,"R_CAPTURE não capturou exatamente uma palavra");
        end else check(dut.receive_count==old_receive,"Banco recebeu fora de R_CAPTURE");
        for (i=0; i<received; i=i+1)
          check(dut.storage[i]===golden[i],$sformatf("storage[%0d] perdeu/duplicou/alterou a palavra",i));
        if (OUT_VALID) begin
          check(RX_DONE===1 && received==16 && handshake_cycles==16,"OUT_VALID antes de RX_DONE/último ACK baixo");
          check(DATA_OUT===golden[delivered],"Palavra apresentada na saída não é a próxima esperada");
        end
        if (RX_DONE) check(received==16 && handshake_cycles==16 && ACK===0,"RX_DONE prematuro");
        if (!old_rx_done && RX_DONE)
          check(old_state==2 && old_receive==16 && old_req===0 && ACK===0,"RX_DONE não coincidiu com ACK baixo do último handshake");
        if (old_rx_done) check(RX_DONE===1,"RX_DONE deixou de ser persistente");
        if (OUT_DONE) check(delivered==16 && OUT_VALID===0,"OUT_DONE antes da 16ª saída aceita");
        if (!old_out_done && OUT_DONE) begin
          check(old_valid===1 && old_ready===1 && old_output==15,"OUT_DONE não seguiu a 16ª aceitação");
          check(!epoch_completed,"Transação contada mais de uma vez");
          epoch_completed=1;
          completed_transactions=completed_transactions+1;
        end
        if (old_out_done) check(OUT_DONE===1,"OUT_DONE deixou de ser persistente");
        if (old_valid && !old_ready)
          check(OUT_VALID===1 && DATA_OUT===old_data,"DATA_OUT/OUT_VALID mudaram sob backpressure");
        case (old_state)
          0: if (old_req && old_receive<16) check(dut.state===3'd1,"R_WAIT_REQ não foi para R_CAPTURE com REQ");
             else check(dut.state===3'd0,"R_WAIT_REQ avançou sem REQ");
          1: check(dut.state===3'd2,"R_CAPTURE não foi para R_WAIT_REQ_LOW");
          2: if (old_req) check(dut.state===3'd2,"R_WAIT_REQ_LOW abandonou REQ alto");
             else if (old_receive==16) check(dut.state===3'd3,"Último ACK baixo não iniciou R_PREP_OUTPUT");
             else check(dut.state===3'd0,"Handshake intermediário não voltou a R_WAIT_REQ");
          3: check(old_rx_done===1 && old_receive==16 && dut.state===3'd4,"R_PREP_OUTPUT não preparou a saída do bloco completo");
          4: if (old_valid && old_ready && old_output==15) check(dut.state===3'd5,"16ª saída não levou a R_DONE");
             else check(dut.state===3'd4,"R_OUTPUT terminou sem a 16ª aceitação");
          5: check(dut.state===3'd5 && ACK===0 && OUT_VALID===0,"R_DONE rearmou sem reset");
          default: fail("Estado de origem desconhecido");
        endcase
        if (old_state!=dut.state) begin
          transitions=transitions+1;
          $display("FSM_TRANSITION module=receiver CASE=%s SEED=%0d epoch=%0d TIME_NS=%0.3f from=%s to=%s REQ_SYNC=%b ACK_before=%b OUT_VALID=%b OUT_READY=%b received_before=%0d delivered_before=%0d RX_DONE_before=%b",case_name,seed,epoch,$realtime,state_name(old_state),state_name(dut.state),old_req,old_ack,old_valid,old_ready,old_receive,old_output,old_rx_done);
        end
      end
    end
  end

  // O chamador se posiciona no negedge. O offset exerce assertion assíncrona
  // antes da próxima borda ativa, inclusive quando CLK_B não atualizou a FSM.
  task automatic pulse_reset(input integer expected_phase);
    begin
      #0.123;
      case (expected_phase)
        1: check(REQ_SYNC===1 && ACK===0 && received==3 && dut.state===3'd1,"Pré-condição reset fase REQ alto/ACK baixo não ocorreu");
        2: check(REQ_SYNC===1 && ACK===1 && received==4,"Pré-condição reset fase ACK alto não ocorreu");
        3: check(REQ_SYNC===0 && ACK===1 && received==4,"Pré-condição reset fase REQ baixo/ACK alto não ocorreu");
        4: check(REQ_SYNC===0 && ACK===0 && received==4 && handshake_cycles==4,"Pré-condição reset fase ACK baixo não ocorreu");
        default: begin end
      endcase
      RESET_B=1; configured=1; ready_enable=0; OUT_READY=0; REQ_SYNC=0; DATA_LINK=0;
      #0.010;
      check(dut.state===3'd0 && dut.receive_count===0 && dut.output_count===0,"Reset não reinicializou FSM/contadores sem esperar clock");
      check(ACK===0 && RX_DONE===0 && OUT_DONE===0 && OUT_VALID===0,"Reset assíncrono não limpou controle/validade");
      repeat (3) @(negedge CLK_B);
      prepare_golden();
      #0.271; RESET_B=0;
      repeat (2) @(negedge CLK_B);
      check(received==0 && delivered==0 && ACK===0 && RX_DONE===0 && OUT_DONE===0 && OUT_VALID===0,"Dados/flags antigos reapareceram após reset");
    end
  endtask

  task automatic clean_reset;
    begin @(negedge CLK_B); pulse_reset(-1); end
  endtask

  task automatic start_request(input integer index);
    begin
      check(REQ_SYNC===0 && ACK===0,"Modelo Sender iniciou antes do retorno ao repouso");
      @(negedge CLK_B); DATA_LINK=golden[index];
      @(negedge CLK_B); REQ_SYNC=1;
    end
  endtask

  task automatic send_word(input integer index, input integer hold_cycles);
    integer held_received, k;
    begin
      start_request(index);
      wait (ACK===1);
      #0.001;
      held_received=received;
      check(held_received==index+1,"ACK não correspondeu à palavra oferecida");
      for (k=0; k<hold_cycles; k=k+1) begin
        @(negedge CLK_B);
        #0.001;
        check(REQ_SYNC===1 && ACK===1 && received==held_received,"REQ prolongado causou captura extra ou ACK instável");
      end
      @(negedge CLK_B); REQ_SYNC=0;
      wait (ACK===0);
      #0.001;
      check(handshake_cycles==index+1,"Quarta fase do handshake não foi concluída");
    end
  endtask

  task automatic send_block(input integer hold_cycles);
    integer i;
    begin for (i=0; i<16; i=i+1) send_word(i,hold_cycles); end
  endtask

  task automatic finish_output;
    begin
      wait (OUT_DONE===1);
      #0.002;
      check(received==16 && delivered==16 && requests==16 && acknowledgements==16 && handshake_cycles==16,"Transação não terminou com exatamente 16 eventos de cada tipo");
      check(epoch_completed && RX_DONE===1 && OUT_VALID===0 && ACK===0,"Fim da transação inconsistente");
      repeat (8) @(negedge CLK_B);
      check(received==16 && delivered==16 && RX_DONE===1 && OUT_DONE===1,"Flags/contagens mudaram depois da conclusão");
    end
  endtask

  task automatic complete_block(input integer hold_cycles);
    begin ready_mode=0; ready_enable=1; send_block(hold_cycles); finish_output(); end
  endtask

  task automatic attempt_extra_request(input integer tag);
    integer saved_delivered;
    begin
      check(received==16 && handshake_cycles==16 && ACK===0,"Teste extra não começou após o bloco completo");
      saved_delivered=delivered;
      allow_extra_req=1;
      @(negedge CLK_B); DATA_LINK=16'hdead ^ tag[15:0];
      @(negedge CLK_B); REQ_SYNC=1;
      repeat (8) begin
        @(negedge CLK_B);
        check(ACK===0 && received==16 && dut.receive_count===16,"Requisição extra foi aceita pelo Receiver");
        check(delivered==saved_delivered,"Saída avançou durante teste extra sem aceitação permitida");
      end
      REQ_SYNC=0;
      #0.001; allow_extra_req=0;
    end
  endtask

  task automatic test_handshake_resets;
    integer phase, i;
    begin
      for (phase=1; phase<=4; phase=phase+1) begin
        if (phase>1) clean_reset();
        ready_enable=0;
        for (i=0; i<3; i=i+1) send_word(i,0);
        start_request(3);
        if (phase==1) begin
          @(posedge CLK_B); #0.001;
          check(dut.state===3'd1 && ACK===0,"REQ não armou R_CAPTURE antes do reset");
          @(negedge CLK_B);
        end else begin
          wait (ACK===1);
          @(negedge CLK_B);
          if (phase>=3) REQ_SYNC=0;
          if (phase==4) begin wait (ACK===0); @(negedge CLK_B); end
        end
        handshake_reset_phases=handshake_reset_phases+1;
        pulse_reset(phase);
        complete_block(0);
      end
      check(handshake_reset_phases==4,"Nem todas as quatro fases receberam reset");
    end
  endtask

  task automatic test_output_resets;
    integer position;
    begin
      for (position=0; position<2; position=position+1) begin
        if (position>0) clean_reset();
        ready_enable=0;
        send_block(0);
        wait (OUT_VALID===1);
        #0.002;
        if (position==1) begin
          ready_enable=1; ready_mode=0;
          wait (delivered==7);
        end
        @(negedge CLK_B); ready_enable=0; OUT_READY=0;
        #0.001;
        check(dut.state===3'd4 && OUT_VALID===1 && RX_DONE===1 && OUT_DONE===0,"Reset de saída sem saída válida real em progresso");
        if (position==0) check(delivered==0,"Primeiro reset não ocorreu antes da primeira aceitação");
        else check(delivered==7,"Segundo reset não ocorreu após exatamente sete aceitações");
        output_reset_positions=output_reset_positions+1;
        pulse_reset(-1);
        complete_block(0);
      end
      check(output_reset_positions==2,"Posições de reset na saída incompletas");
    end
  endtask

  initial begin
    arg_status=$value$plusargs("CASE=%s",case_name);
    arg_status=$value$plusargs("SEED=%d",seed);
    arg_status=$value$plusargs("VCD=%s",vcd_path);
    ready_rng=32'h5a13c0de ^ seed;
    if (ready_rng==0) ready_rng=1;
    $dumpfile(vcd_path);
    $dumpvars(0,tb_receiver);
    check(seed>=0,"SEED deve ser não negativa");
    // Icarus/vvp 12.0: usar comparações de string como nos demais TBs;
    // case com seletor string pode abortar o runtime antes do primeiro ciclo.
    if (!(case_name=="reset_initial" || case_name=="receive_consecutive" ||
          case_name=="req_held_high" || case_name=="backpressure_varied" ||
          case_name=="rx_done_sticky" || case_name=="out_done_sticky" ||
          case_name=="reject_extra_req" || case_name=="reset_during_handshake" ||
          case_name=="reset_during_output" || case_name=="restart_after_reset"))
      fail("CASE desconhecido");
    pulse_reset(-1);
    if (case_name=="reset_initial") begin
        repeat (5) @(negedge CLK_B);
        check(dut.state===3'd0 && ACK===0 && RX_DONE===0 && OUT_VALID===0,"Receiver não aguardou requisição após reset");
        complete_block(0);
    end else if (case_name=="receive_consecutive") complete_block(0);
    else if (case_name=="req_held_high") begin
        complete_block(12);
        check(req_high_hold_checks>=128,"REQ prolongado não foi realmente exercitado");
    end else if (case_name=="backpressure_varied") begin
        ready_enable=0;
        send_block(0);
        wait (OUT_VALID===1);
        repeat (45) @(negedge CLK_B);
        check(delivered==0 && RX_DONE===1 && OUT_DONE===0,"Backpressure inicial não reteve a primeira palavra");
        ready_mode=1; ready_enable=1;
        finish_output();
        check(stall_checks>=40 && ready_transitions>1,"Backpressure variado não foi exercitado");
    end else if (case_name=="rx_done_sticky") begin
        ready_enable=0;
        send_block(0);
        wait (OUT_VALID===1);
        repeat (60) @(negedge CLK_B);
        check(RX_DONE===1 && OUT_DONE===0 && delivered==0,"RX_DONE não persistiu enquanto a saída estava bloqueada");
        ready_enable=1;
        finish_output();
    end else if (case_name=="out_done_sticky") begin
        complete_block(0);
        repeat (48) @(negedge CLK_B);
        check(OUT_DONE===1 && RX_DONE===1 && OUT_VALID===0 && delivered==16,"OUT_DONE não persistiu no estado terminal");
    end else if (case_name=="reject_extra_req") begin
        ready_enable=0;
        send_block(0);
        wait (OUT_VALID===1);
        attempt_extra_request(1);
        ready_enable=1;
        finish_output();
        attempt_extra_request(2);
        check(extra_req_attempts==2,"Extras não foram tentadas durante saída e após R_DONE");
    end else if (case_name=="reset_during_handshake") test_handshake_resets();
    else if (case_name=="reset_during_output") test_output_resets();
    else if (case_name=="restart_after_reset") begin
        complete_block(0);
        check(completed_transactions==1,"Primeiro bloco não foi concluído antes do novo reset");
        clean_reset();
        complete_block(0);
        check(completed_transactions==2,"Reinício não produziu duas transações completas");
    end
    check(received==16 && delivered==16 && completed_transactions>=1,"CASE terminou sem uma transação completa final");
    check(states_visited==63,"Nem todos os seis estados reais do Receiver foram visitados");
    check(checks>0 && reset_async_checks>0,"Checagens/reset não foram exercitados");
    if (case_name=="restart_after_reset") check(completed_transactions==2,"Quantidade de transações no reinício incorreta");
    emit_result("PASS");
    $finish;
  end

  initial begin
    #2000000;
    fail("Timeout global: Receiver/modelo não progrediu no cenário permitido");
  end
endmodule

`default_nettype wire
