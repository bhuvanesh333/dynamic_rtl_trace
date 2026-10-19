# 4-Bit Adder — Design Specification

## 1. Overview
`adder4bit` is a purely combinational 4-bit binary adder with carry-in and
carry-out. It computes the 5-bit result of `a + b + cin`, split into a 4-bit
sum and a 1-bit carry-out.

## 2. Module: `adder4bit`

### 2.1 Port List

| Port   | Direction | Width | Description                          |
|--------|-----------|-------|---------------------------------------|
| `a`    | input     | 4     | Operand A (unsigned)                  |
| `b`    | input     | 4     | Operand B (unsigned)                  |
| `cin`  | input     | 1     | Carry-in                              |
| `sum`  | output    | 4     | Sum result (unsigned)                 |
| `cout` | output    | 1     | Carry-out                              |

### 2.2 Functional Behavior
The module implements the arithmetic relation:

```
{cout, sum} = a + b + cin
```

- `a`, `b` are treated as unsigned 4-bit values (0–15).
- `cin` is added as an additional unit.
- The 5-bit result is split so that `sum` holds the low 4 bits and `cout`
  holds bit 4 (the overflow/carry bit).

### 2.3 Timing
Purely combinational — no clock, no reset, no internal state. Outputs settle
after the propagation delay of the synthesized adder logic (in simulation,
outputs are treated as valid after a `#5` settle delay applied in the
testbench).

### 2.4 Truth Table (illustrative corner cases)

| a    | b    | cin | sum  | cout |
|------|------|-----|------|------|
| 0000 | 0000 | 0   | 0000 | 0    |
| 0001 | 0001 | 0   | 0010 | 0    |
| 1111 | 0001 | 0   | 0000 | 1    |
| 0111 | 1000 | 0   | 1111 | 0    |
| 1111 | 1111 | 1   | 1111 | 1    |

## 3. File Manifest

| File                  | Purpose                                                |
|-----------------------|---------------------------------------------------------|
| `adder4bit.sv`        | RTL design (DUT)                                        |
| `adder4bit_tb.sv`     | Self-checking testbench, produces `adder4bit.vcd`       |
| `adder4bit.vcd`       | Waveform dump from a full simulation run                |
| `adder4bit_spec.md`   | This specification                                      |

## 4. Verification Plan

### 4.1 Testbench Structure
`adder4bit_tb` instantiates the DUT and drives it via a `check_vector` task
that:
1. Applies `(a, b, cin)`.
2. Waits for combinational settle time.
3. Computes the expected 5-bit result using a behavioral reference model
   (`a + b + cin` in `logic` arithmetic).
4. Compares DUT output `{cout, sum}` against the expected value and reports
   `PASS`/`FAIL` per vector.

### 4.2 Coverage
- **Directed tests**: zero operands, simple addition without carry, carry-out
  generation (`15 + 1`), max-value overflow (`15 + 15 + 1`), boundary sum
  (`7 + 8 = 15`), carry-in propagation, and carry-in-only addition.
- **Exhaustive sweep**: all 256 combinations of `a` and `b` (4 bits each),
  each run with `cin = 0` and `cin = 1`, for **512 exhaustive vectors**.
- **Total checks**: 519 (7 directed + 512 exhaustive).

### 4.3 Pass/Fail Criteria
A vector passes if `{cout, sum}` from the DUT exactly matches the reference
model's `a + b + cin` computation. The testbench prints a final summary:
`TOTAL CHECKS`, `ERRORS`, and an overall `PASS`/`FAIL` verdict.

### 4.4 Simulation Results (Icarus Verilog 12.0)
```
TOTAL CHECKS = 519, ERRORS = 0
RESULT: ALL TESTS PASSED
```

## 5. How to Reproduce
```bash
iverilog -g2012 -o adder4bit_sim adder4bit.sv adder4bit_tb.sv
vvp adder4bit_sim
# View waveforms (e.g. with GTKWave):
gtkwave adder4bit.vcd
```
