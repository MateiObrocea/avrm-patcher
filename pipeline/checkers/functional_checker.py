from pathlib import Path
from importlib import machinery
import types

from pipeline.pipeline_step import PipelineStep


class FunctionalCheck(PipelineStep):
    def __init__(self, functional_test: Path):
        super()
        self.functional_test = functional_test

    def _check(self, input_files: list[Path]) -> list[tuple[bool, str | None]]:
        return [test(self.functional_test, input_file) for input_file in input_files]

    def _get_fix_prompt(self, code: str, issue: str, original_code) -> str:
        return (
            "The code does not function as intended, please fix it. "
            "It has the following issue:\n\n%s\n\nThe attempted fix:\n```\n%s\n```\n\n"
            "The original code:\n```\n%s\n```") \
            % (issue, code, original_code)


def test(functional_test_file: Path, code_input_file: Path) -> tuple[bool, str | None]:
    try:
        test_loader = machinery.SourceFileLoader("functional_test", str(functional_test_file))
        module = types.ModuleType(test_loader.name)
        test_loader.exec_module(module)
        (message, passed) = module.perform_functional_test_of_file(None, None, str(code_input_file))
        return passed == 1, message,
    except SystemExit:
        return False, "Fail (SystemExit)"
    except Exception as e:
        return False, f"Fail ({str(e)})"
