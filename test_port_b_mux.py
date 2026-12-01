import cocotb
from cocotb.triggers import Timer
import random

@cocotb.test()
async def test_port_b_mux(dut):
    dut.port_b.value = 0
    dut.rs1.value = 0
    dut.mux_sel.value = 0

    await Timer(10, unit="ns")

    for i in range(1000):
        ##Test Random values select port_b

        dut.port_b.value = random.getrandbits(128)
        dut.mux_sel.value = 0

        await Timer(10, unit="ns")
        assert dut.port_b.value == dut.b_val.value, f"Failed test 1, expected {hex(dut.port_b.value)}, got {hex(dut.b_val.value)}"

        await Timer(10, unit="ns")

        ##Test Random values select rs1

        dut.mux_sel.value = 1
        dut.rs1.value = random.getrandbits(32)
        await Timer(10, unit="ns")
        broadcast_rs1 = sum(int(dut.rs1.value) << (i * 32) for i in range(4))
        assert broadcast_rs1 == dut.b_val.value, f"Failed test 2, expected {hex(broadcast_rs1)}, got {hex(dut.b_val.value)}"