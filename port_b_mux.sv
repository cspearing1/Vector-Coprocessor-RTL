`timescale 1ns/1ps

module port_b_mux #(
    parameter int LANES   = 4,
    parameter int ELEN    = 32
) (
    input logic [LANES * ELEN - 1:0] port_b,
    input logic [ELEN - 1:0] rs1,
    input logic mux_sel,

    output logic [LANES * ELEN - 1 :0] b_val
);

logic [LANES * ELEN - 1: 0] extended_rs1;

always_comb begin
    extended_rs1 = {LANES{rs1}};
    b_val = mux_sel ? extended_rs1 : port_b;
end

// Waveform Dump for GTKWave
initial begin
    $dumpfile("port_b_mux.vcd");
    $dumpvars(0, port_b_mux);

end
endmodule
