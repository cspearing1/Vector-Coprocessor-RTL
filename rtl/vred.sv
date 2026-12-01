`timescale 1ns/1ps

module vred #(
    parameter int RED_OPS = 8,
    parameter int LANES   = 4,
    parameter int ELEN    = 32

) (
    input logic clk,
    input logic rst,
    input logic pass_cnt,
    input logic [ELEN-1:0] vs1_scalar,
    input logic [$clog2(RED_OPS)-1:0] red_op,
    input logic [LANES*ELEN-1:0] data_in,

    output logic [ELEN-1:0] data_out
);

logic [ELEN-1:0] acc_reg;
logic [ELEN-1:0] stage1_win_0, stage1_win_1;

//Split the data_in into individual lanes for easier debugging and readability
logic [ELEN-1:0] result_lane0, result_lane1, result_lane2, result_lane3;
assign result_lane0 = data_in[ELEN-1:0];
assign result_lane1 = data_in[2*ELEN-1:ELEN];
assign result_lane2 = data_in[3*ELEN-1:2*ELEN];
assign result_lane3 = data_in[4*ELEN-1:3*ELEN];

//Signed and unsigned max functions for reduction operations
function automatic logic [ELEN-1:0] smax(input logic [ELEN-1:0] a, input logic [ELEN-1:0] b);
    return ($signed(a) > $signed(b)) ? a : b;
endfunction

function automatic logic [ELEN-1:0] umax(input logic [ELEN-1:0] a, input logic [ELEN-1:0] b);
    return (a > b) ? a : b;
endfunction

//Signed and unsigned min functions for reduction operations
function automatic logic [ELEN-1:0] smin(input logic [ELEN-1:0] a, input logic [ELEN-1:0] b);
    return ($signed(a) < $signed(b)) ? a : b;
endfunction

function automatic logic [ELEN-1:0] umin(input logic [ELEN-1:0] a, input logic [ELEN-1:0] b);
    return (a < b) ? a : b;
endfunction

//Combinational logic for reduction operations based on the red_op input
always_comb begin
    //Default assignment to avoid latches
    stage1_win_0 = '0;
    stage1_win_1 = '0;
    data_out = '0;
    case (red_op)
        3'b000: if (pass_cnt) begin //Sum reduction with accumulator
                    //Pass 1 Sum reduction with lanes and accumulator
                    data_out = result_lane0 + result_lane1 + result_lane2 + result_lane3 + acc_reg; // Sum of all lanes plus accumulator
                end else begin
                    //Pass 0 Sum reduction with lanes and scalar
                    data_out = result_lane0 + result_lane1 + result_lane2 + result_lane3 + vs1_scalar; // Sum with scalar
                end
        3'b001: if (pass_cnt) begin //Signed max reduction with accumulator
                    //Pass 1 Final max logic
                    stage1_win_0 = smax(result_lane0, result_lane1);
                    stage1_win_1 = smax(result_lane2, result_lane3);
                    data_out = smax(smax(stage1_win_0, stage1_win_1), acc_reg);
                end else begin
                    //Pass 0 accumulator logic
                    stage1_win_0 = smax(result_lane0, result_lane1);
                    stage1_win_1 = smax(result_lane2, result_lane3);
                    data_out = smax(smax(stage1_win_0, stage1_win_1), vs1_scalar);
                end
        3'b010: if (pass_cnt) begin //Unsigned max reduction with accumulator
                    //Pass 1 Final max logic
                    stage1_win_0 = umax(result_lane0, result_lane1);
                    stage1_win_1 = umax(result_lane2, result_lane3);
                    data_out = umax(umax(stage1_win_0, stage1_win_1), acc_reg);
                end else begin
                    //Pass 0 accumulator logic
                    stage1_win_0 = umax(result_lane0, result_lane1);
                    stage1_win_1 = umax(result_lane2, result_lane3);
                    data_out = umax(umax(stage1_win_0, stage1_win_1), vs1_scalar);
                end
        3'b011: if (pass_cnt) begin //Signed min reduction with accumulator
                    //Pass 1 Final min logic
                    stage1_win_0 = smin(result_lane0, result_lane1);
                    stage1_win_1 = smin(result_lane2, result_lane3);
                    data_out = smin(smin(stage1_win_0, stage1_win_1), acc_reg);
                end else begin
                    //Pass 0 accumulator logic
                    stage1_win_0 = smin(result_lane0, result_lane1);
                    stage1_win_1 = smin(result_lane2, result_lane3);
                    data_out = smin(smin(stage1_win_0, stage1_win_1), vs1_scalar);
                end
        3'b100: if (pass_cnt) begin //Unsigned min reduction with accumulator
                    //Pass 1 Final min logic
                    stage1_win_0 = umin(result_lane0, result_lane1);
                    stage1_win_1 = umin(result_lane2, result_lane3);
                    data_out = umin(umin(stage1_win_0, stage1_win_1), acc_reg);
                end else begin
                    //Pass 0 accumulator logic
                    stage1_win_0 = umin(result_lane0, result_lane1);
                    stage1_win_1 = umin(result_lane2, result_lane3);
                    data_out = umin(umin(stage1_win_0, stage1_win_1), vs1_scalar);
                end
        3'b101: if (pass_cnt) begin //Bitwise AND reduction with accumulator
                    //Pass 1 Final AND logic
                    data_out = result_lane0 & result_lane1 & result_lane2 & result_lane3 & acc_reg; // Bitwise AND of all lanes and accumulator
                end else begin
                    //Pass 0 accumulator logic
                    data_out = result_lane0 & result_lane1 & result_lane2 & result_lane3 & vs1_scalar; // Bitwise AND with scalar
                end
        3'b110: if (pass_cnt) begin //Bitwise OR reduction with accumulator
                    //Pass 1 Final OR logic
                    data_out = result_lane0 | result_lane1 | result_lane2 | result_lane3 | acc_reg; // Bitwise OR of all lanes and accumulator
                end else begin
                    //Pass 0 accumulator logic
                    data_out = result_lane0 | result_lane1 | result_lane2 | result_lane3 | vs1_scalar; // Bitwise OR with scalar
                end
        3'b111: if (pass_cnt) begin //Bitwise XOR reduction with accumulator
                    //Pass 1 Final XOR logic
                    data_out = result_lane0 ^ result_lane1 ^ result_lane2 ^ result_lane3 ^ acc_reg; // Bitwise XOR of all lanes and accumulator
                end else begin
                    //Pass 0 accumulator logic
                    data_out = result_lane0 ^ result_lane1 ^ result_lane2 ^ result_lane3 ^ vs1_scalar; // Bitwise XOR with scalar
                end
        default: data_out = '0; // Default case
    endcase
end

// Sequential logic to update the accumulator register on the rising edge of the clock
always_ff @(posedge clk or posedge rst) begin
    if (rst) begin
        acc_reg <= '0; // Reset accumulator to zero
    end else if (pass_cnt) begin
        acc_reg <= acc_reg; // Hold accumulator value during pass 1 operations
    end
    else begin
        acc_reg <= data_out; // Update accumulator with pass 0 output for next pass
    end
end

// Waveform Dump for GTKWave
initial begin
    $dumpfile("vred.vcd");
    $dumpvars(0, vred);

end

endmodule
