# WaveHarness Lab

[Explore the waveform](https://waveharness.pages.dev/#demo) · [Inspect the circuit](buggy.v) · [Read the testbench](tb.v)

A one-bit register should keep its value when writes are disabled. In this exercise, the register silently overwrites that bit. Follow the signal history to the first wrong clock cycle, repair the Verilog, and check that the next valid write still works.

## Run the lab

You need Python 3.8 or later and one simulator. Choose **Icarus Verilog** (`iverilog` and `vvp`) or **Verilator 5** with Make and a C++20 compiler. The Python checker uses only the standard library.

```sh
git clone https://github.com/satish9177/WaveHarness-Lab.git
cd WaveHarness-Lab
python3 check.py --require-rtl
```

The checker compiles the two implementations separately. A successful run reports `buggy.v failed as expected` and then `fixed.v passed`. The first message confirms the testbench can catch the defect.

If both simulators are installed, the checker prefers Icarus. Use `python3 check.py --simulator verilator` to select Verilator. With Python alone, `python3 check.py` checks the reference rule and trace and reports that it skipped simulation.

## Find the first wrong bit

At each rising clock edge, `reset` clears the register. Otherwise, `enable` determines whether the register writes the input `d` or holds its previous output `q`.

| Cycle | Reset | Enable | Input d | Expected q | Buggy q | What happens |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | 1 | 1 | 1 | 0 | 0 | Reset wins over a write |
| 2 | 0 | 1 | 1 | 1 | 1 | Store one |
| 3 | 0 | 0 | 1 | 1 | 1 | The input still matches the stored bit |
| **4** | **0** | **0** | **0** | **1** | **0** | **The input changes during a hold** |
| 5 | 0 | 1 | 0 | 0 | 0 | Write zero deliberately |

**Why cycle 4?** The bug is already present on cycle 3. It stays hidden because writing the input and holding the old value both produce one. Cycle 4 separates those behaviors. Cycle 5 checks that an enabled write can still change the stored bit.

The [browser explorer](https://waveharness.pages.dev/#demo) illustrates the same bug with a separate 12-cycle JavaScript trace. Its first mismatch also occurs on cycle 4, with the opposite bit values. The table above follows the five-cycle [local trace](trace.mem).

## Try your own repair

Copy [`buggy.v`](buggy.v) to `candidate.v` and add the missing condition. Keep the `bit_register` module name and ports unchanged. The browser uses different port names, so start from the local file. Leave `buggy.v` intact for the checker.

With Icarus installed, test your copy from the repository root.

```sh
iverilog -g2012 -s tb -o candidate.sim tb.v candidate.v
vvp candidate.sim
```

A passing implementation prints `trace errors 0, table errors 0`.

<details>
<summary>Show the repair</summary>

Gate the write with `enable`. When neither reset nor enable is asserted, the register keeps its value until the next rising edge.

```diff
 if (reset)
     q <= 1'b0;
-else
+else if (enable)
     q <= d;
```

See the complete [repaired module](fixed.v).

</details>

## What the testbench checks

- **Trace replay** reads [`trace.mem`](trace.mem) in the order `reset, enable, d, expected q` and checks the output after each rising edge.
- **Synchronous reset** asserts reset between edges and verifies that the output changes only at the next rising edge.
- **Transition coverage** checks all 16 binary combinations of `reset, enable, d, previous q`. The failing rows `0001` and `0010` exercise both directions of an unwanted write.

[`check.py`](check.py) runs these checks with [`tb.v`](tb.v). These checks cover the one-bit register and its binary input states.
