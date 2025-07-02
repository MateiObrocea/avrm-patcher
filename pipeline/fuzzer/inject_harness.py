import sys
import re

def inject_harness(code: str) -> str:
    code = '#include "argv-fuzz-inl.h"\n' + code

    # Inject AFL_INIT_ARGV() at the start of main()
    pattern = re.compile(r'(?P<sig>(?:int|void)\s+main\s*\([^)]*\)\s*\{)')
    def repl(m: re.Match) -> str:
        return f"{m.group('sig')}\n\n    AFL_INIT_ARGV();" # m.group("sig") is the "int main(...) {" line
    new_code, n = pattern.subn(repl, code, count=1)
    if n == 0:
        sys.exit("Error: could not find a main() function to inject into.")
    return new_code

# def main():
#     if len(sys.argv) != 2:
#         print(f"Usage: {sys.argv[0]} <source.c>", file=sys.stderr)
#         sys.exit(1)
#
#     path = sys.argv[1]
#     try:
#         code = Path(path).read_text()
#     except Exception as e:
#         print(f"Error reading '{path}': {e}", file=sys.stderr)
#         sys.exit(1)
#
#     injected = inject_harness(code)
#     print(injected, end='')
#
# if __name__ == "__main__":
#     from pathlib import Path
#     main()
