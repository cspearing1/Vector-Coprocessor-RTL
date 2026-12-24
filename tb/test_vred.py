import cocotb
from cocotb.triggers import Timer, RisingEdge
from cocotb.clock import Clock
import random

@cocotb.test()
async def test_vred(dut):
    """Randomised verification test for the vector reduction module."""

    """Reset the DUT and initialize signals."""
    clock = Clock(dut.clk, 10, unit="ns")  # Create a clock with a period of 10ns
    cocotb.start_soon(clock.start())  # Start the clock

    dut.rst.value = 1
    dut.pass_cnt.value = 0
    dut.vs1_scalar.value = 0
    dut.red_op.value = 0
    dut.data_in.value = 0
    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock

    """Release reset"""
    dut.rst.value = 0
    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock

    """Test SUM operation"""
    """PASS 0 - SUM + vs1_scalar"""
    dut.pass_cnt.value = 0  # Reset pass count
    dut.red_op.value = 0  # Set reduction operation to SUM
    dut.data_in.value = random.randint(0, (1<<128) -1)  # Random 128-bit input data
    dut.vs1_scalar.value = random.randint(0, (1<<32) -1)  # Random 32-bit scalar value

    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock
    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock


    data_in_val = int(dut.data_in.value)  # Convert from LogicArray to int for calculations
    vs1_scalar_val = int(dut.vs1_scalar.value)  # Convert from LogicArray to int for calculations
    pass0_result = sum((data_in_val >> (i * 32) & 0xFFFFFFFF) for i in range(4)) + vs1_scalar_val  # Calculate expected result for SUM operation
    pass0_result &= 0xFFFFFFFF  # Ensure expected result is 32 bits
    pass0_result = int(pass0_result)  # Convert to int for comparison
    actual_result = int(dut.data_out.value)  # Read the output data from the DUT and convert to int for comparison
    assert actual_result == pass0_result, (f"\nSUM operation failed on Pass 0! Expected {hex(pass0_result)}, got {hex(actual_result)}\n")

    """PASS 1 - SUM + accumulator"""
    dut.pass_cnt.value = 1  # Increment pass count
    dut.data_in.value = random.randint(0, (1<<128) -1)  # Random 128-bit input data
    
    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock
    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock
    
    
    data_in_val = int(dut.data_in.value)  # Convert from LogicArray to int for calculations
    expected_result = sum((data_in_val >> (i * 32) & 0xFFFFFFFF) for i in range(4)) + pass0_result  # Calculate expected result for SUM operation
    expected_result &= 0xFFFFFFFF  # Ensure expected result is 32 bits
    expected_result = int(expected_result)  # Convert to int for comparison

    data_out = dut.data_out.value  # Read the output data from the DUT
    data_out = int(data_out)  # Convert from LogicArray to int for comparison

    assert data_out == expected_result, (f"\nSUM operation failed on Pass 1! Expected {hex(expected_result)}, got {hex(data_out)}\n")
    dut._log.info(f"\nPASS: SUM operation succeeded! Result: {hex(data_out)}\n")

    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock
    dut.pass_cnt.value = 0  # Reset pass count

    """Test Reset functionality"""
    dut.rst.value = 1 # Assert reset
    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock
    actual_result = int(dut.acc_reg.value)  # Read the output data from the DUT and convert to int for comparison
    assert actual_result == 0, (f"\nReset functionality failed! Expected 0, got {hex(actual_result)}\n")

    dut.rst.value = 0 # Deassert reset

    await RisingEdge(dut.clk) # Wait for next rising clk edge

    """Test Signed MAX operation"""
    """PASS 0 - Signed MAX including vs1_scalar"""
    dut.pass_cnt.value = 0  # Reset pass count
    dut.red_op.value = 1  # Set reduction operation to Signed MAX
    dut.data_in.value = random.randint(0, (1<<128) -1)  # Random 128-bit input data
    dut.vs1_scalar.value = random.randint(0, (1<<32) -1)  # Random 32-bit scalar value

    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock
    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock

    data_in_val = [dut.data_in.value[(i * 32) + 31 : i * 32].to_signed() for i in range(4)]  # Convert from LogicArray to signed ints for calculations
    vs1_scalar_val = dut.vs1_scalar.value.to_signed()  # Convert from LogicArray to signed int for calculations
    pass0_result = max(*data_in_val, vs1_scalar_val)  # Calculate expected result for signed MAX operation
    actual_result = dut.data_out.value.to_signed()  # Read the output data from the DUT and convert to int for comparison
    assert actual_result == pass0_result, (f"\nSigned MAX operation failed on Pass 0! Expected {hex(pass0_result)}, got {hex(actual_result)}\n")

    """PASS 1 - Signed MAX including accumulator"""
    dut.pass_cnt.value = 1  # Increment pass count
    dut.data_in.value = random.randint(0, (1<<128) -1)  # Random 128-bit input data
    
    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock
    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock

    data_in_val = [dut.data_in.value[(i * 32) + 31 : i * 32].to_signed() for i in range(4)]  # Convert from LogicArray to signed ints for calculations    
    expected_result = max(*data_in_val, pass0_result)  # Read the output data from the DUT and convert to int for comparison
    data_out = dut.data_out.value.to_signed()
    
    assert expected_result == data_out, (f"\nSigned MAX operation failed on Pass 0! Expected {hex(expected_result)}, got {hex(data_out)}\n")

    dut._log.info(f"\nPASS: Signed MAX operation succeeded! Result: {hex(data_out)}\n")

    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock

    """Test Unsigned MAX operation"""
    """PASS 0 - Usinged MAX including vs1_scalar"""
    dut.pass_cnt.value = 0  # Reset pass count
    dut.red_op.value = 2  # Set reduction operation to Unsigned MAX
    dut.data_in.value = random.randint(0, (1<<128) -1)  # Random 128-bit input data
    dut.vs1_scalar.value = random.randint(0, (1<<32) -1)  # Random 32-bit scalar value

    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock
    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock

    data_in_val = [dut.data_in.value[(i * 32) + 31 : i * 32].to_unsigned() for i in range(4)]  # Convert from LogicArray to unsigned ints for calculations
    vs1_scalar_val = int(dut.vs1_scalar.value)  # Convert from LogicArray to unsigned int for calculations
    pass0_result = max(*data_in_val, vs1_scalar_val)  # Calculate expected result for unsigned MAX operation
    actual_result = int(dut.data_out.value)  # Read the output data from the DUT and convert to int for comparison
    assert actual_result == pass0_result, (f"\nUnsigned MAX operation failed on Pass 0! Expected {hex(pass0_result)}, got {hex(actual_result)}\n")

    """PASS 1 - Unsigned MAX including accumulator"""
    dut.pass_cnt.value = 1  # Increment pass count
    dut.data_in.value = random.randint(0, (1<<128) -1)  # Random 128-bit input data
    
    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock
    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock

    data_in_val = [dut.data_in.value[(i * 32) + 31 : i * 32].to_unsigned() for i in range(4)]  # Convert from LogicArray to unsigned ints for calculations    
    expected_result = max(*data_in_val, pass0_result)  # Read the output data from the DUT and convert to int for comparison
    data_out = int(dut.data_out.value)
    
    assert expected_result == data_out, (f"\nUnsigned MAX operation failed on Pass 0! Expected {hex(expected_result)}, got {hex(actual_result)}\n")

    dut._log.info(f"\nPASS: Unsigned MAX operation succeeded! Result: {hex(data_out)}\n")

    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock

    """Test Signed MIN operation"""
    """PASS 0 - Signed MIN including vs1_scalar"""
    dut.pass_cnt.value = 0  # Reset pass count
    dut.red_op.value = 3  # Set reduction operation to Signed MAX
    dut.data_in.value = random.randint(0, (1<<128) -1)  # Random 128-bit input data
    dut.vs1_scalar.value = random.randint(0, (1<<32) -1)  # Random 32-bit scalar value

    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock
    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock

    data_in_val = [dut.data_in.value[(i * 32) + 31 : i * 32].to_signed() for i in range(4)]  # Convert from LogicArray to signed ints for calculations
    vs1_scalar_val = dut.vs1_scalar.value.to_signed()  # Convert from LogicArray to signed int for calculations
    pass0_result = min(*data_in_val, vs1_scalar_val)  # Calculate expected result for signed MIN operation
    actual_result = dut.data_out.value.to_signed()  # Read the output data from the DUT and convert to int for comparison
    assert actual_result == pass0_result, (f"\nSigned MIN operation failed on Pass 0! Expected {hex(pass0_result)}, got {hex(actual_result)}\n")

    """PASS 1 - Signed MIN including accumulator"""
    dut.pass_cnt.value = 1  # Increment pass count
    dut.data_in.value = random.randint(0, (1<<128) -1)  # Random 128-bit input data

    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock
    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock

    data_in_val = [dut.data_in.value[(i * 32) + 31 : i * 32].to_signed() for i in range(4)]  # Convert from LogicArray to signed ints for calculations    
    expected_result = min(*data_in_val, pass0_result)  # Read the output data from the DUT and convert to int for comparison
    data_out = dut.data_out.value.to_signed()

    assert expected_result == data_out, (f"\nSigned MIN operation failed on Pass 0! Expected {hex(expected_result)}, got {hex(data_out)}\n")

    dut._log.info(f"\nPASS: Signed MIN operation succeeded! Result: {hex(data_out)}\n")

    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock

    """Test Unsigned MIN operation"""
    """PASS 0 - Usinged MIN including vs1_scalar"""
    dut.pass_cnt.value = 0  # Reset pass count
    dut.red_op.value = 4  # Set reduction operation to Unsigned MAX
    dut.data_in.value = random.randint(0, (1<<128) -1)  # Random 128-bit input data
    dut.vs1_scalar.value = random.randint(0, (1<<32) -1)  # Random 32-bit scalar value

    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock
    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock

    data_in_val = [dut.data_in.value[(i * 32) + 31 : i * 32].to_unsigned() for i in range(4)]  # Convert from LogicArray to unsigned ints for calculations
    vs1_scalar_val = int(dut.vs1_scalar.value)  # Convert from LogicArray to unsigned int for calculations
    pass0_result = min(*data_in_val, vs1_scalar_val)  # Calculate expected result for unsigned MIN operation
    actual_result = int(dut.data_out.value)  # Read the output data from the DUT and convert to int for comparison
    assert actual_result == pass0_result, (f"\nUnsigned MIN operation failed on Pass 0! Expected {hex(pass0_result)}, got {hex(actual_result)}\n")

    """PASS 1 - Unsigned MIN including accumulator"""
    dut.pass_cnt.value = 1  # Increment pass count
    dut.data_in.value = random.randint(0, (1<<128) -1)  # Random 128-bit input data

    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock
    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock

    data_in_val = [dut.data_in.value[(i * 32) + 31 : i * 32].to_unsigned() for i in range(4)]  # Convert from LogicArray to unsigned ints for calculations    
    expected_result = min(*data_in_val, pass0_result)  # Read the output data from the DUT and convert to int for comparison
    data_out = int(dut.data_out.value)

    assert expected_result == data_out, (f"\nUnsigned MIN operation failed on Pass 0! Expected {hex(expected_result)}, got {hex(actual_result)}\n")

    dut._log.info(f"\nPASS: Unsigned MIN operation succeeded! Result: {hex(data_out)}\n")

    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock

    """Test AND Operation"""
    """PASS 0 - AND data_in, vs1_scalar"""
    dut.pass_cnt.value = 0  # Reset pass count
    dut.red_op.value = 5  # Set reduction operation to AND
    dut.data_in.value = random.randint(0, (1<<128) -1)  # Random 128-bit input data
    dut.vs1_scalar.value = random.randint(0, (1<<32) -1)  # Random 32-bit scalar value

    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock
    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock

    data_in_val = int(dut.data_in.value)  # Convert from LogicArray to int for calculations
    vs1_scalar_val = int(dut.vs1_scalar.value)  # Convert from LogicArray to int for calculations
    data_in_val = [dut.data_in.value[(i * 32) + 31 : i * 32].to_unsigned() for i in range(4)]  # Convert from LogicArray to unsigned ints for calculations    
    pass0_result = data_in_val[0] & data_in_val[1] & data_in_val[2] & data_in_val[3] & vs1_scalar_val # AND of data_in and scalar value
    actual_result = int(dut.data_out.value)  # Read the output data from the DUT and convert to int for comparison
    assert actual_result == pass0_result, (f"\nAND operation failed on Pass 0! Expected {hex(pass0_result)}, got {hex(actual_result)}\n")

    """PASS 1 - AND data_in, accumulator"""
    dut.pass_cnt.value = 1  # Increment pass count
    dut.data_in.value = random.randint(0, (1<<128) -1)  # Random 128-bit input data

    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock
    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock

    data_in_val = [dut.data_in.value[(i * 32) + 31 : i * 32].to_unsigned() for i in range(4)]  # Convert from LogicArray to unsigned ints for calculations    
    expected_result = data_in_val[0] & data_in_val[1] & data_in_val[2] & data_in_val[3] & pass0_result # AND of data_in and accumulator

    data_out = int(dut.data_out.value)  # Read the output data from the DUT

    assert data_out == expected_result, (f"\nAND operation failed on Pass 1! Expected {hex(expected_result)}, got {hex(data_out)}\n")
    dut._log.info(f"\nPASS: AND operation succeeded! Result: {hex(data_out)}\n")

    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock

    """Test OR Operation"""
    """PASS 0 - OR data_in, vs1_scalar"""
    dut.pass_cnt.value = 0  # Reset pass count
    dut.red_op.value = 6  # Set reduction operation to AND
    dut.data_in.value = random.randint(0, (1<<128) -1)  # Random 128-bit input data
    dut.vs1_scalar.value = random.randint(0, (1<<32) -1)  # Random 32-bit scalar value

    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock
    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock

    data_in_val = int(dut.data_in.value)  # Convert from LogicArray to int for calculations
    vs1_scalar_val = int(dut.vs1_scalar.value)  # Convert from LogicArray to int for calculations
    data_in_val = [dut.data_in.value[(i * 32) + 31 : i * 32].to_unsigned() for i in range(4)]  # Convert from LogicArray to unsigned ints for calculations    
    pass0_result = data_in_val[0] | data_in_val[1] | data_in_val[2] | data_in_val[3] | vs1_scalar_val # AND of data_in and scalar value
    actual_result = int(dut.data_out.value)  # Read the output data from the DUT and convert to int for comparison
    assert actual_result == pass0_result, (f"\nOR operation failed on Pass 0! Expected {hex(pass0_result)}, got {hex(actual_result)}\n")

    """PASS 1 - OR data_in, accumulator"""
    dut.pass_cnt.value = 1  # Increment pass count
    dut.data_in.value = random.randint(0, (1<<128) -1)  # Random 128-bit input data

    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock
    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock

    data_in_val = [dut.data_in.value[(i * 32) + 31 : i * 32].to_unsigned() for i in range(4)]  # Convert from LogicArray to unsigned ints for calculations    
    expected_result = data_in_val[0] | data_in_val[1] | data_in_val[2] | data_in_val[3] | pass0_result # OR of data_in and accumulator

    data_out = int(dut.data_out.value)  # Read the output data from the DUT

    assert data_out == expected_result, (f"\nOR operation failed on Pass 1! Expected {hex(expected_result)}, got {hex(data_out)}\n")
    dut._log.info(f"\nPASS: OR operation succeeded! Result: {hex(data_out)}\n")

    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock

    """Test XOR Operation"""
    """PASS 0 - XOR data_in, vs1_scalar"""
    dut.pass_cnt.value = 0  # Reset pass count
    dut.red_op.value = 7  # Set reduction operation to AND
    dut.data_in.value = random.randint(0, (1<<128) -1)  # Random 128-bit input data
    dut.vs1_scalar.value = random.randint(0, (1<<32) -1)  # Random 32-bit scalar value

    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock
    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock

    data_in_val = int(dut.data_in.value)  # Convert from LogicArray to int for calculations
    vs1_scalar_val = int(dut.vs1_scalar.value)  # Convert from LogicArray to int for calculations
    data_in_val = [dut.data_in.value[(i * 32) + 31 : i * 32].to_unsigned() for i in range(4)]  # Convert from LogicArray to unsigned ints for calculations    
    pass0_result = data_in_val[0] ^ data_in_val[1] ^ data_in_val[2] ^ data_in_val[3] ^ vs1_scalar_val # XOR of data_in and scalar value
    actual_result = int(dut.data_out.value)  # Read the output data from the DUT and convert to int for comparison
    assert actual_result == pass0_result, (f"\nXOR operation failed on Pass 0! Expected {hex(pass0_result)}, got {hex(actual_result)}\n")

    """PASS 1 - XOR data_in, accumulator"""
    dut.pass_cnt.value = 1  # Increment pass count
    dut.data_in.value = random.randint(0, (1<<128) -1)  # Random 128-bit input data

    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock
    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock

    data_in_val = [dut.data_in.value[(i * 32) + 31 : i * 32].to_unsigned() for i in range(4)]  # Convert from LogicArray to unsigned ints for calculations    
    expected_result = data_in_val[0] ^ data_in_val[1] ^ data_in_val[2] ^ data_in_val[3] ^ pass0_result # AND of data_in and accumulator

    data_out = int(dut.data_out.value)  # Read the output data from the DUT

    assert data_out == expected_result, (f"\nXOR operation failed on Pass 1! Expected {hex(expected_result)}, got {hex(data_out)}\n")
    dut._log.info(f"\nPASS: XOR operation succeeded! Result: {hex(data_out)}\n")

    await RisingEdge(dut.clk)  # Wait for the next rising edge of the clock
   