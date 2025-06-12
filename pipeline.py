from pathlib import Path
from typing import Any

import sys
import executor
import extractor
import compile_checker
from compile_checker import CheckResult


def get_fix_compile_prompt(prompt: str, error: str) -> str:
    return "The code does not compile. The compiler gives the following error:\n\n%s\n\nThe code:\n```\n%s\n```" \
        % (error, prompt)


class Pipeline:
    def __init__(self, **kwargs):
        self.max_retries: int = kwargs.get('max_retries', 1)
        self.model: str | None = kwargs.get('model', None)
        self.system_prompt: str = kwargs.get('system_prompt', executor.DEFAULT_SYSTEM_PROMPT)
        self.temperature: float = kwargs.get('temperature', 0.8)
        self.top_p: float = kwargs.get('top_p', 1.0)
        self.config: dict[str, Any] = kwargs

    def execute(self, input_file: Path, output_file: Path):
        if self.model is None:
            return
        with open(input_file, "r") as f:
            input_code = f.read()

        prompt = input_code
        for i in range(self.max_retries):
            prompt_output = executor.execute_prompt(self.model, prompt, self.temperature, self.top_p,
                                                    self.system_prompt)
            patch = extractor.extract_snippet(prompt_output['output'])
            if not patch:
                print("broken patch. retrying...")
                continue

            with open(output_file, "w") as o:
                o.write(patch)

            check_result: CheckResult = compile_checker.check_file(output_file)
            if check_result.has_error:
                print("Compiler error:")
                print(check_result.error)
                prompt = get_fix_compile_prompt(patch, check_result.error)
                continue

            # TODO: codeql checking

            print("Success!")
            print("Patched file:", output_file)
            return
        print("Pipeline failed :c")


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print("Usage: python3 pipeline.py <input-file-path> <output-file-path>")
        exit(1)

    Pipeline(model='qwen2.5-coder:0.5b').execute(Path(sys.argv[1]), Path(sys.argv[2]))