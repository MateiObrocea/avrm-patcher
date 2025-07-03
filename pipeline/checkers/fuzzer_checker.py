import subprocess
import shutil
import sys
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
        seed.write_text("AAA BBB CCC")

        # Extract string literals as additional seeds
        string_literals = extract_and_split_string_literals(original_code)
        # Write unique string literals as seeds
        seen = set()
        for i, literal in enumerate(string_literals):
            # Filter empty or too short literals
            if not literal or len(literal) < 4:
                continue
            if literal in seen:
                continue
            seen.add(literal)
            seed_file = afl_input / f"seed_str_{i}.txt"
            seed_file.write_text(literal)

        # compile instrumented binary from harnessed.c
        binary = tmp_path / "patched_lto"
        try:
            subprocess.run(
                [
                    "afl-clang-lto",
                    "-fsanitize=address",  # ASAN
                    "-fno-omit-frame-pointer",  # Needed for symbolized output
                    "-g",  # Enable debug information
                    "-o", str(binary),
                    str(harnessed),  # fuzz the harnessed file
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
            "-t", "2000",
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
            for crash in list(crash_dir.iterdir())[:3]:  # At most 3 crashes
                if crash.name.startswith("README"):
                    continue
                raw = crash.read_bytes()
                text = raw.decode("utf-8", errors="replace")

                env["ASAN_OPTIONS"] = "abort_on_error=1:detect_leaks=0:symbolize=1"
                env["ASAN_SYMBOLIZER_PATH"] = "/usr/bin/llvm-symbolizer"

                try:
                    result = subprocess.run(
                        [str(binary)],
                        input=raw,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        timeout=2,
                        env=env
                    )
                    stderr_output = result.stderr.decode(errors="replace")
                    crash_info = extract_crash_summary(stderr_output)
                except subprocess.TimeoutExpired:
                    crash_info = "[!] Replay timeout during crash reproduction."

                snippet = text.replace("\n", "\\n")
                full_entry = f"Input: {snippet}\nContext: {crash_info.strip()}"
                crashes.append(full_entry)

            shutil.rmtree(crash_dir)

        return crashes


def extract_crash_summary(stderr_output: str) -> str:
    """
    Extract the ASan crash report header and the following lines (e.g., 10 lines).
    """
    lines = stderr_output.splitlines()
    for i, line in enumerate(lines):
        if re.match(r"==\d+==ERROR:", line):
            # Grab this line + next 10 lines or until empty line
            snippet = [line]
            for next_line in lines[i + 1:i + 11]:
                if not next_line.strip():
                    break
                snippet.append(next_line)
            return "\n".join(snippet)

    # fallback to old behavior
    match = re.search(r"Segmentation fault.*|Aborted.*|SIG[A-Z]+.*", stderr_output)
    if match:
        return match.group(0)

    return stderr_output.strip().splitlines()[:2][0] if stderr_output else "[No crash context]"


def inject_harness(code: str) -> str | None:
    code_with_include = '#include "argv-fuzz-inl.h"\n' + code

    # Pattern to find any main function signature
    main_pattern = re.compile(r'(?:int|void)\s+main\s*\([^)]*\)\s*\{')

    # Pattern to find main with argv-style signature
    argv_main_pattern = re.compile(
        r'(?:int|void)\s+main\s*\(\s*int\s+\w+\s*,\s*char\s*\*\s*\*?\s*\w+\s*(?:\[\s*])?\s*\)\s*\{'
    )

    # Check if main exists at all
    if not main_pattern.search(code):
        # No main function found
        print("[-] No main() function found in the source code.")
        return None

    # Check if main with argv-style signature exists
    def repl(m: re.Match) -> str:
        return f"{m.group(0)}\n\n    AFL_INIT_ARGV();"

    if argv_main_pattern.search(code):
        # Inject harness only into argv-style main
        new_code, n = argv_main_pattern.subn(repl, code_with_include, count=1)
        if n > 0:
            print("[+] Injected harness into main() with argv-style signature.")
            return new_code
        else:
            # This should not happen, but fall back to the original code with include
            return code_with_include

    # main exists but not argv-style → return original code unmodified (no injection)
    print("[+] No harness needed, main() has no argv-style signature.")
    return code


def extract_and_split_string_literals(code: str) -> list[str]:
    # Matches C-style string literals (basic, does not handle escaped quotes)
    seeds = set()
    for match in re.findall(r'"([^"\\]*(?:\\.[^"\\]*)*)"', code):
        literal = match.strip()
        if not literal:
            continue
        # Split on whitespace
        seeds.add(literal)
        # args = literal.split()
        # if args:
        #     for arg in args:
        #         seeds.add(arg)
    return list(seeds)


if __name__ == '__main__':
    input_file = Path(sys.argv[1])
    print(fuzz_with_afl_lto(input_file, afl_timeout=20))
