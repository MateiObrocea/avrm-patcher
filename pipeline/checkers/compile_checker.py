from pathlib import Path
import py_compile
import subprocess

from pipeline.pipeline_step import PipelineStep


class CompileCheck(PipelineStep):
    def _check(self, input_files: list[Path]) -> list[tuple[bool, str | None]]:
        result = []
        for input_file in input_files:
            check_output = check_file(input_file)
            if check_output is None:
                raise Exception("Compile check failed: unsupported file type")
            result.append(check_output)
        return result

    def _get_fix_prompt(self, code: str, issue: str, original_code) -> str:
        return (
            "The code does not compile, please fix it. "
            "The compiler gives the following error:\n\n%s\n\nThe attempted fix:\n```\n%s\n```\n\n"
            "The original code:\n```\n%s\n```") \
            % (issue, code, original_code)


def check_file(patch_file: Path) -> tuple[bool, str | None] | None:
    """
    Performs the checks and calls the other functions based on the extension _EXT_MAP.
    """
    extension: str = patch_file.name.split('.')[-1]
    checker = EXT_TO_CHECK.get(extension)
    if checker is None:
        return None
    error: str | None = checker(patch_file)
    return error is None, error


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
        "/dev/null",  # don't store the output file
        str(patch_file),
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            return result.stderr.strip()
    except Exception as e:
        return str(e)

    return None  # compile successfully


EXT_TO_CHECK = {
    'py': check_python_file,
    'c': check_c_file,
}
