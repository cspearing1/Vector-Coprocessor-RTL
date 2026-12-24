import sys
from pathlib import Path
from cocotb_test.simulator import run

#Define the path to the testbench directory
TB_DIR = Path(__file__).resolve().parent
ROOT_DIR = TB_DIR.parent
RTL_DIR = ROOT_DIR / "rtl"

if str(TB_DIR) not in sys.path:
    sys.path.append(str(TB_DIR))

"""Configures and runs the cocotb simulation using Icarus Verilog."""
def test_vreg_runner():
    run(
        verilog_sources=[str(RTL_DIR / "vreg.sv")],
        toplevel="vreg",
        module="test_vreg_v2",
        simulator="icarus",
        compile_args=["-g2012", "-timescale=1ns/1ps"],
    )

def test_valu_runner():
    run(
        verilog_sources=[str(RTL_DIR / "valu.sv")],
        toplevel="valu",
        module="test_valu",
        simulator="icarus",
        compile_args=["-g2012", "-timescale=1ns/1ps"],
    )

def test_vred_runner():
    run(
        verilog_sources=[str(RTL_DIR / "vred.sv")],
        toplevel="vred",
        module="test_vred",
        simulator="icarus",
        compile_args=["-g2012"],
    )

def test_port_b_mux_runner():
    run(
        verilog_sources=[str(RTL_DIR / "port_b_mux.sv")],
        toplevel="port_b_mux",
        module="test_port_b_mux",
        simulator="icarus",
        compile_args=["-g2012", "-timescale=1ns/1ps"],
    )

def test_result_mux_runner():
    run(
        verilog_sources=[str(RTL_DIR / "result_mux.sv")],
        toplevel="result_mux",
        module="test_result_mux",
        simulator="icarus",
        compile_args=["-g2012", "-timescale=1ns/1ps"],
    )

def test_result_reg_runner():
    run(
        verilog_sources=[str(RTL_DIR / "result_reg.sv")],
        toplevel="result_reg",
        module="test_result_reg",
        simulator="icarus",
        compile_args=["-g2012", "-timescale=1ns/1ps"],
    )

def test_vmem_runner():
    run(
        verilog_sources=[str(RTL_DIR / "vmem.sv")],
        toplevel="vmem",
        module="test_vmem",
        simulator="icarus",
        compile_args=["-g2012", "-timescale=1ns/1ps"],
    )

def test_vdatapath_runner():
    run(
        verilog_sources=[
            str(RTL_DIR / "vdatapath.sv"),
            str(RTL_DIR / "vreg.sv"),
            str(RTL_DIR / "port_b_mux.sv"),
            str(RTL_DIR / "valu.sv"),
            str(RTL_DIR / "vred.sv"),
            str(RTL_DIR / "result_mux.sv"),
            str(RTL_DIR / "result_reg.sv"),
            str(RTL_DIR / "vmem.sv"),
        ],
        toplevel="vdatapath",
        module="test_vdatapath",
        simulator="icarus",
        compile_args=["-g2012"],
        timescale="1ns/1ps",
    )
    summary_path = Path(__file__).resolve().parent.parent / "sim_build" / "results_summary.txt"
    if summary_path.exists():
        print(summary_path.read_text(encoding="utf-8"))