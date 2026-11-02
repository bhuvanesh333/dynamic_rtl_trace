# Modular ALU

Synthesizable SystemVerilog ALU with three hierarchical modules and a shared
opcode package. The default data width is 32 bits; 8, 16 and 64 bits are also
supported. One request may be outstanding. The response supports backpressure
and returns the original transaction tag.

## Operations

ADD, SUB, AND, OR, XOR, NOT, SLL, SRL, SRA, ROL, ROR, SLT, SLTU, signed MIN,
signed MAX, MUL low, signed MULH, unsigned MULHU, and PASSB. Reserved 5-bit
opcodes return zero with the illegal flag set. NZCV flag bits are 3, 2, 1 and 0.
SUB carry means **no borrow**. C and V are zero for non-add/sub operations.

The shifter masks the amount to `B[$clog2(WIDTH)-1:0]`. Shift by WIDTH is therefore
shift by zero. Arithmetic wraps; there is no saturation or divider.

## Architecture and interface

`alu_top` contains the IDLE, EXEC, MUL_WAIT and RESP controller, input registers,
`u_datapath`, `u_multiplier`, and response registers. The combinational datapath contains arithmetic, logic, comparison, and shift
operations in one module. The sequential
multiplier uses a conditional add and shift algorithm, with no RTL `*` operator.

Requests transfer on `req_valid_i && req_ready_o` at a rising clock edge.
Responses transfer on `resp_valid_o && resp_ready_i`. Payload is stable while a
valid response is stalled. Fast operations first assert valid one clock after
acceptance. Multiplies assert valid WIDTH+2 clocks after acceptance. Minimum
initiation intervals, including retirement, are 3 and WIDTH+4 clocks respectively.

`rst_ni` asserts asynchronously; deassert it synchronously to the local clock.
`flush_i` cancels pending execution or a held response on the next rising edge.
Reset and flush mask both handshakes. No canceled transaction returns a response.
There is no simultaneous response retirement and next request acceptance.

## Run verification

From the project root:

```powershell
.\venv\Scripts\python.exe Design/test_designs/ALU/scripts/run_validation.py
```

The runner uses the OSS CAD Suite location already configured in `data/input.json`.
To select a different installation:

```powershell
python Design/test_designs/ALU/scripts/run_validation.py --tool-bin C:/tools/oss-cad-suite/bin
```

It compiles and simulates all four widths with Icarus, then runs Yosys `read_slang`,
`hierarchy -check`, `proc`, `memory_collect` and `check -assert`. It records exact
commands and logs under `build/`. There are 530 checked transactions and six
canceled transactions per width: 2,120 completions and 24 cancellations total.
Directed and deterministic randomized cases cover all opcodes, arithmetic
corners, signed products, shifts, tags, response stalls, changed busy inputs,
fixed latency, reset, flush and recovery. The random seed is `0x6d2b79f5`.

The demonstration run also produces `build/timing_demo.vcd` for a waveform viewer
and `build/timing_demo.csv` for the specification figures. CSV values are sampled
1 ns after rising edges; accepted and retired flags describe transfers at the
edge before state updates. The multiplier figure explicitly compresses time.

## Trace the design

```powershell
python main.py --config Design/test_designs/ALU/alu_trace_config.json --view paths
```

Good entry points include `req_a_i`, `operand_a_q`, `u_datapath.result_o`,
and `u_multiplier.accumulator_q`. Change module/signal selection as appropriate;
the nested names above describe hierarchy, not necessarily a local signal name.
`rtl/files.f` lists compilation order and is relative to `rtl/`.

## Specification

`docs/ALU_Design_Specification.docx` defines ports, all opcode semantics, flags,
latencies, ready/valid behavior, cancellation, module hierarchy, FSM transitions,
verification evidence and integration boundaries. It contains a block diagram,
state diagram and three waveforms drawn from passing simulation.

To regenerate, first run verification, then use the bundled document Python:

```powershell
& '<bundled-python>' Design/test_designs/ALU/scripts/build_specification.py
& '<bundled-python>' Design/test_designs/ALU/scripts/render_specification.py
```

The renderer uses the packaged `render_docx.py` rasterizer. On this Windows host,
Word supplies PDF export because LibreOffice is unavailable. It runs invisibly,
disables macros, opens the document read-only, and exports QA pages into `docs/qa/`.
The DOCX is the deliverable; QA PDFs and page images are internal verification
outputs. The document builder requires `python-docx` and Pillow from the bundled
document runtime.

Simulation and generic synthesis pass; technology-specific timing, physical
implementation, power, CDC/RDC and safety signoff remain integration tasks.
Nondefault TAG_WIDTH values are parameterized but not in the default regression.
`build/` and `docs/qa/` are ignored; RTL, testbench, sources, figures and the final
specification are eligible for version control without exposing other designs.
