`timescale 1ns/1ps
`default_nettype none

// Uma transação por reset: captura o bloco inteiro antes de solicitar
// qualquer transferência e completa REQ alto/baixo e ACK alto/baixo por palavra.
module sender (
    input  logic        CLK_A,
    input  logic        RESET_A,
    input  logic [15:0] DATA_IN,
    input  logic        IN_VALID,
    input  logic        ACK_SYNC,
    output logic        IN_READY,
    output logic        REQ,
    output logic [15:0] DATA_LINK
);
    typedef enum logic [2:0] {
        S_CAPTURE       = 3'd0,
        S_LOAD          = 3'd1,
        S_ASSERT_REQ    = 3'd2,
        S_WAIT_ACK_HIGH = 3'd3,
        S_WAIT_ACK_LOW  = 3'd4,
        S_DONE          = 3'd5
    } sender_state_t;

    sender_state_t state;
    sender_state_t next_state;
    logic [4:0] capture_count;
    logic [4:0] transfer_count;
    logic [15:0] storage [0:15];

    always_comb begin
        next_state = state;
        IN_READY = 1'b0;

        if (!RESET_A && (state == S_CAPTURE) && (capture_count < 5'd16))
            IN_READY = 1'b1;

        case (state)
            S_CAPTURE: begin
                if (IN_VALID && IN_READY && (capture_count == 5'd15))
                    next_state = S_LOAD;
            end
            S_LOAD: begin
                if (transfer_count < 5'd16)
                    next_state = S_ASSERT_REQ;
                else
                    next_state = S_DONE;
            end
            S_ASSERT_REQ:
                next_state = S_WAIT_ACK_HIGH;
            S_WAIT_ACK_HIGH: begin
                if (ACK_SYNC)
                    next_state = S_WAIT_ACK_LOW;
            end
            S_WAIT_ACK_LOW: begin
                if (!ACK_SYNC) begin
                    if (transfer_count == 5'd15)
                        next_state = S_DONE;
                    else if (transfer_count < 5'd15)
                        next_state = S_LOAD;
                    else
                        next_state = S_DONE;
                end
            end
            S_DONE:
                next_state = S_DONE;
            default:
                next_state = S_DONE;
        endcase
    end

    // O banco não recebe reset: só dados aceitos são escritos e nenhuma palavra
    // é publicada antes da captura das 16 entradas desta transação.
    always_ff @(posedge CLK_A) begin
        if (!RESET_A && IN_VALID && IN_READY)
            storage[capture_count[3:0]] <= DATA_IN;
    end

    always_ff @(posedge CLK_A or posedge RESET_A) begin
        if (RESET_A) begin
            state          <= S_CAPTURE;
            capture_count  <= 5'd0;
            transfer_count <= 5'd0;
            REQ            <= 1'b0;
            DATA_LINK      <= 16'd0;
        end else begin
            state <= next_state;

            case (state)
                S_CAPTURE: begin
                    REQ <= 1'b0;
                    if (IN_VALID && IN_READY)
                        capture_count <= capture_count + 5'd1;
                end
                S_LOAD: begin
                    REQ <= 1'b0;
                    if (transfer_count < 5'd16)
                        DATA_LINK <= storage[transfer_count[3:0]];
                end
                S_ASSERT_REQ:
                    // DATA_LINK foi registrado no flanco A anterior.
                    REQ <= 1'b1;
                S_WAIT_ACK_HIGH: begin
                    if (ACK_SYNC)
                        REQ <= 1'b0;
                end
                S_WAIT_ACK_LOW: begin
                    REQ <= 1'b0;
                    // DATA_LINK fica estável também durante o retorno a zero.
                    if (!ACK_SYNC && (transfer_count < 5'd16))
                        transfer_count <= transfer_count + 5'd1;
                end
                S_DONE:
                    REQ <= 1'b0;
                default:
                    REQ <= 1'b0;
            endcase
        end
    end
endmodule

`default_nettype wire
