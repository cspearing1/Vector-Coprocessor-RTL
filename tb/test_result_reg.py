import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
import random

@cocotb.test()
async def test_result_reg(dut):
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    dut.en.value = 0
    dut.rst.value = 1
    dut.data_in.value = 0

    await RisingEdge(dut.clk)
    dut.rst.value = 0
    await RisingEdge(dut.clk)

    for i in range (1000):
        await RisingEdge(dut.clk)

        ##Test data read
        dut.data_in.value = random.getrandbits(128)
        dut.en.value = 1

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        assert dut.data_in.value == dut.data_out.value, f"Test 1: Expected {hex(dut.data_in.value)}, got {hex(dut.data_out.value)}"
        dut.en.value = 0
        await RisingEdge(dut.clk)

        ##Test Reset
        dut.rst.value = 1
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        assert dut.data_out.value == 0, f"Test 2: Expected 0, got {hex(dut.data_out.value)}"
        dut.rst.value = 0
        await RisingEdge(dut.clk)

        ##Test data write without en
        dut.data_in.value = random.getrandbits(128)
        dut.en.value = 0

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        assert dut.data_out.value == 0, f"Test 3: Expected 0, got {hex(dut.data_out.value)}"
        await RisingEdge(dut.clk)