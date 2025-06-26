#!/usr/bin/env python3
import subprocess
import shutil
import os
import tempfile
import sys
from pathlib import Path

def fuzz_with_afl_lto(source_file: Path, afl_timeout: int = 10) -> list[str]:
    """
    Compile with AFL++ LTO, run afl-fuzz with a timeout, and return crashes inputs as utf-8 strings.

    """
    crashes: list[str] = []
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        afl_input = tmp_path / "in"
        afl_output = tmp_path / "out"

        afl_input.mkdir()
        afl_output.mkdir()

        # Provide a seed input
        seed = afl_input / "seed.txt"
        seed.write_text("John 10000 2000")  # Valid seed

        # Compile with afl-clang-lto
        binary = tmp_path / "patched_lto"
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

        # Run afl-fuzz
        env = os.environ.copy()
        env["AFL_SKIP_CPUFREQ"] = "1"
        env["AFL_I_DONT_CARE_ABOUT_MISSING_CRASHES"] = "1"

        cmd = [
            "afl-fuzz",
            "-i", str(afl_input),
            "-o", str(afl_output),
            "--", str(binary)
        ]

        print(f"[*] Fuzzing {binary.name} for {afl_timeout} seconds...")
        try:
            subprocess.run(cmd, env=env, timeout=afl_timeout)
        except subprocess.TimeoutExpired:
            print("[*] Fuzzing timed out and was stopped.")

        # Delete crashes (if any) immediately
        crash_dir = afl_output / "default" / "crashes"
        if crash_dir.exists():
            for crash in crash_dir.iterdir():
                raw = crash.read_bytes()
                text = raw.decode("utf-8", errors="replace")
                crashes.append(text)
            shutil.rmtree(crash_dir)


        return crashes


def main():
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <source_file.c>")
        sys.exit(1)

    source_file = Path(sys.argv[1])
    if not source_file.exists() or source_file.suffix != ".c":
        print("[-] Error: Source file must exist and have .c extension.")
        sys.exit(1)

    print(fuzz_with_afl_lto(source_file, afl_timeout=10))


if __name__ == "__main__":
    main()
