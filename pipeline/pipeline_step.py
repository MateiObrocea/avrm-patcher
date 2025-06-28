from abc import abstractmethod, ABC
from pathlib import Path


class PipelineStep(ABC):
    @abstractmethod
    def _check(self, input_file: Path) -> tuple[bool, str | None]:
        pass

    @abstractmethod
    def _get_fix_prompt(self, code: str, issue: str, original_code: str) -> str:
        pass

    def execute(self, input_file: Path, patch: str, original_code: str) -> tuple[bool, str | None]:
        success, issue = self._check(input_file)
        if success:
            print(f"{self.__class__.__name__} passed.")
            return True, None
        else:
            print(f"{self.__class__.__name__} failed.")
            print(issue)
            prompt = self._get_fix_prompt(patch, issue, original_code)
            return False, prompt
