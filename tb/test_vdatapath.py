"""
from pathlib import Path
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, ReadOnly, ReadWrite
from cocotb.utils import get_sim_time


def pack_lanes(elems):
    """Pack 4 x 32-bit integers into a 128-bit word (lane 0 = LSB)."""
    val = 0
    for i, e in enumerate(elems):
        val |= (e & 0xFFFFFFFF) << (32 * i)
    return val


def unpack_lanes(val, signed=False):
    """Unpack a 128-bit word into 4 x 32-bit integers."""
    elems = []
    for i in range(4):
        w = (val >> (32 * i)) & 0xFFFFFFFF
        if signed and (w & 0x80000000):
            w -= 0x100000000
        elems.append(w)
    return elems


def fmt_hex(val, bits=128):
    """Format an integer as a zero-padded hexadecimal string."""
    return f"0x{val:0{bits // 4}x}"


def fmt_vec(words):
    """Format a 2-pass (2 x 128-bit) vector as decimal lanes + raw hex words."""
    elems = []
    for w in words:
        elems.extend(unpack_lanes(w))
    hex_passes = ", ".join(fmt_hex(w, 128) for w in words)
    return f"{elems} ({hex_passes})"


def fmt_scalar(val):
    """Format a 32-bit scalar as decimal + raw hex."""
    val &= 0xFFFFFFFF
    return f"{val} ({fmt_hex(val, 32)})"


def clear_controls(dut):
    """Set all control inputs to safe idle defaults."""
    dut.rs1.value = 0
    dut.wr_en.value = 0
    dut.wr_addr.value = 0
    dut.rd_addr_a.value = 0
    dut.rd_addr_b.value = 0
    dut.wr_bank_sel.value = 0
    dut.rd_bank_sel.value = 0
    dut.red_op.value = 0
    dut.pass_cnt.value = 0
    dut.mem_en.value = 0
    dut.is_store.value = 0
    dut.mem_gnt.value = 0
    dut.mem_rvalid.value = 0
    dut.mem_rdata.value = 0
    dut.b_mux_sel.value = 0
    dut.alu_op.value = 0
    dut.res_mux_sel.value = 0
    dut.res_reg_en.value = 0


def format_results_table(results):
    """Format operation inputs, expected values, and sampled DUT outputs into an ASCII table."""
    headers = ("Instruction", "Inputs (DUT Sampled)", "Operation", "Expected", "Actual (DUT Sampled)", "Time (ns)", "Status")
    rows = [
        (
            r["inst"],
            r["inputs"],
            r["desc"],
            r["expected"],
            r["actual"],
            f"{r['time_ns']:.1f}",
            r["status"],
        )
        for r in results
    ]

    widths = [
        max(len(headers[i]), *(len(row[i]) for row in rows))
        for i in range(len(headers))
    ]

    def fmt_row(cols):
        return "  " + " | ".join(col.ljust(widths[i]) for i, col in enumerate(cols))

    sep = "  " + "-+-".join("-" * w for w in widths)
    border = "=" * (len(sep) + 2)

    lines = [
        "",
        border,
        "  RISC-V VECTOR DATAPATH - VERIFIABLE SIMULATION RESULTS",
        border,
        fmt_row(headers),
        sep,
        *(fmt_row(row) for row in rows),
        border,
    ]
    return "\n".join(lines)


async def reset_dut(dut):
    clear_controls(dut)
    dut.rst.value = 1
    await RisingEdge(dut.clk)
    await RisingEdge(dut.clk)
    dut.rst.value = 0
    await RisingEdge(dut.clk)


async def obi_load_pass(dut, mem_dict, base_addr, pass_idx, vd):
    """Execute one 128-bit load pass and return sampled (mem_addr, mem_rdata, wb_data_out)."""
    dut.rs1.value = base_addr
    dut.pass_cnt.value = pass_idx
    dut.is_store.value = 0
    dut.res_mux_sel.value = 0b00  # mem
    dut.mem_en.value = 1

    # IDLE -> ADDR_PHASE
    await RisingEdge(dut.clk)
    dut.mem_en.value = 0
    await ReadOnly()
    assert dut.mem_req.value == 1, "Expected mem_req high in ADDR_PHASE"
    assert dut.mem_we.value == 0, "Expected mem_we=0 for load"
    sampled_addr = dut.mem_addr.value.to_unsigned()
    assert sampled_addr == base_addr + (pass_idx * 16), f"Bad load addr: {hex(sampled_addr)}"

    # Grant address phase
    await RisingEdge(dut.clk)
    dut.mem_gnt.value = 1
    await RisingEdge(dut.clk)
    dut.mem_gnt.value = 0

    # DATA_PHASE: drive rdata and latch into result_reg on same edge
    dut.mem_rdata.value = mem_dict[sampled_addr]
    dut.mem_rvalid.value = 1
    dut.res_reg_en.value = 1
    await ReadOnly()
    assert dut.mem_done.value == 1, "Expected mem_done high when mem_rvalid=1"
    sampled_rdata = dut.mem_rdata.value.to_unsigned()

    await RisingEdge(dut.clk)
    dut.mem_rvalid.value = 0
    dut.mem_rdata.value = 0
    dut.res_reg_en.value = 0
    await ReadWrite()
    sampled_wb = dut.wb_data_out.value.to_unsigned()

    # Write result_reg -> vreg
    dut.wr_en.value = 1
    dut.wr_bank_sel.value = pass_idx
    dut.wr_addr.value = vd
    await RisingEdge(dut.clk)
    dut.wr_en.value = 0
    return sampled_addr, sampled_rdata, sampled_wb


async def obi_store_pass(dut, mem_dict, base_addr, pass_idx, vs3):
    """Execute one 128-bit store pass and return sampled (mem_addr, mem_wdata)."""
    dut.rs1.value = base_addr
    dut.pass_cnt.value = pass_idx
    dut.rd_bank_sel.value = pass_idx
    dut.rd_addr_a.value = vs3
    dut.is_store.value = 1
    dut.mem_en.value = 1

    # IDLE -> ADDR_PHASE
    await RisingEdge(dut.clk)
    dut.mem_en.value = 0
    await ReadOnly()
    assert dut.mem_req.value == 1, "Expected mem_req high in ADDR_PHASE"
    assert dut.mem_we.value == 1, "Expected mem_we=1 for store"
    sampled_addr = dut.mem_addr.value.to_unsigned()
    assert sampled_addr == base_addr + (pass_idx * 16), f"Bad store addr: {hex(sampled_addr)}"

    # Grant and capture wdata directly from DUT output port
    await RisingEdge(dut.clk)
    dut.mem_gnt.value = 1
    await ReadOnly()
    sampled_wdata = dut.mem_wdata.value.to_unsigned()
    mem_dict[sampled_addr] = sampled_wdata
    await RisingEdge(dut.clk)
    dut.mem_gnt.value = 0

    # DATA_PHASE acknowledgement
    dut.mem_rvalid.value = 1
    await ReadOnly()
    assert dut.mem_done.value == 1, "Expected mem_done high on store completion"
    await RisingEdge(dut.clk)
    dut.mem_rvalid.value = 0
    dut.is_store.value = 0
    return sampled_addr, sampled_wdata


async def run_valu_pass(dut, pass_idx, alu_op, vs2, vs1_or_rs1, vd, use_scalar=False):
    """Execute one 4-lane ALU pass and return sampled (src_a, src_b, wb_data_out)."""
    dut.rd_bank_sel.value = pass_idx
    dut.rd_addr_a.value = vs2
    if use_scalar:
        dut.b_mux_sel.value = 1
        dut.rs1.value = vs1_or_rs1 & 0xFFFFFFFF
    else:
        dut.b_mux_sel.value = 0
        dut.rd_addr_b.value = vs1_or_rs1
    dut.alu_op.value = alu_op
    dut.res_mux_sel.value = 0b01  # valu
    dut.res_reg_en.value = 1

    await RisingEdge(dut.clk)
    dut.res_reg_en.value = 0
    await ReadWrite()

    # Sample actual operands and writeback output from DUT
    sampled_a = dut.u_vreg.rd_data_a.value.to_unsigned()
    if use_scalar:
        sampled_b = dut.rs1.value.to_unsigned()
    else:
        sampled_b = dut.u_vreg.rd_data_b.value.to_unsigned()
    sampled_wb = dut.wb_data_out.value.to_unsigned()

    # Write back to vreg
    dut.wr_en.value = 1
    dut.wr_bank_sel.value = pass_idx
    dut.wr_addr.value = vd
    await RisingEdge(dut.clk)
    dut.wr_en.value = 0
    return sampled_a, sampled_b, sampled_wb


@cocotb.test()
async def test_vdatapath_end_to_end(dut):
    """End-to-end test: vle32 -> vadd.vv -> vmul.vx -> vredsum.vs -> vse32."""
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await reset_dut(dut)

    results = []

    def record(inst, inputs_str, desc, expected_str, actual_str, passed):
        results.append(
            {
                "inst": inst,
                "inputs": inputs_str,
                "desc": desc,
                "expected": expected_str,
                "actual": actual_str,
                "time_ns": get_sim_time(unit="ns"),
                "status": "PASS" if passed else "FAIL",
            }
        )
        assert passed, f"{inst} ({desc}) mismatch: got {actual_str}, expected {expected_str}"

    # 8-element test vectors (2 passes x 4 lanes)
    vec1 = [1, 2, 3, 4, 5, 6, 7, 8]
    vec2 = [10, 20, 30, 40, 50, 60, 70, 80]
    scalar_mul = 3
    scalar_seed = 100

    # Mock OBI byte-addressed memory
    mem = {
        0x1000: pack_lanes(vec1[0:4]),
        0x1010: pack_lanes(vec1[4:8]),
        0x2000: pack_lanes(vec2[0:4]),
        0x2010: pack_lanes(vec2[4:8]),
    }

    try:
        # 1. Load v1 from 0x1000 and v2 from 0x2000
        addrs_1, rdata_1, wb_1 = [], [], []
        for p in (0, 1):
            a, r, w = await obi_load_pass(dut, mem, 0x1000, p, vd=1)
            addrs_1.append(fmt_hex(a, 32))
            rdata_1.append(r)
            wb_1.append(w)
        exp_w1 = [pack_lanes(vec1[0:4]), pack_lanes(vec1[4:8])]
        record(
            "vle32.v",
            f"addr={addrs_1}, rdata={fmt_vec(rdata_1)}",
            "mem[0x1000] -> v1",
            fmt_vec(exp_w1),
            fmt_vec(wb_1),
            wb_1 == exp_w1,
        )

        addrs_2, rdata_2, wb_2 = [], [], []
        for p in (0, 1):
            a, r, w = await obi_load_pass(dut, mem, 0x2000, p, vd=2)
            addrs_2.append(fmt_hex(a, 32))
            rdata_2.append(r)
            wb_2.append(w)
        exp_w2 = [pack_lanes(vec2[0:4]), pack_lanes(vec2[4:8])]
        record(
            "vle32.v",
            f"addr={addrs_2}, rdata={fmt_vec(rdata_2)}",
            "mem[0x2000] -> v2",
            fmt_vec(exp_w2),
            fmt_vec(wb_2),
            wb_2 == exp_w2,
        )

        # 2. vadd.vv v3, v1, v2 (alu_op = 0b00)
        expected_add = [a + b for a, b in zip(vec1, vec2)]
        exp_add_w = [pack_lanes(expected_add[0:4]), pack_lanes(expected_add[4:8])]
        in_a_add, in_b_add, wb_add = [], [], []
        for p in (0, 1):
            sa, sb, sw = await run_valu_pass(dut, p, alu_op=0b00, vs2=1, vs1_or_rs1=2, vd=3)
            in_a_add.append(sa)
            in_b_add.append(sb)
            wb_add.append(sw)
        record(
            "vadd.vv",
            f"v1={fmt_vec(in_a_add)} | v2={fmt_vec(in_b_add)}",
            "v1 + v2 -> v3",
            fmt_vec(exp_add_w),
            fmt_vec(wb_add),
            wb_add == exp_add_w,
        )

        # 3. vmul.vx v4, v1, rs1 (alu_op = 0b10, scalar broadcast via port_b_mux)
        expected_mul = [a * scalar_mul for a in vec1]
        exp_mul_w = [pack_lanes(expected_mul[0:4]), pack_lanes(expected_mul[4:8])]
        in_a_mul, wb_mul = [], []
        sampled_rs1_mul = 0
        for p in (0, 1):
            sa, sb, sw = await run_valu_pass(
                dut, p, alu_op=0b10, vs2=1, vs1_or_rs1=scalar_mul, vd=4, use_scalar=True
            )
            in_a_mul.append(sa)
            sampled_rs1_mul = sb
            wb_mul.append(sw)
        record(
            "vmul.vx",
            f"v1={fmt_vec(in_a_mul)} | rs1={fmt_scalar(sampled_rs1_mul)}",
            "v1 * rs1 -> v4",
            fmt_vec(exp_mul_w),
            fmt_vec(wb_mul),
            wb_mul == exp_mul_w,
        )

        # 4. vredsum.vs v5, v3, rs1 (red_op = 0b000)
        # Pass 0: sum(v3[0:4]) + scalar_seed -> latched into vred.acc_reg
        in_a_red = []
        dut.rd_bank_sel.value = 0
        dut.rd_addr_a.value = 3
        dut.b_mux_sel.value = 1
        dut.rs1.value = scalar_seed
        dut.pass_cnt.value = 0
        dut.red_op.value = 0b000
        await ReadOnly()
        in_a_red.append(dut.u_vreg.rd_data_a.value.to_unsigned())
        sampled_rs1_red = dut.rs1.value.to_unsigned()
        await RisingEdge(dut.clk)  # acc_reg captures Pass 0 sum

        # Pass 1: sum(v3[4:8]) + acc_reg -> result_mux(10) -> result_reg -> v5
        dut.rd_bank_sel.value = 1
        dut.pass_cnt.value = 1
        dut.res_mux_sel.value = 0b10  # vred
        dut.res_reg_en.value = 1
        await ReadOnly()
        in_a_red.append(dut.u_vreg.rd_data_a.value.to_unsigned())
        await RisingEdge(dut.clk)
        dut.res_reg_en.value = 0
        await ReadWrite()
        wb_red = dut.wb_data_out.value.to_unsigned() & 0xFFFFFFFF
        expected_sum = sum(expected_add) + scalar_seed
        dut.wr_en.value = 1
        dut.wr_bank_sel.value = 0
        dut.wr_addr.value = 5
        await RisingEdge(dut.clk)
        dut.wr_en.value = 0
        record(
            "vredsum.vs",
            f"v3={fmt_vec(in_a_red)} | rs1={fmt_scalar(sampled_rs1_red)}",
            "sum(v3) + rs1 -> v5[0]",
            fmt_scalar(expected_sum),
            fmt_scalar(wb_red),
            wb_red == expected_sum,
        )

        # 5. vse32.v v3 -> 0x3000 (verify stored values in mock memory)
        st_addrs, st_wdata = [], []
        for p in (0, 1):
            sa, sw = await obi_store_pass(dut, mem, 0x3000, p, vs3=3)
            st_addrs.append(fmt_hex(sa, 32))
            st_wdata.append(sw)
        stored_words = [mem[0x3000], mem[0x3010]]
        record(
            "vse32.v",
            f"addr={st_addrs}, wdata={fmt_vec(st_wdata)}",
            "v3 -> mem[0x3000]",
            fmt_vec(exp_add_w),
            fmt_vec(stored_words),
            stored_words == exp_add_w,
        )

    finally:
        if results:
            summary_path = Path(__file__).resolve().parent.parent / "sim_build" / "results_summary.txt"
            summary_path.write_text(format_results_table(results), encoding="utf-8")