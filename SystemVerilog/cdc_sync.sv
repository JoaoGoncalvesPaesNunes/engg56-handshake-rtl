`timescale 1ns/1ps
`default_nettype none

// Sincronizador de um controle de nível; não usar este módulo em cada bit
// do barramento bundled-data. Somente sync_ff2 chega à lógica funcional.
module cdc_sync (
    input  logic CLK,
    input  logic RESET_SYNC,
    input  logic ASYNC_IN,
    output logic SYNC_OUT
);
    (* ASYNC_REG = "TRUE" *) logic sync_ff1;
    (* ASYNC_REG = "TRUE" *) logic sync_ff2;

    always_ff @(posedge CLK or posedge RESET_SYNC) begin
        if (RESET_SYNC) begin
            sync_ff1 <= 1'b0;
            sync_ff2 <= 1'b0;
        end else begin
            sync_ff1 <= ASYNC_IN;
            sync_ff2 <= sync_ff1;
        end
    end

    assign SYNC_OUT = sync_ff2;
endmodule

`default_nettype wire
