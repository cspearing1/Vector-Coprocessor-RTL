import cocotb
from cocotb.triggers import Timer
import random

@cocotb.test()
async def test_port_b_mux(dut):
    dut.valu.value = 0
    dut.vred.value = 0
    dut.mem.value = 0
    dut.mux_sel.value = 0

    await Timer(10, unit="ns")

    for i in range(1000):
        ##Test Random values select mem

        dut.mem.value = random.getrandbits(128)
        dut.mux_sel.value = 0

        await Timer(10, unit="ns")
        assert dut.mem.value == dut.result.value, f"Failed test 1, expected {hex(dut.mem.value)}, got {hex(dut.result.value)}"

        await Timer(10, unit="ns")

        ##Test Random values select valu

        dut.valu.value = random.getrandbits(128)
        dut.mux_sel.value = 1

        await Timer(10, unit="ns")
        assert dut.valu.value == dut.result.value, f"Failed test 2, expected {hex(dut.valu.value)}, got {hex(dut.result.value)}"

        await Timer(10, unit="ns")

        ##Test Random values select vred

        dut.mux_sel.value = 2
        dut.vred.value = random.getrandbits(32)
        await Timer(10, unit="ns")
        extended_vred = int(dut.vred.value) & ((1 << 128) - 1)
        assert extended_vred == dut.result.value, f"Failed test 3, expected {hex(extended_vred)}, got {hex(dut.result.value)}"