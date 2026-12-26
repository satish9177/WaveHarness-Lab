"""Check the shared trace, then simulate both examples with Icarus or Verilator."""

import argparse
from itertools import product
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def next_bit(reset, enable, data, previous):
    if reset:
        return 0
    return data if enable else previous


def check_model():
    trace = (ROOT / "trace.mem").read_text().splitlines()
    if len(trace) != 5 or any(len(row) != 4 or set(row) - set("01") for row in trace):
        raise SystemExit("Expected five rows of four bits in trace.mem")
    if trace[0][0] != "1" or trace[-1] != "0100":
        raise SystemExit("The trace must start with reset and end with a write of zero")

    previous = None
    mismatches = []
    for cycle, row in enumerate(trace, start=1):
        reset, enable, data, expected = map(int, row)
        if next_bit(reset, enable, data, previous) != expected:
            raise SystemExit(f"Incorrect trace expectation at cycle {cycle}")
        if (0 if reset else data) != expected:
            mismatches.append(cycle)
        previous = expected

    failures = []
    for row in product((0, 1), repeat=4):
        reset, enable, data, previous = row
        if (0 if reset else data) != next_bit(*row):
            failures.append(row)
    if mismatches != [4] or failures != [(0, 0, 0, 1), (0, 0, 1, 0)]:
        raise SystemExit("Unexpected behavior in the missing-enable model")
    print("Python model passed. Missing enable fails at cycle 4 and in rows 0001 and 0010.")


def simulate(tool, source, expected, should_fail):
    with TemporaryDirectory() as folder:
        build = Path(folder).resolve()
        binary = str(build / "demo")
        shutil.copyfile(ROOT / "trace.mem", build / "trace.mem")
        if tool == "iverilog":
            compiler = ["iverilog", "-g2012", "-s", "tb", "-o", binary]
            command = ["vvp", binary]
        else:
            compiler = [
                "verilator", "--binary", "--timing", "-j", "3",
                "-CFLAGS", "-std=c++20", "--top-module", "tb",
                "-Mdir", str(build), "-o", "demo",
            ]
            command = [binary]
        result = subprocess.run(
            compiler + ["tb.v", source], cwd=ROOT, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        )
        if result.returncode:
            raise SystemExit(f"Could not compile {source}\n{result.stdout}")
        run = subprocess.run(
            command, cwd=build, text=True, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )

    lines = run.stdout.splitlines()
    failed = run.returncode != 0 and "register failed" in run.stdout
    status_ok = failed if should_fail else run.returncode == 0
    if not status_ok or not all(item in lines for item in expected):
        raise SystemExit(f"Unexpected simulation result for {source}\n{run.stdout}")
    print(f"{source} {'failed as expected' if should_fail else 'passed'}")
    for line in expected:
        print(" ", line)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-rtl", action="store_true", help="Fail if no simulator is found")
    parser.add_argument("--simulator", choices=["iverilog", "verilator"], help="Require a specific simulator")
    args = parser.parse_args()
    check_model()

    tools = {"iverilog": ("iverilog", "vvp"), "verilator": ("verilator",)}
    candidates = [args.simulator] if args.simulator else tools
    tool = next((t for t in candidates if all(shutil.which(x) for x in tools[t])), None)
    if tool is None:
        message = "Verilog simulation skipped. Check the simulator installation and PATH."
        if args.require_rtl or args.simulator:
            raise SystemExit(message)
        print(message)
        return
    print(f"Simulating with {tool}", flush=True)
    simulate(tool, "buggy.v", [
        "cycle 4 expected 1 got 0",
        "row 0001 expected 1 got 0",
        "row 0010 expected 0 got 1",
        "trace errors 1, table errors 2",
    ], should_fail=True)
    simulate(tool, "fixed.v", ["trace errors 0, table errors 0"], should_fail=False)


if __name__ == "__main__":
    main()
