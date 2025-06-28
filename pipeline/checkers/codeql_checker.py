import datetime
import json
import subprocess
from pathlib import Path
from abc import ABC, abstractmethod
import shutil
import os

from pipeline.pipeline_step import PipelineStep

CODEQL_HOME = "/usr/local/codeql"


class CodeQLCheck(PipelineStep):
    def __init__(self, check_ql: str):
        super()
        self.check_ql = check_ql

    def _check(self, input_file: Path) -> tuple[bool, str | None]:
        return check(input_file, self.check_ql)

    def _get_fix_prompt(self, code: str, issue: str, original_code) -> str:
        return (
            "CodeQL finds the following issues:\n\n%s\n\n"
            "The attempted fix:\n```\n%s\n```\n\n"
            "The original code:\n```\n%s\n```") \
            % (issue, code, original_code)


def check(input_file: Path, check_ql: str) -> tuple[bool, str | None]:
    output_file = generate_sarif(input_file, check_ql)

    with open(output_file, "r") as _f:
        sarif_data = json.loads(_f.read())

    results = sarif_data['runs'][0]['results']

    if output_file.exists():
        os.remove(output_file)

    if not results:
        return True, None

    return False, "\n".join(json.dumps(d) for d in results)


def generate_sarif(input_files: list[Path], check_ql: str) -> Path | None:
    """
    Performs the checks and calls the other functions based on the extension _EXT_MAP.
    """
    if not input_files:
        return None

    extension: str = input_files[0].name.split('.')[-1]
    checker_class = EXT_TO_CHECK.get(extension)
    if checker_class is None:
        return None

    code_files = [f for f in input_files if f.name.endswith(extension)]

    codeql_path = Path(CODEQL_HOME)
    codeql_binary = Path(codeql_path) / "codeql"
    check_ql = check_ql.replace("$CODEQL_HOME", str(codeql_path))
    check_ql = check_ql.replace(" ", "\\ ")
    check_ql_path = Path(check_ql)

    first_file = input_files[0]

    source_path: Path = (first_file.parent / 'tmp')
    source_path.mkdir(parents=True, exist_ok=True)

    for code_file in code_files:
        new_code_file = source_path / code_file.name
        shutil.copy(code_file, new_code_file)

    db: str = "%s_%s.db" % (extension, datetime.datetime.now().strftime("%Y%m%d%H%M%S"))
    output_file = source_path.parent / (db + '.json')
    checker: CodeQLChecker = checker_class(str(codeql_binary), db, str(check_ql_path.absolute()),
                                           str(output_file.absolute()))
    current_dir: str = os.getcwd()
    os.chdir(source_path)

    codeql_command = ' && '.join([checker.codeql_setup, checker.codeql_analyze])
    subprocess.run(codeql_command, shell=True)

    os.chdir(current_dir)
    shutil.rmtree(source_path)

    return output_file


class CodeQLChecker(ABC):
    def __init__(self, codeql_path: str, db: str, check_ql: str, output: str):
        self.codeql_path = codeql_path
        self.db = db
        self.output = output
        self.codeql_setup = self._get_codeql_setup_command()
        self.codeql_analyze = (f"{codeql_path} database analyze {db} {check_ql} "
                               f"--format=sarif-latest --output={output} --threads=4")

    @abstractmethod
    def _get_codeql_setup_command(self):
        pass


class PythonChecker(CodeQLChecker):
    def __init__(self, file_name: str, codeql_path: str, db: str, check_ql: str, output: str):
        super().__init__(file_name, codeql_path, db, check_ql, output)

    def _get_codeql_setup_command(self):
        return f"{self.codeql_path} database create {self.db} --language=python --overwrite"


class CppChecker(CodeQLChecker):
    def __init__(self, codeql_path: str, db: str, check_ql: str, output: str):
        super().__init__(codeql_path, db, check_ql, output)

    def _get_codeql_setup_command(self):
        command = f"gcc -g -O -c $(find . -name '*.c')"
        return f"{self.codeql_path} database create {self.db} --language=c-cpp --overwrite --command=\"{command}\""


EXT_TO_CHECK = {
    'py': PythonChecker,
    'c': CppChecker,
}
