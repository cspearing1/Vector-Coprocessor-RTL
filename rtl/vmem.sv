`timescale 1ns/1ps
module vmem #(
    parameter int LANES = 4,
    parameter int ELEN = 32
) (
    //System & Control
    input logic clk,
    input logic rst,
    input logic mem_en,
    input logic is_store,
    input logic pass_cnt,
    input logic [ELEN - 1:0] rs1,
    output logic mem_done,

    //Datapath
    input logic [LANES * ELEN - 1:0] rd_data_a,
    output logic [LANES *ELEN - 1:0] result_mux,

    //External Memory Bus (OBI)
    input logic mem_gnt,
    input logic mem_rvalid,
    input logic [LANES * ELEN - 1:0] mem_rdata,
    output logic [LANES * ELEN - 1:0] mem_wdata,
    output logic [ELEN - 1:0] mem_addr,
    output logic mem_req,
    output logic mem_we
);
localparam int PASSBYTES = (LANES * ELEN) / 8;
logic [1:0] state, next_state;

always_comb begin
    //Default Values
    mem_done = 1'b0;
    mem_wdata = rd_data_a;
    mem_addr = rs1 + (pass_cnt ? ELEN'(PASSBYTES) : '0);
    mem_req = 1'b0;
    mem_we = 1'b0;
    result_mux = '0;
    next_state = state;

    case (state)
        2'b00: begin            //IDLE
            if (mem_en) begin
                    next_state = 2'b01;
                end
        end
        2'b01: begin             //ADDR_PHASE
            mem_req = 1'b1;
            mem_we = is_store;
            if (mem_gnt) begin
                next_state = 2'b10;
            end
        end
        2'b10: begin             //DATA_PHASE
            if (mem_rvalid) begin
                mem_done = 1'b1;
                result_mux = mem_rdata;
                next_state = 2'b00;
            end
        end
        default: next_state = 2'b00;
    endcase
end

always_ff @(posedge clk or posedge rst) begin
    if (rst) begin
        state <= 2'b00;
    end else begin
        state <= next_state;
    end
end

// Waveform Dump for GTKWave
initial begin
    $dumpfile("vmem.vcd");
    $dumpvars(0, vmem);

end

endmodule
