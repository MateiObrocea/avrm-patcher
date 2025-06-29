from abc import abstractmethod, ABC
from pathlib import Path


class PipelineStep(ABC):
    @abstractmethod
    def _check(self, input_files: list[Path]) -> list[tuple[bool, str | None]]:
        pass

    @abstractmethod
    def _get_fix_prompt(self, code: str, issue: str, original_code: str) -> str:
        pass

    def execute(self, input_files: list[Path], patches: list[str], original_code: list[str]) -> list[tuple[bool, str | None]]:
        result = []
        for patch, original, (success, issue) in zip(patches, original_code, self._check(input_files)):
            if success:
                print(f"{self.__class__.__name__} passed.")
                result.append((True, None))
            else:
                print(f"{self.__class__.__name__} failed.")
                print(issue)
                prompt = self._get_fix_prompt(patch, issue, original)
                result.append((False, prompt))
        return result
