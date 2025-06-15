#!/usr/bin/env python3
import subprocess
import shutil
import os
import sys
from pathlib import Path

def fuzz_with_afl_lto(source_file: Path, crash_output_dir: Path, afl_timeout: int = 10):
    """
    Compile with AFL++ LTO, run afl-fuzz with a timeout, and print crashing inputs.
    """

    # Setup directories
    afl_input = Path("in")
    afl_output = Path("out")

    afl_input.mkdir(exist_ok=True)
    afl_output.mkdir(exist_ok=True)
    crash_output_dir.mkdir(exist_ok=True)

    # Provide a seed input
    seed = afl_input / "seed.txt"
    seed.write_text("test")  # TODO: automate seed selection

    # Step 1: Compile with afl-clang-lto
    binary = Path("patched_lto")
    try:
        subprocess.run(
            ["afl-clang-lto", "-o", str(binary), str(source_file)],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
    except subprocess.CalledProcessError as e:
        print("[-] Compilation failed:")
        print(e.stderr.decode())
        return

    # Step 2: Run afl-fuzz with a timeout
    env = os.environ.copy()
    env["AFL_SKIP_CPUFREQ"] = "1"
    env["AFL_I_DONT_CARE_ABOUT_MISSING_CRASHES"] = "1"

    cmd = [
        "afl-fuzz",
        "-i", str(afl_input),
        "-o", str(afl_output),
        "--", f"./{binary.name}"
    ]

    print(f"[*] Fuzzing {binary.name} for {afl_timeout} seconds...")
    try:
        subprocess.run(cmd, env=env, timeout=afl_timeout)
    except subprocess.TimeoutExpired:
        print("[*] Fuzzing timed out and was stopped.")

    print("AFL finished here.")

    # Step 3: Collect crashes
    crash_dir = afl_output / "default" / "crashes"
    if not crash_dir.exists():
        print("[!] Crash directory not found")
        return

    crash_files = list(crash_dir.glob("id:*"))
    if not crash_files:
        print("[*] No crashes found.")
        return

    print(f"[+] {len(crash_files)} crash(es) found:")
    for crash_file in crash_files:
        crash_data = crash_file.read_bytes()
        decoded = crash_data.decode('utf-8', errors='backslashreplace')
        # print(f"  - {crash_file.name}: {decoded}") # prins the file name as well, idk if necessary
        print (f"\t{decoded}")
        shutil.copy(crash_file, crash_output_dir / crash_file.name)

    # TODO: cleanup AFL directories if desired


def main():
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <source_file.c>")
        sys.exit(1)

    source_file = Path(sys.argv[1])
    if not source_file.exists() or source_file.suffix != ".c":
        print("[-] Error: Source file must exist and have .c extension.")
        sys.exit(1)

    crash_dir = Path("fuzz_crashes") # ToDo: assess if storing the crashes is necessary
    fuzz_with_afl_lto(source_file, crash_dir, afl_timeout=5)


if __name__ == "__main__":
    main()
