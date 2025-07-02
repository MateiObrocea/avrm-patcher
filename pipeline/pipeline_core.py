import argparse
import sys
from pathlib import Path
from typing import Any


class Pipeline:
    def __init__(self, **kwargs):
        from pipeline import executor
        self.max_retries: int = kwargs.get('max_retries', 1)
        self.model: str | None = kwargs.get('model', None)
        self.system_prompt: str = kwargs.get('system_prompt', executor.DEFAULT_SYSTEM_PROMPT)
        self.temperature: float = kwargs.get('temperature', 0.8)
        self.top_p: float = kwargs.get('top_p', 1.0)
        self.config: dict[str, Any] = kwargs
        self.steps: list['PipelineStep'] = []
        self.fuzz = kwargs.get('fuzz', False)

    def add_step(self, step: 'PipelineStep'):
        """
        Adds a step to the pipeline.
        :param step: The step
        """
        self.steps.append(step)

    def execute(self, input_files: list[Path], output_files: list[Path],
                settings: list[tuple[str, float, float] | None] | None = None) -> list[tuple[bool, int]]:
        """
        Executes the pipeline by prompting an LLM and testing the generated patch using the provided pipeline steps.

        :param input_files: The input files
        :param output_files: The output files
        :param settings: An optional list of tuples containing the model, temperature and top-p settings for each input file. Overwrites the pipeline settings, unless None.
        :return: A list retry counts per input file.
        """
        from pipeline import executor, extractor
        if self.model is None:
            return []
        code_inputs = []
        for input_file in input_files:
            with open(input_file, "r") as _f:
                code_inputs.append(_f.read())

        print("Performing checks:", [s.__class__.__name__ for s in self.steps])

        finished: list[bool] = [False] * len(code_inputs)  # Store which files were patched successfully
        prompts: list[str] = code_inputs.copy()  # Store the prompts per input files and update over time
        patches: list[str | None] = [None] * len(code_inputs)  # Store the patches as output by the model
        repeats: list[int] = [0] * len(code_inputs)  # Count the number of pipeline repeats per file

        if settings is None:
            settings = [None] * len(code_inputs)

        # Loop the pipeline
        for i in range(self.max_retries):
            print("Trying %d/%d" % (i + 1, self.max_retries))

            # Loop over the prompts of each input file
            for idx, (prompt, setting) in enumerate(zip(prompts, settings)):
                if finished[idx]:  # Skip files that passed the pipeline previously
                    continue
                setting = setting if setting is not None else (self.model, self.temperature, self.top_p)
                # Execute on the prompt on the given model
                prompt_output = executor.execute_prompt(setting[0], prompt, setting[1], setting[2], self.system_prompt)
                patch = extractor.extract_snippet(prompt_output['output'])
                if patch is None:
                    # Broken patch, skip and reprompt later
                    patches[idx] = None
                    continue
                else:
                    patches[idx] = patch

                    if self.fuzz:
                        from fuzzer.inject_harness import inject_harness
                        patch = inject_harness(patch)

                    with open(output_files[idx], "w") as o:
                        o.write(patch)


            new_stages = self._iterate_steps(finished, output_files, patches, code_inputs)
            for idx, (success, prompt) in enumerate(new_stages):
                if finished[idx]:
                    continue  # Skip previously fixed patches
                if success:
                    finished[idx] = True
                    print("Patched:", output_files[idx])
                else:
                    prompts[idx] = prompt  # Update the prompt with the check error message
                    repeats[idx] += 1

            if all(finished):
                break

        return list(zip(finished, repeats))

    def _iterate_steps(self, finished: list[bool], input_files: list[Path], patches: list[str],
                       original_code: list[str]) -> list[tuple[bool, str | None]]:
        # Set to True for all files that did not pass the pipeline yet but have valid patches
        new_stages = [(patches[i] is not None and not finished[i], None) for i in range(len(patches))]
        for step in self.steps:
            # Only include the files that pass the previous steps
            indices = [i for i in range(len(new_stages)) if new_stages[i][0]]
            if not indices:  # All patches failed
                break
            new_input_files = [input_files[i] for i in indices]
            new_patches = [patches[i] for i in indices]
            new_original = [original_code[i] for i in indices]
            for idx, (success, prompt) in zip(indices, step.execute(new_input_files, new_patches, new_original)):
                new_stages[idx] = (success, prompt)
        return new_stages


if __name__ == '__main__':
    # Local import to prevent circular import
    from pipeline import executor, extractor, PipelineStep
    from checkers import CodeQLCheck, CompileCheck, FunctionalCheck, codeql_checker, FuzzerCheck
    from fuzzer.inject_harness import inject_harness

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

    parser.add_argument("--fuzz", action="store_true",help="Run AFL++ after all other checks")
    parser.add_argument("--fuzz-timeout", type=float, default=20, help="Timeout for fuzzing.")

    args = parser.parse_args()
    pipeline = Pipeline(
        max_retries=args.max_retries,
        model=args.model,
        system_prompt=args.system_prompt,
        temperature=args.temperature,
        top_p=args.top_p,
        fuzz=args.fuzz
    )

    pipeline.add_step(CompileCheck())

    if args.functional_test is not None:
        if (f := Path(args.functional_test)).exists():
            pipeline.add_step(FunctionalCheck(f))
        else:
            print("Skipping functional tests. File not found:", args.functional_test)

    if args.codeql is not None:
        pipeline.add_step(CodeQLCheck(args.codeql))

        # relevant only if codeql is selected
        if args.codeql_home is not None:
            codeql_checker.CODEQL_HOME = args.codeql_home
            if not Path(codeql_checker.CODEQL_HOME).exists():
                print(f"CodeQL not found at {codeql_checker.CODEQL_HOME}")
                sys.exit(1)
        elif not Path(codeql_checker.CODEQL_HOME).exists():
            print("CodeQL not found, please set using --codeql-home")
            sys.exit(1)

    if args.fuzz:
        pipeline.add_step(FuzzerCheck(timeout=args.fuzz_timeout))

    pipeline.execute(input_files=[Path(args.input)], output_files=[Path(args.output)])
