import subprocess
import shutil
import os
import tempfile
from pathlib import Path
import re
import importlib.resources

from pipeline import PipelineStep


class FuzzerCheck(PipelineStep):
    def __init__(self, timeout: int = 30):
        """
        :param timeout: Seconds to fuzz each patched binary.
        """
        self.timeout = timeout

    def _check(self, input_files: list[Path]) -> list[tuple[bool, str | None]]:
        results: list[tuple[bool, str | None]] = []
        for src in input_files:
            crashes = fuzz_with_afl_lto(src, afl_timeout=self.timeout)
            if crashes:
                snippet = crashes[0].replace("\n", "\\n")[:40]
                results.append((False, snippet))
            else:
                results.append((True, None))
        return results

    def _get_fix_prompt(self, code: str, issue: str, original_code) -> str:
        return (
            "Fuzzing the code with AFL reveals the following crashing inputs:\n\n%s\n\n"
            "The attempted fix was:\n```\n%s\n```\n\n"
            "The original code was:\n```\n%s\n```") \
            % (issue, code, original_code)


def fuzz_with_afl_lto(source_file: Path, afl_timeout: int = 10) -> list[str]:
    """
    Compile with AFL++ LTO, run afl-fuzz with a timeout, and return crashes inputs as utf-8 strings.

    """
    crashes: list[str] = []
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)

        # Prepare harnessed code
        harnessed = tmp_path / "harnessed.c"
        original_code = source_file.read_text()
        injected = inject_harness(original_code)
        if injected is None:
            return ["Error: could not find a main() function to inject into."]
        harnessed.write_text(injected)
        header_src = importlib.resources.files('pipeline.checkers.data').joinpath('argv_fuzz-inl.h')
        with importlib.resources.as_file(header_src) as header_file:
            shutil.copy(header_file, tmp_path / "argv-fuzz-inl.h")

        # Set up AFL dirs
        afl_input = tmp_path / "in"
        afl_output = tmp_path / "out"
        afl_input.mkdir()
        afl_output.mkdir()
        seed = afl_input / "seed.txt"
        seed.write_text("test")  # ToDo: Valid seed

        # compile instrumented binary from harnessed.c
        binary = tmp_path / "patched_lto"
        try:
            subprocess.run(
                [
                    "afl-clang-lto",
                    "-fsanitize=address",
                    "-o", str(binary),
                    str(harnessed), # fuzz the harnessed file
                ],
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
        except subprocess.CalledProcessError as e:
            print("[-] Compilation failed:")
            print(e.stderr.decode())
            return []

        env = os.environ.copy()
        env["AFL_SKIP_CPUFREQ"] = "1"
        env["AFL_I_DONT_CARE_ABOUT_MISSING_CRASHES"] = "1"
        env["ASAN_OPTIONS"] = "abort_on_error=1:detect_leaks=0:symbolize=0"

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

        # Collect crashes
        crash_dir = afl_output / "default" / "crashes"
        if crash_dir.exists():
            for crash in crash_dir.iterdir():
                raw = crash.read_bytes()
                text = raw.decode("utf-8", errors="replace")
                crashes.append(text)
            shutil.rmtree(crash_dir)


        return crashes

def inject_harness(code: str) -> str | None:
    code = '#include "argv-fuzz-inl.h"\n' + code

    # Inject AFL_INIT_ARGV() at the start of main()
    pattern = re.compile(r'(?P<sig>(?:int|void)\s+main\s*\([^)]*\)\s*\{)')
    def repl(m: re.Match) -> str:
        return f"{m.group('sig')}\n\n    AFL_INIT_ARGV();" # m.group("sig") is the "int main(...) {" line
    new_code, n = pattern.subn(repl, code, count=1)
    if n == 0:
        print("Error: could not find a main() function to inject into.")
        return None
    return new_code



