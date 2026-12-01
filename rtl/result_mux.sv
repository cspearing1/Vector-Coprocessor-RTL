`timescale 1ns/1ps

module result_mux #(
    parameter int LANES   = 4,
    parameter int ELEN    = 32
) (
    input logic [LANES * ELEN - 1:0] valu,
    input logic [ELEN - 1:0] vred,
    input logic [LANES * ELEN - 1:0] mem,
    input logic [1:0] mux_sel,

    output logic [LANES * ELEN - 1 :0] result
);

always_comb begin
    case (mux_sel)
        2'b00: result = mem;
        2'b01: result = valu;
        2'b10: result = {{(LANES-1)*ELEN{1'b0}}, vred};
        default: result = '0;
    endcase
end

// Waveform Dump for GTKWave
initial begin
    $dumpfile("result_mux.vcd");
    $dumpvars(0, result_mux);

end
endmodule
