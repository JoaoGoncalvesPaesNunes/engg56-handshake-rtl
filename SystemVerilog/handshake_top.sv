`timescale 1ns/1ps
`default_nettype none

// Sender e Receiver são síncronos a clocks independentes. Apenas REQ e ACK
// passam por sincronizadores; DATA_LINK permanece estável por todo o handshake.
module handshake_top (
    input  logic        CLK_A,
    input  logic        CLK_B,
    input  logic        RESET,
    input  logic [15:0] DATA_IN,
    input  logic        IN_VALID,
    input  logic        OUT_READY,
    output logic        IN_READY,
    output logic        RX_DONE,
    output logic [15:0] DATA_OUT,
    output logic        OUT_VALID,
    output logic        OUT_DONE
);
    logic req;
    logic ack;
    logic [15:0] data_link;
    logic req_sync_b;
    logic ack_sync_a;
    logic reset_sender;
    logic reset_receiver;

    reset_sync u_reset_a (
        .CLK(CLK_A),
        .ASYNC_RESET(RESET),
        .SYNC_RESET(reset_sender)
    );

    reset_sync u_reset_b (
        .CLK(CLK_B),
        .ASYNC_RESET(RESET),
        .SYNC_RESET(reset_receiver)
    );

    cdc_sync u_req_sync (
        .CLK(CLK_B),
        .RESET_SYNC(reset_receiver),
        .ASYNC_IN(req),
        .SYNC_OUT(req_sync_b)
    );

    cdc_sync u_ack_sync (
        .CLK(CLK_A),
        .RESET_SYNC(reset_sender),
        .ASYNC_IN(ack),
        .SYNC_OUT(ack_sync_a)
    );

    sender u_sender (
        .CLK_A(CLK_A),
        .RESET_A(reset_sender),
        .DATA_IN(DATA_IN),
        .IN_VALID(IN_VALID),
        .ACK_SYNC(ack_sync_a),
        .IN_READY(IN_READY),
        .REQ(req),
        .DATA_LINK(data_link)
    );

    receiver u_receiver (
        .CLK_B(CLK_B),
        .RESET_B(reset_receiver),
        .REQ_SYNC(req_sync_b),
        .DATA_LINK(data_link),
        .OUT_READY(OUT_READY),
        .ACK(ack),
        .RX_DONE(RX_DONE),
        .DATA_OUT(DATA_OUT),
        .OUT_VALID(OUT_VALID),
        .OUT_DONE(OUT_DONE)
    );
endmodule

`default_nettype wire
