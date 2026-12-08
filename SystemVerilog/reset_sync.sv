`timescale 1ns/1ps
`default_nettype none

// Reset local: asserção assíncrona e liberação após dois flancos de CLK.
module reset_sync (
    input  logic CLK,
    input  logic ASYNC_RESET,
    output logic SYNC_RESET
);
    (* ASYNC_REG = "TRUE" *) logic reset_ff1;
    (* ASYNC_REG = "TRUE" *) logic reset_ff2;

    always_ff @(posedge CLK or posedge ASYNC_RESET) begin
        if (ASYNC_RESET) begin
            reset_ff1 <= 1'b1;
            reset_ff2 <= 1'b1;
        end else begin
            reset_ff1 <= 1'b0;
            reset_ff2 <= reset_ff1;
        end
    end

    // O primeiro estágio serve exclusivamente ao segundo estágio.
    assign SYNC_RESET = reset_ff2;
endmodule

`default_nettype wire
