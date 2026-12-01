`timescale 1ns/1ps

module vdatapath #(
    parameter int ELEN = 32,
    parameter int NUM_REGS = 8,
    parameter int LANES = 4
) (
    input logic clk,
    input logic rst,

    //Scalar Core
    input logic [ELEN-1:0] rs1,

    //Vector Memory
    input logic [LANES * ELEN - 1:0] vmem_rd_data,

    //Control Signals
    //VRF Controls
    input logic wr_en,
    input logic [$clog2(NUM_REGS) - 1:0] wr_addr, rd_addr_a, rd_addr_b,
    input logic wr_bank_sel,
    input logic rd_bank_sel,

    //MUX & Execution Controls
    input logic b_mux_sel,
    input logic [3:0] valu_op,
    input logic [1:0] res_mux_sel,
    input logic res_reg_en,

    //Datapath Output Monitors
    output logic [LANES * ELEN - 1:0] wb_data_out,
    output logic [ELEN - 1: 0] v_red_out
);

//Internal Datapath Interconnect Wires
logic [LANES * ELEN - 1:0] rd_data_a;
logic [LANES * ELEN - 1:0] rd_data_b;
logic [LANES * ELEN - 1:0] b_val;

logic [LANES * ELEN - 1:0] v_alu;
logic [ELEN - 1:0] v_red;

logic [LANES * ELEN - 1:0] res_mux_out;
logic [LANES * ELEN - 1:0] wb_data;

assign wb_data_out = wb_data;
assign v_red_out = v_red;
// =========================================================================
//VRF
// =========================================================================
vreg #(
    .ELEN(ELEN),
    .NUM_REGS(NUM_REGS),
    .LANES(LANES)
) u_vreg (
    .clk (clk),
    .wr_data (wb_data),
    .wr_en (wr_en),
    .wr_addr (wr_addr),
    .wr_bank_sel (wr_bank_sel),
    .rd_bank_sel (rd_bank_sel),
    .rd_addr_a (rd_addr_a),
    .rd_data_a (rd_data_a),
    .rd_addr_b (rd_addr_b),
    .rd_data_b (rd_data_b)
);
// =========================================================================
//Port B MUX
// =========================================================================
port_b_mux #(
    .LANES(LANES),
    .ELEN(ELEN)
) u_port_b_mux (
    .port_b (rd_data_b),
    .rs1 (rs1),
    .mux_sel (b_mux_sel),
    .b_val (b_val)
);
// =========================================================================
//VALU
// =========================================================================
valu #(
    .LANES(LANES),
    .ELEN(ELEN)
) u_valu (
    .a_val (rd_data_a),
    .b_val (b_val),
    .alu_op (valu_op),
    .v_alu (v_alu)
);
// =========================================================================
//VRED
// =========================================================================
vred #(
    .LANES(LANES),
    .ELEN(ELEN)
) u_vred (
    .a_val (rd_data_a),
    .b_val (b_val),
    .v_red (v_red)
);
// =========================================================================
//RES MUX
// =========================================================================
result_mux #(
    .LANES(LANES),
    .ELEN(ELEN)
) u_result_mux (
    .v_alu (v_alu),
    .v_red (v_red),
    .mem (vmem_rd_data),
    .mux_sel (res_mux_sel),
    .result (res_mux_sel)
);
// =========================================================================
//RES REG
// =========================================================================
result_reg #(
    .LANES(LANES),
    .ELEN(ELEN)
) u_result_reg (
    .clk (clk),
    .rst (rst),
    .en (res_reg_en),
    .data_in (res_mux_out),
    .data_out (wb_data)
);

// Waveform Dump for GTKWave
initial begin
    $dumpfile("vdatapath.vcd");
    $dumpvars(0, vdatapath);

end

endmodule
