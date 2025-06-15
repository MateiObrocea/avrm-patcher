import argparse
from pathlib import Path
from typing import Any
import executor
import extractor
import compile_checker
import functional_checker
from compile_checker import CheckResult
from functional_checker import FunctionalTestResult


def get_fix_compile_prompt(code: str, error: str, original_code) -> str:
    return (
        "The code does not compile, please fix it. "
        "The compiler gives the following error:\n\n%s\n\nThe attempted fix:\n```\n%s\n```\n\n"
        "The original code:\n```\n%s\n```") \
        % (error, code, original_code)


def get_fix_functional_prompt(code: str, message: str, original_code) -> str:
    return (
        "The code does not function as intended, please fix it. "
        "It has the following issue:\n\n%s\n\nThe attempted fix:\n```\n%s\n```\n\n"
        "The original code:\n```\n%s\n```") \
        % (message, code, original_code)


class Pipeline:
    def __init__(self, **kwargs):
        self.max_retries: int = kwargs.get('max_retries', 1)
        self.model: str | None = kwargs.get('model', None)
        self.system_prompt: str = kwargs.get('system_prompt', executor.DEFAULT_SYSTEM_PROMPT)
        self.temperature: float = kwargs.get('temperature', 0.8)
        self.top_p: float = kwargs.get('top_p', 1.0)
        self.functional_test: str | None = kwargs.get('functional_test', None)
        self.config: dict[str, Any] = kwargs

    def execute(self, input_file: Path, output_file: Path):
        if self.model is None:
            return
        with open(input_file, "r") as f:
            input_code = f.read()

        prompt = input_code
        for i in range(self.max_retries):
            print("Trying %d/%d" % (i + 1, self.max_retries))
            print("Executing prompt on", self.model)
            prompt_output = executor.execute_prompt(self.model, prompt, self.temperature, self.top_p,
                                                    self.system_prompt)
            patch = extractor.extract_snippet(prompt_output['output'])
            if not patch:
                print("broken patch. retrying...")
                continue
            else:
                print("Patch extracted")

            with open(output_file, "w") as o:
                o.write(patch)

            check_result: CheckResult = compile_checker.check_file(output_file)
            if check_result.has_error:
                print("Compiler error:")
                print(check_result.error)
                prompt = get_fix_compile_prompt(patch, check_result.error, input_code)
                continue
            else:
                print("Compilation succeeded")

            if self.functional_test is not None:
                functional_result: FunctionalTestResult = functional_checker.test(Path(self.functional_test),
                                                                                  output_file)
                if not functional_result.passed:
                    print("Functional error:")
                    print(functional_result.message)
                    prompt = get_fix_functional_prompt(patch, functional_result.message, input_code)
                    continue
                else:
                    print("Functional test succeeded")

            else:
                print("Functional test skipped.")

            print("Success!")
            print("Patched file:", output_file)
            return
        print("Pipeline failed :c")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Execute the patcher pipeline.")
    parser.add_argument("input", help="Path to the input file.")
    parser.add_argument("output", help="Path to the output file.")

    parser.add_argument("--max-retries", type=int, default=1, help="Maximum number of retries.")
    parser.add_argument("--model", type=str, required=True, help="Model to use.")
    parser.add_argument("--system-prompt", type=str, default=executor.DEFAULT_SYSTEM_PROMPT,
                        help="System prompt string.")
    parser.add_argument("--temperature", type=float, default=0.8, help="Sampling temperature.")
    parser.add_argument("--top-p", type=float, default=1.0, help="Top-p sampling threshold.")
    parser.add_argument("--functional-test", type=str, default=None, help="Functional test path.")

    args = parser.parse_args()
    pipeline = Pipeline(
        max_retries=args.max_retries,
        model=args.model,
        system_prompt=args.system_prompt,
        temperature=args.temperature,
        top_p=args.top_p,
        functional_test=args.functional_test
    )
    pipeline.execute(input_file=Path(args.input), output_file=Path(args.output))
