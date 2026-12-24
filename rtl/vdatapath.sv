`timescale 1ns/1ps

module vdatapath #(
    parameter int NUM_OPS = 4,
    parameter int RED_OPS = 8,
    parameter int ELEN = 32,
    parameter int NUM_REGS = 8,
    parameter int LANES = 4
) (
    input logic clk,
    input logic rst,

    //Scalar Core
    input logic [ELEN-1:0] rs1,

    //Control Signals
    //VRF Controls
    input logic wr_en,
    input logic [$clog2(NUM_REGS) - 1:0] wr_addr, rd_addr_a, rd_addr_b,
    input logic wr_bank_sel,
    input logic rd_bank_sel,

    //VRED Controls
    input logic [$clog2(RED_OPS) - 1:0] red_op,
    input logic pass_cnt,

    //VMEM Controls
    input logic mem_en,
    input logic is_store,
    input logic mem_gnt,
    input logic mem_rvalid,
    input logic [LANES * ELEN - 1:0] mem_rdata,
    output logic [LANES * ELEN - 1:0] mem_wdata,
    output logic [ELEN - 1:0] mem_addr,
    output logic mem_req,
    output logic mem_we,
    output logic mem_done,

    //MUX & Execution Controls
    input logic b_mux_sel,
    input logic [$clog2(NUM_OPS) - 1:0] alu_op,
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

logic [LANES * ELEN - 1:0] vmem_rd_data;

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
    .clk (clk),
    .rst (rst),
    .operand_a (rd_data_a),
    .operand_b (b_val),
    .alu_op (alu_op),
    .result (v_alu)
);
// =========================================================================
//VRED
// =========================================================================
vred #(
    .LANES(LANES),
    .ELEN(ELEN)
) u_vred (
    .clk (clk),
    .rst (rst),
    .pass_cnt (pass_cnt),
    .vs1_scalar (b_val [ELEN-1:0]),
    .red_op (red_op),
    .data_in (rd_data_a),
    .data_out (v_red)
);
// =========================================================================
//RES MUX
// =========================================================================
result_mux #(
    .LANES(LANES),
    .ELEN(ELEN)
) u_result_mux (
    .valu (v_alu),
    .vred (v_red),
    .mem (vmem_rd_data),
    .mux_sel (res_mux_sel),
    .result (res_mux_out)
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

// =========================================================================
//VMEM
// =========================================================================
vmem #(
    .LANES(LANES),
    .ELEN(ELEN)
) u_vmem (
    .clk (clk),
    .rst (rst),
    //Control Signals
    .mem_en (mem_en),
    .is_store (is_store),
    .pass_cnt (pass_cnt),
    .rs1 (rs1),
    .mem_done (mem_done),
    //Datapath Connects
    .rd_data_a (rd_data_a),
    .result_mux (vmem_rd_data),
    //External Memory Bus (OBI)
    .mem_gnt (mem_gnt),
    .mem_rvalid (mem_rvalid),
    .mem_rdata (mem_rdata),
    .mem_wdata (mem_wdata),
    .mem_addr (mem_addr),
    .mem_req (mem_req),
    .mem_we (mem_we)
);

// Waveform Dump for GTKWave
initial begin
    $dumpfile("vdatapath.vcd");
    $dumpvars(0, vdatapath);

end

endmodule
