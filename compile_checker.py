from pathlib import Path
import py_compile
import subprocess


class CheckResult:
    def __init__(self, has_error: bool, error: str | None):
        self.has_error = has_error
        self.error = error


def check_file(patch_file: Path) -> CheckResult | None:
    """
    Performs the checks and calls the other functions based on the extension _EXT_MAP.
    """
    extension: str = patch_file.name.split('.')[-1]
    checker = _EXT_MAP.get(extension)
    if checker is None:
        return None
    error: str | None = checker(patch_file)
    return CheckResult(has_error=(error is not None), error=error)


def check_python_file(patch_file: Path) -> str | None:
    """
    Attempts to compile the python file. Returns error message if compilation fails.
    """
    try:
        py_compile.compile(patch_file.as_posix(), doraise=True)
        return None
    except py_compile.PyCompileError as compile_error:
        return str(compile_error)


def check_c_file(patch_file: Path) -> str | None:
    """
    Attempts to compile the C file using gcc. Returns error message if compilation fails.
    """
    cmd = [
        "gcc",
        "-g",
        "-O",
        "-c",
        "-Werror",
        "-o",
        "/dev/null", # don't store the output file
        str(patch_file),
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            return result.stderr.strip()
    except Exception as e:
        return str(e)

    return None # compile successfully


_EXT_MAP = {
    'py': check_python_file,
    'c': check_c_file,
}
