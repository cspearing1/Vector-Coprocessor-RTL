import cocotb
from cocotb.triggers import ReadOnly, Timer, RisingEdge
from cocotb.clock import Clock
import random

@cocotb.test()
async def test_vmem(dut):
    clock = Clock(dut.clk, 10, unit="ns")  # Create a clock with a period of 10ns
    cocotb.start_soon(clock.start())  # Start the clock

    ##Initialise DUT Values
    #System & Control Signals
    dut.rst.value = 1
    dut.mem_en.value = 0
    dut.is_store.value = 0
    dut.pass_cnt.value = 0
    dut.rs1.value = 0

    #Datapath Signals
    dut.rd_data_a.value = 0

    #External Memory Bus (OBI)
    dut.mem_gnt.value = 0
    dut.mem_rvalid.value = 0
    dut.mem_rdata.value = 0

    for i in range(1000):
        ##Test randomised read/write
        dut.rst.value = 1
        await RisingEdge(dut.clk)
        dut.rst.value = 0

        #IDLE
        expected_data = random.getrandbits(128)
        dut.mem_rdata.value = expected_data
        dut.mem_en.value = 1
        await RisingEdge(dut.clk)
        
        #ADDRESS PHASE
        dut.is_store.value = random.choice([0, 1])  # Randomly choose between read (0) and write (1)
        dut.mem_gnt.value = 1
        await ReadOnly()
        assert dut.mem_req.value == 1, "Memory request should be high during read operation"
        assert dut.mem_we.value == dut.is_store.value, "Memory write enable should match the operation type"
        await RisingEdge(dut.clk)
        
        #DATA PHASE
        dut.mem_rvalid.value = 1
        await ReadOnly()
        assert dut.mem_done.value == 1, "Memory done should be high when read data is valid"
        assert dut.result_mux.value == expected_data, f"Read data mismatch: expected {expected_data}, got {dut.result_mux.value.integer}"
        await RisingEdge(dut.clk)

        #BACK TO IDLE
        await ReadOnly()
        assert dut.state.value == 0, "State should return to IDLE after read operation"
        await RisingEdge(dut.clk)

    ##Test Reset

    ##Test Reset during each phase