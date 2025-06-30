import argparse
import sys
from pathlib import Path
from typing import Any

from checkers import codeql_checker, compile_checker, functional_checker
import executor
import extractor
from pipeline_step import PipelineStep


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
        :param step: The step
        """
        self.steps.append(step)

    def execute(self, input_files: list[Path], output_dir: Path) -> list[int]:
        """
        Executes the pipeline by prompting an LLM and testing the generated patch using the provided pipeline steps.

        :param input_files: The input files
        :param output_dir: The output directory
        """
        if self.model is None:
            return []
        code_inputs = []
        output_files = [output_dir / ('gen-' + i.name) for i in input_files]
        for input_file in input_files:
            with open(input_file, "r") as _f:
                code_inputs.append(_f.read())

        print("Performing checks:", [s.__class__.__name__ for s in self.steps])

        stages: list[bool] = [False] * len(code_inputs)
        prompts: list[str] = code_inputs.copy()
        patches: list[str | None] = [None] * len(code_inputs)
        for i in range(self.max_retries):
            print("Trying %d/%d" % (i + 1, self.max_retries))
            print("Executing prompts on", self.model)
            for idx, prompt in enumerate(prompts):
                if not stages[idx]:
                    continue
                prompt_output = executor.execute_prompt(self.model, prompt, self.temperature, self.top_p,
                                                        self.system_prompt)
                patch = extractor.extract_snippet(prompt_output['output'])
                if not patch:
                    print(prompt_output['output'])
                    print("Broken patch. Retrying...")
                    continue
                stages[idx] = 'extracted'
                patches[idx] = patch
                print("Patch extracted")
                with open(output_files[idx], "w") as o:
                    o.write(patch)

            passed, prompts = self._iterate_steps(stages, output_files, patches, code_inputs)
            if not passed:
                continue

            print("Success!")
            print("Patched files:", output_files)
            return # TODO: return pipeline repitition depth for each input file
        print("Pipeline failed :c")

    def _iterate_steps(self, stages: list[bool], input_files: list[Path], patches: list[str],
                       original_code: list[str]) -> list[tuple[bool, str | None]]:
        for step in self.steps:
            # only continue with files that pass the checks
            new_input_files = [i for idx, i in enumerate(input_files) if stages[idx]]
            new_patches = [p for idx, p in enumerate(patches) if stages[idx]]
            new_original = [o for idx, o in enumerate(original_code) if stages[idx]]
            idxs = [i for i in range(len(stages)) if stages[i]]
            for idx, (success, prompt) in zip(idxs, step.execute(new_input_files, new_patches, new_original)):
                pass # TODO: update stages and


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

    pipeline.add_step(compile_checker.CompileCheck())

    if args.functional_test is not None:
        if (f := Path(args.functional_test)).exists():
            pipeline.add_step(functional_checker.FunctionalCheck(f))
        else:
            print("Skipping functional tests. File not found:", args.functional_test)

    if args.codeql is not None:
        pipeline.add_step(codeql_checker.CodeQLCheck(args.codeql))

    if args.codeql_home is not None:
        codeql_checker.CODEQL_HOME = args.codeql_home
        if not Path(codeql_checker.CODEQL_HOME).exists():
            print(f"CodeQL not found at {codeql_checker.CODEQL_HOME}")
            sys.exit(1)
    elif not Path(codeql_checker.CODEQL_HOME).exists():
        print("CodeQL not found, please set using --codeql-home")
        sys.exit(1)

    pipeline.execute(input_file=Path(args.input), output_file=Path(args.output))
