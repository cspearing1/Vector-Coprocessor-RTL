import cocotb
from cocotb.triggers import Timer, RisingEdge
from cocotb.clock import Clock
import random

@cocotb.test()
async def test_vred(dut):
    clock = Clock(dut.clk, 10, unit="ns")  # Create a clock with a period of 10ns
    cocotb.start_soon(clock.start())  # Start the clock

    ##Initialise DUT Values

    ##Test randomised read

    ##Test randomised write

    ##Test Reset

    ##Test Reset during each phase