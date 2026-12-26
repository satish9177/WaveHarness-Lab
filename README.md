# WaveHarness register demo

Use this five-cycle exercise to practice finding the first wrong bit in a waveform. Try the [interactive demo](https://waveharness.pages.dev/) or inspect `buggy.v` and predict what happens on cycle 4 before opening `fixed.v`.

## Run the checks

Use Python 3.8 or later with either Icarus Verilog (`iverilog` and `vvp`) or Verilator 5 with Make and a C++20 compiler. Run this command from the demo directory.

```sh
python3 check.py --require-rtl
```

The command succeeds when the testbench catches the expected errors in `buggy.v` and accepts `fixed.v`. It compiles each file separately because both define `bit_register`. If both simulators are available, Icarus runs by default. Use `python3 check.py --simulator verilator` to choose Verilator.

With Python alone, run `python3 check.py` to check the model and trace. It reports a skip if Verilog simulation is unavailable. The Python model alone cannot verify changes to the Verilog files.

## Read the trace

On each rising clock edge, a high reset clears the stored bit `q`. Otherwise a high enable writes `d`, and a low enable holds the previous bit. Each line in `trace.mem` contains the four bits shown after the cycle number.

| Cycle | Reset | Enable | Data | Expected q |
| --- | --- | --- | --- | --- |
| 1 | 1 | 1 | 1 | 0 |
| 2 | 0 | 1 | 1 | 1 |
| 3 | 0 | 0 | 1 | 1 |
| 4 | 0 | 0 | 0 | 1 |
| 5 | 0 | 1 | 0 | 0 |

Cycle 3 hides the missing enable because the input already matches the stored bit. On cycle 4, the buggy register copies zero while writes are disabled. Cycle 5 checks that the register can still write zero after holding one.

The testbench also asserts reset between rising edges to check its timing. It then writes a known starting bit before testing each of the 16 combinations of reset, enable, data and previous bit. The missing enable causes errors in rows `0001` and `0010`, where a disabled write would change the stored bit.
