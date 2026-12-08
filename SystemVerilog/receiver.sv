`timescale 1ns/1ps
`default_nettype none

// Recebe o bloco por handshake de quatro fases e só o apresenta externamente
// após a última fase ACK baixo. RX_DONE e OUT_DONE permanecem até reset.
module receiver (
    input  logic        CLK_B,
    input  logic        RESET_B,
    input  logic        REQ_SYNC,
    input  logic [15:0] DATA_LINK,
    input  logic        OUT_READY,
    output logic        ACK,
    output logic        RX_DONE,
    output logic [15:0] DATA_OUT,
    output logic        OUT_VALID,
    output logic        OUT_DONE
);
    typedef enum logic [2:0] {
        R_WAIT_REQ     = 3'd0,
        R_CAPTURE      = 3'd1,
        R_WAIT_REQ_LOW = 3'd2,
        R_PREP_OUTPUT  = 3'd3,
        R_OUTPUT       = 3'd4,
        R_DONE         = 3'd5
    } receiver_state_t;

    receiver_state_t state;
    receiver_state_t next_state;
    logic [4:0] receive_count;
    logic [4:0] output_count;
    logic [15:0] storage [0:15];

    always_comb begin
        next_state = state;

        case (state)
            R_WAIT_REQ: begin
                if (REQ_SYNC && (receive_count < 5'd16))
                    next_state = R_CAPTURE;
            end
            R_CAPTURE: begin
                if (receive_count < 5'd16)
                    next_state = R_WAIT_REQ_LOW;
                else
                    next_state = R_DONE;
            end
            R_WAIT_REQ_LOW: begin
                if (!REQ_SYNC) begin
                    if (receive_count == 5'd16)
                        next_state = R_PREP_OUTPUT;
                    else
                        next_state = R_WAIT_REQ;
                end
            end
            R_PREP_OUTPUT: begin
                if (RX_DONE && (receive_count == 5'd16))
                    next_state = R_OUTPUT;
                else
                    next_state = R_DONE;
            end
            R_OUTPUT: begin
                if (OUT_VALID && OUT_READY && (output_count == 5'd15))
                    next_state = R_DONE;
            end
            R_DONE:
                next_state = R_DONE;
            default:
                next_state = R_DONE;
        endcase
    end

    // Não há reset do banco. O estado R_CAPTURE dura um único ciclo B;
    // portanto uma requisição prolongada não provoca capturas duplicadas.
    always_ff @(posedge CLK_B) begin
        if (!RESET_B && (state == R_CAPTURE) && (receive_count < 5'd16))
            storage[receive_count[3:0]] <= DATA_LINK;
    end

    always_ff @(posedge CLK_B or posedge RESET_B) begin
        if (RESET_B) begin
            state         <= R_WAIT_REQ;
            receive_count <= 5'd0;
            output_count  <= 5'd0;
            ACK           <= 1'b0;
            RX_DONE       <= 1'b0;
            DATA_OUT      <= 16'd0;
            OUT_VALID     <= 1'b0;
            OUT_DONE      <= 1'b0;
        end else begin
            state <= next_state;

            case (state)
                R_WAIT_REQ:
                    ACK <= 1'b0;
                R_CAPTURE: begin
                    if (receive_count < 5'd16) begin
                        receive_count <= receive_count + 5'd1;
                        ACK <= 1'b1;
                    end else begin
                        ACK <= 1'b0;
                        OUT_VALID <= 1'b0;
                    end
                end
                R_WAIT_REQ_LOW: begin
                    if (!REQ_SYNC) begin
                        ACK <= 1'b0;
                        if (receive_count == 5'd16)
                            RX_DONE <= 1'b1;
                    end
                end
                R_PREP_OUTPUT: begin
                    ACK <= 1'b0;
                    // A última escrita terminou antes de ACK voltar a zero;
                    // RX_DONE já estava alto no início deste ciclo.
                    if (RX_DONE && (receive_count == 5'd16)) begin
                        DATA_OUT <= storage[0];
                        OUT_VALID <= 1'b1;
                        output_count <= 5'd0;
                    end else begin
                        OUT_VALID <= 1'b0;
                    end
                end
                R_OUTPUT: begin
                    ACK <= 1'b0;
                    if (OUT_VALID && OUT_READY && (output_count < 5'd16)) begin
                        output_count <= output_count + 5'd1;
                        if (output_count == 5'd15) begin
                            OUT_VALID <= 1'b0;
                            OUT_DONE <= 1'b1;
                        end else begin
                            // Aqui output_count está em 0..14; o índice é 1..15.
                            DATA_OUT <= storage[output_count[3:0] + 4'd1];
                        end
                    end
                    // Sem aceitação, DATA_OUT e OUT_VALID mantêm seus valores.
                end
                R_DONE: begin
                    ACK <= 1'b0;
                    OUT_VALID <= 1'b0;
                end
                default: begin
                    ACK <= 1'b0;
                    OUT_VALID <= 1'b0;
                end
            endcase
        end
    end
endmodule

`default_nettype wire
