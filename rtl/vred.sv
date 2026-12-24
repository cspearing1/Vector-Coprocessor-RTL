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

logic [ELEN-1:0] acc_in;
logic [ELEN-1:0] acc_reg;
logic [ELEN-1:0] stage1_win_0, stage1_win_1;
logic [ELEN-1:0] lane_red_reg, lane_red;
logic pass_cnt_reg;
logic [$clog2(RED_OPS)-1:0] red_op_reg;
logic [ELEN-1:0] vs1_scalar_reg;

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
    acc_in = pass_cnt_reg ? acc_reg : vs1_scalar_reg;
    stage1_win_0    = '0;
    stage1_win_1    = '0;
    data_out        = '0;
    lane_red        = '0;
    //Stage 1 reduction across lanes
    case (red_op)
        3'b000: begin //Sum reduction
                    lane_red = ((result_lane0 + result_lane1) + (result_lane2 + result_lane3));
                end
        3'b001: begin//Signed max reduction
                    stage1_win_0 = smax(result_lane0, result_lane1);
                    stage1_win_1 = smax(result_lane2, result_lane3);
                    lane_red = smax(stage1_win_0, stage1_win_1);
        end
        3'b010: begin //Unsigned max reduction
                    stage1_win_0 = umax(result_lane0, result_lane1);
                    stage1_win_1 = umax(result_lane2, result_lane3);
                    lane_red = umax(stage1_win_0, stage1_win_1);
                end
        3'b011: begin //Signed min reduction
                    stage1_win_0 = smin(result_lane0, result_lane1);
                    stage1_win_1 = smin(result_lane2, result_lane3);
                    lane_red = smin(stage1_win_0, stage1_win_1);
                end
        3'b100: begin //Unsigned min reduction
                    stage1_win_0 = umin(result_lane0, result_lane1);
                    stage1_win_1 = umin(result_lane2, result_lane3);
                    lane_red = umin(stage1_win_0, stage1_win_1);
                end
        3'b101: begin //Bitwise AND reduction
                    lane_red = ((result_lane0 & result_lane1) & (result_lane2 & result_lane3));
                end
        3'b110: begin //Bitwise OR reduction
                    lane_red = ((result_lane0 | result_lane1) | (result_lane2 | result_lane3));
                end
        3'b111: begin //Bitwise XOR reduction
                    lane_red = ((result_lane0 ^ result_lane1) ^ (result_lane2 ^ result_lane3));
                end
        default: data_out = '0; // Default case
    endcase

    //Stage 2 reduction inlucidng accumulator/VS1 scalar based on the pass count
    case(red_op_reg)
        3'b000: begin //Sum reduction with accumulator/VS1 scalar
                    data_out = lane_red_reg + acc_in;
                end
        3'b001: begin//Signed max reduction with accumulator/VS1 scalar
                    data_out = smax(lane_red_reg, acc_in);
        end
        3'b010: begin //Unsigned max reduction with accumulator/VS1 scalar
                    data_out = umax(lane_red_reg, acc_in);
                end
        3'b011: begin //Signed min reduction with accumulator/VS1 scalar
                    data_out = smin(lane_red_reg, acc_in);
                end
        3'b100: begin //Unsigned min reduction with accumulator/VS1 scalar
                    data_out = umin(lane_red_reg, acc_in);
                end
        3'b101: begin //Bitwise AND reduction with accumulator/VS1 scalar
                    data_out = lane_red_reg & acc_in;
                end
        3'b110: begin //Bitwise OR reduction with accumulator/VS1 scalar
                    data_out = lane_red_reg | acc_in;
                end
        3'b111: begin //Bitwise XOR reduction with accumulator/VS1 scalar
                    data_out = lane_red_reg ^ acc_in;
                end
        default: data_out = '0; // Default case
    endcase
end

// Sequential logic to update the accumulator register on the rising edge of the clock
always_ff @(posedge clk or posedge rst) begin
    if (rst) begin
        acc_reg         <= '0; // Reset accumulator to zero
        lane_red_reg    <= '0; // Reset lane reduction register to zero
        pass_cnt_reg    <= '0; // Reset pass count register to zero
        red_op_reg      <= '0; // Reset reduction operation register to zero
        vs1_scalar_reg  <= '0; // Reset VS1 scalar register to zero
    end else begin
        lane_red_reg    <= lane_red; // Update lane reduction register for next pass
        pass_cnt_reg    <= pass_cnt; // Store the pass count for the next clock cycle
        red_op_reg      <= red_op; // Store the reduction operation for the next pass
        vs1_scalar_reg  <= vs1_scalar; // Store the scalar value for the next pass
        if (!pass_cnt) begin
        acc_reg         <= data_out; // Update accumulator with pass 0 output for next pass
    end
    end
end

// Waveform Dump for GTKWave
initial begin
    $dumpfile("vred.vcd");
    $dumpvars(0, vred);

end

endmodule
