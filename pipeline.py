import argparse
import sys
from pathlib import Path
from typing import Any

import codeql_checker
import executor
import extractor
import compile_checker
import functional_checker
from compile_checker import CheckResult
from functional_checker import FunctionalTestResult
from abc import ABC, abstractmethod


class Pipeline:
    def __init__(self, **kwargs):
        self.max_retries: int = kwargs.get('max_retries', 1)
        self.model: str | None = kwargs.get('model', None)
        self.system_prompt: str = kwargs.get('system_prompt', executor.DEFAULT_SYSTEM_PROMPT)
        self.temperature: float = kwargs.get('temperature', 0.8)
        self.top_p: float = kwargs.get('top_p', 1.0)
        self.config: dict[str, Any] = kwargs
        self.steps: list['PipelineStep'] = []

    def add_step(self, step: 'PipelineStep'):
        """
        Adds a step to the pipeline.
        :param step: the step
        """
        self.steps.append(step)

    def execute(self, input_file: Path, output_file: Path):
        """
        Executes the pipeline by prompting an LLM and testing the generated patch using the provided pipeline steps.

        :param input_file: the input file
        :param output_file: the output file
        """
        if self.model is None:
            return
        with open(input_file, "r") as _f:
            input_code = _f.read()

        print("Performing checks:", [s.__class__.__name__ for s in self.steps])

        prompt = input_code
        for i in range(self.max_retries):
            print("Trying %d/%d" % (i + 1, self.max_retries))
            print("Executing prompt on", self.model)
            prompt_output = executor.execute_prompt(self.model, prompt, self.temperature, self.top_p,
                                                    self.system_prompt)
            patch = extractor.extract_snippet(prompt_output['output'])
            if not patch:
                print(prompt_output['output'])
                print("Broken patch. Retrying...")
                continue
            else:
                print("Patch extracted")

            with open(output_file, "w") as o:
                o.write(patch)

            passed, prompt = self._iterate_steps(output_file, patch, input_code)
            if not passed:
                continue

            print("Success!")
            print("Patched file:", output_file)
            return
        print("Pipeline failed :c")

    def _iterate_steps(self, input_file: Path, patch: str, original_code: str) -> tuple[bool, str | None]:
        for step in self.steps:
            success, prompt = step.execute(input_file, patch, original_code)
            if not success:
                return False, prompt
        return True, None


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


class CompileCheck(PipelineStep):
    def _check(self, input_file: Path) -> tuple[bool, str | None]:
        check_output: CheckResult | None = compile_checker.check_file(input_file)
        if check_output is None:
            raise Exception("Compile check failed: unsupported file type")
        return not check_output.has_error, check_output.error

    def _get_fix_prompt(self, code: str, issue: str, original_code) -> str:
        return (
            "The code does not compile, please fix it. "
            "The compiler gives the following error:\n\n%s\n\nThe attempted fix:\n```\n%s\n```\n\n"
            "The original code:\n```\n%s\n```") \
            % (issue, code, original_code)


class FunctionalCheck(PipelineStep):
    def __init__(self, functional_test: Path):
        super()
        self.functional_test = functional_test

    def _check(self, input_file: Path) -> tuple[bool, str | None]:
        functional_result: FunctionalTestResult = functional_checker.test(self.functional_test, input_file)
        return functional_result.passed, functional_result.message

    def _get_fix_prompt(self, code: str, issue: str, original_code) -> str:
        return (
            "The code does not function as intended, please fix it. "
            "It has the following issue:\n\n%s\n\nThe attempted fix:\n```\n%s\n```\n\n"
            "The original code:\n```\n%s\n```") \
            % (issue, code, original_code)


class CodeQLCheck(PipelineStep):
    def __init__(self, check_ql: str):
        super()
        self.check_ql = check_ql

    def _check(self, input_file: Path) -> tuple[bool, str | None]:
        return codeql_checker.check(input_file, self.check_ql)

    def _get_fix_prompt(self, code: str, issue: str, original_code) -> str:
        return (
            "CodeQL finds the following issues:\n\n%s\n\n"
            "The attempted fix:\n```\n%s\n```\n\n"
            "The original code:\n```\n%s\n```") \
            % (issue, code, original_code)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Execute the patcher pipeline.")
    parser.add_argument("input", help="Path to the input file.")
    parser.add_argument("output", help="Path to the output file.")

    parser.add_argument("--model", type=str, required=True, help="Model to use.")
    parser.add_argument("--system-prompt", type=str, default=executor.DEFAULT_SYSTEM_PROMPT,
                        help="System prompt string.")
    parser.add_argument("--temperature", type=float, default=0.8, help="Sampling temperature.")
    parser.add_argument("--top-p", type=float, default=1.0, help="Top-p sampling threshold.")
    parser.add_argument("--max-retries", type=int, default=1, help="Maximum number of retries.")

    parser.add_argument("--functional-test", type=str, default=None, help="Functional test path.")

    parser.add_argument("--codeql", type=str, default=None, help="CodeQL QL file path.")
    parser.add_argument("--codeql-home", type=str, default=None, help="Path to CodeQL.")

    args = parser.parse_args()
    pipeline = Pipeline(
        max_retries=args.max_retries,
        model=args.model,
        system_prompt=args.system_prompt,
        temperature=args.temperature,
        top_p=args.top_p,
    )

    pipeline.add_step(CompileCheck())

    if args.functional_test is not None:
        if (f := Path(args.functional_test)).exists():
            pipeline.add_step(FunctionalCheck(f))
        else:
            print("Skipping functional tests. File not found:", args.functional_test)

    if args.codeql is not None:
        pipeline.add_step(CodeQLCheck(args.codeql))

    if args.codeql_home is not None:
        codeql_checker.CODEQL_HOME = args.codeql_home
        if not Path(codeql_checker.CODEQL_HOME).exists():
            print(f"CodeQL not found at {codeql_checker.CODEQL_HOME}")
            sys.exit(1)
    elif not Path(codeql_checker.CODEQL_HOME).exists():
        print("CodeQL not found, please set using --codeql-home")
        sys.exit(1)

    pipeline.execute(input_file=Path(args.input), output_file=Path(args.output))
