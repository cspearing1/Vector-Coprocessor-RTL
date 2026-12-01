# Vector Co-Processor

A compact, 4-lane SIMD vector co-processor for hardware acceleration, written in SystemVerilog and verified with Cocotb (Python). 3rd-year individual project, University of Sheffield.

**Status:** In progress.  
**Completed:** Vector Register File, Vector ALU, Reduction Unit, Datapath Multiplexers/Staging Register, Memory Unit (AGU & OBI Bus Interface).  
**Next:** Central Control Unit (`vcontrol.sv`) & Instruction Decoder.

---

## Goals
A lightweight vector accelerator designed to pair with an open-source scalar host core (CV32E40X) to accelerate parallel machine learning inference workloads (such as element-wise vector arithmetic, dot products/MACs, and matrix multiplications).

---

## Architecture & Design

- **Vector Register File (`rtl/vreg.sv`):** 8 logical vector registers, each 256 bits ($8 \times 32$-bit elements). Stored across two physical 128-bit memory banks (Bank 0: elements 0–3, Bank 1: elements 4–7). Processes one 4-lane bank per 128-bit pass. Features two independent combinational read ports and one synchronous write port.
- **Vector ALU (`rtl/valu.sv`):** 4-lane 32-bit SIMD arithmetic unit processing 128-bit vector slices per pass using parameterized SystemVerilog `generate` blocks for complete lane isolation. Supports `vadd.vv`, `vsub.vv`, `vmul.vv` (lower 32-bit product), and `vmulh.vv` (signed upper 32-bit product).
- **Reduction Unit (`rtl/vred.sv`):** Performs vector collapsing operations (`vredsum`, `smax`, `umax`, `smin`, `umin`, `AND`, `OR`, `XOR`). Operates in parallel with `valu` taking inputs directly from `rd_data_a` (VRF) and `b_val` (`port_b_mux`) to preserve maximum clock frequency ($f_{max}$). Features a 3-stage adder tree and a sequential accumulator across multi-pass operations.
- **Memory Unit (`rtl/vmem.sv`):** Interfacing bridge between System RAM and the coprocessor datapath using an Open Bus Interface (OBI) protocol (`mem_req`, `mem_gnt`, `mem_rvalid`). Features an internal Address Generation Unit (AGU) computing 32-bit byte addresses (`$\text{rs1} + \text{pass\_cnt} \times 16\text{ bytes}$`) to execute 128-bit Vector Loads (`vle32`) and Vector Stores (`vse32`).
- **Datapath Support Modules:**
  - `rtl/port_b_mux.sv`: Multiplexes between vector source `rd_data_b` ($vs1$) and scalar source `rs1` (broadcast as $\{4\{rs1\}\}$).
  - `rtl/result_mux.sv`: 3-to-1 MUX selecting output from `valu`, `vred`, or `vmem_rd_data`.
  - `rtl/result_reg.sv`: Synchronous 128-bit register holding pass outputs before writing back to `vreg`.

---

## Verification

Hardware verification is implemented in Python using **Cocotb** with **Icarus Verilog** (`iverilog`).

### Running Tests

Run all unit tests across the entire coprocessor using `pytest` from the repository root:

```powershell
pytest
```

To run a specific module test suite (e.g., Memory Unit or Vector ALU):

```powershell
pytest -k test_vmem_runner
pytest -k test_valu_runner
```

Or run the test runner script directly:

```powershell
python tb/test_runner.py
```

---

## Project Roadmap

- [x] Banked Vector Register File (`vreg.sv`)
- [x] 4-Lane SIMD Vector ALU (`valu.sv`)
- [x] Vector Reduction Unit (`vred.sv`)
- [x] Datapath Multiplexers & Staging Register (`port_b_mux`, `result_mux`, `result_reg`)
- [x] Memory Unit & AGU (`vmem.sv`)
- [ ] Central Control Unit FSM (`vcontrol.sv`) & Instruction Decoder
- [ ] Top-level Integration (`vdatapath.sv` & `vcoprocessor.sv`)
- [ ] Integration with CV32E40X Host Scalar Core
- [ ] FPGA Deployment & Machine Learning Benchmarking (Nexys 4)

---

## Tools & Requirements
- **Hardware Description:** SystemVerilog (IEEE 1800-2012)
- **Simulation & Verification:** Python 3.x, Cocotb, `cocotb-test`, `pytest`, Icarus Verilog
- **Waveform Inspection:** GTKWave
