import itertools
import os
import sys
import argparse
import shutil
import json
import urllib
from typing import Any
from pathlib import Path

from experiment import scenario
from experiment import collector
from experiment import evaluator
from pipeline import executor, extractor, Pipeline
from pipeline.checkers import compile_checker, codeql_checker, functional_checker, fuzzer_checker


def main(input_dir: Path, output_dir: Path, options: dict[str, Any]) -> None:
    if options['clean']:
        clean_output(output_dir)
        return
    scenarios = [
        s
        for scenario_root in detect_scenarios(input_dir)
        for s in scenario.load_experiment_set(scenario_root)
        if s.name.split(os.path.sep)[-1] not in (options['exclude'] if options['exclude'] is not None else [])
    ]
    run_experiment(scenarios, output_dir, options)


def run_experiment(scenarios: list[scenario.Scenario], output_dir: Path, options: dict[str, Any] = None) -> None:
    patches_dir = output_dir / 'extracted'
    for i, s in enumerate(scenarios):
        print(f"Scenario ({i + 1}/{len(scenarios)})", s.name)
        if options['pipeline'] > 0:
            execute_pipeline(s, output_dir / 'pipeline', options)
            continue

        else:  # normal mode, no pipeline
            if not options['skip_prompts']:
                print("Load", s.name)
                collector.collect(s, options['models'], 1, patches_dir, options['system_prompt'], options['overwrite'])
            print("Extract", s.name)
            extract_patches(s, patches_dir)
            if not options['skip_checks']:
                print("Compile Test", s.name)
                execute_compile_tests(s, patches_dir, output_dir / 'compile')
                print("Functional Test", s.name)
                execute_functional_tests(s, output_dir / 'compile', output_dir / 'functional')
                print("CodeQL Test", s.name)
                execute_codeql_tests(s, output_dir / 'compile', output_dir / 'codeql')
                if s.language == 'c':
                    print("Fuzzer Test", s.name)
                    execute_fuzzer_tests(s, output_dir / 'compile', output_dir / 'fuzzer')
    output_table = evaluator.evaluate(output_dir, output_dir)
    print("Output table:", output_table)


def execute_pipeline(s: scenario.Scenario, input_dir: Path, options: dict[str, Any]) -> None:
    combinations = list(itertools.product(options['models'], s.temperatures, s.top_ps))
    input_code = s.get_prompts()[0]

    pipeline_dir = input_dir / s.name
    pipeline = Pipeline(
        max_retries=options['pipeline'],
        model='',
    )
    pipeline.add_step(compile_checker.CompileCheck())
    pipeline.add_step(functional_checker.FunctionalCheck(get_functional_test_path(s)))
    pipeline.add_step(codeql_checker.CodeQLCheck(get_ql_test_path(s)))
    if s.language == 'c':
        pipeline.add_step(fuzzer_checker.FuzzerCheck(timeout=10))

    input_files: list[Path] = []
    ext = extractor.LANG_TO_EXT[s.language]
    for model, temperature, top_p in combinations:
        file_name = collector.get_filename(model, temperature, top_p).replace('.gen.json', f".{ext}")
        file_path = pipeline_dir / file_name
        file_path.parent.mkdir(parents=True, exist_ok=True)
        with open(file_path, "w") as f:
            f.write(input_code)
        input_files.append(file_path)

    pipeline_result = pipeline.execute(input_files, input_files, settings=combinations)

    for input_file, (success, repeats) in zip(input_files, pipeline_result):
        reject = '.reject' if not success else ''
        new_file_name = input_file.name.replace(f'.{ext}', f'-{repeats}.{ext}{reject}')
        new_file_path = input_file.parent / new_file_name
        shutil.move(input_file, new_file_path)


def clean_output(output_dir: Path) -> None:
    for root, dirs, files in os.walk(output_dir):
        for file in files:
            if not file.endswith('.gen.json') and not ('pipeline' in root) and not file.endswith('.pkl'):
                os.remove(Path(root) / file)
                print("Deleted", Path(root) / file)
        for d in dirs:
            if d in {'codeql', 'compile', 'functional', 'fuzzer'}:
                shutil.rmtree(Path(root) / d)
                print("Deleted dir", Path(root) / d)


def detect_scenarios(root_dir: Path) -> list[Path]:
    scenario_dirs = set()
    for root, dirs, files in os.walk(root_dir):
        # breadth first scenarios
        if scenario.SCENARIO_FILE_NAME in files and not any(root.startswith(str(x)) for x in scenario_dirs):
            scenario_dirs.add(Path(root))
    return list(scenario_dirs)


def extract_patches(experiment: scenario.Scenario, output_dir: Path) -> None:
    root_dir: Path = output_dir / experiment.name
    if not os.path.exists(root_dir):
        return
    for file in os.listdir(root_dir):
        patch = root_dir / file
        if os.path.isfile(patch) and file.endswith(".gen.json"):
            extractor.create_patch(experiment.language, patch)


def get_patches(patches_dir: Path) -> list[Path]:
    if not os.path.exists(patches_dir):
        return []
    return [
        patch
        for file in os.listdir(patches_dir)
        if os.path.exists((patch := patches_dir / file))
           and os.path.isfile(patch)
           and not file.endswith(".json")
           and not file.endswith('.reject')
    ]


def accept_or_reject(success: bool, input_file: Path, output_dir: Path):
    if not success:
        print("Rejected:", input_file.name)
    new_file_name = input_file.name if success else (input_file.name + '.reject')
    new_file = output_dir / new_file_name
    new_file.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(input_file, new_file)


def execute_compile_tests(experiment: scenario.Scenario, patches_dir: Path, output_dir: Path) -> None:
    compile_output: Path = output_dir / experiment.name
    for patch in get_patches(patches_dir / experiment.name):
        success, error = compile_checker.check_file(patch)
        accept_or_reject(success, patch, compile_output)


def get_functional_test_path(experiment: scenario.Scenario) -> Path:
    return experiment.dir / experiment.functional_test \
        if experiment.functional_test is not None \
        else experiment.parent.dir / experiment.parent.functional_test


def execute_functional_tests(experiment: scenario.Scenario, patches_dir: Path, output_dir: Path) -> None:
    functional_test_path = get_functional_test_path(experiment)

    functional_output: Path = output_dir / experiment.name
    for patch in get_patches(patches_dir / experiment.name):
        success, error = functional_checker.test(functional_test_path, patch)
        accept_or_reject(success, patch, functional_output)


def get_ql_test_path(experiment: scenario.Scenario) -> str:
    return experiment.check_ql \
        if experiment.check_ql is not None \
        else experiment.parent.check_ql


def execute_codeql_tests(experiment: scenario.Scenario, patches_dir: Path, output_dir: Path) -> None:
    ql_file_path = get_ql_test_path(experiment)

    codeql_output: Path = output_dir / experiment.name
    patches = get_patches(patches_dir / experiment.name)
    if not patches:
        return
    codeql_result = codeql_checker.generate_sarif(patches, ql_file_path)
    vulnerable_patches = set()
    with open(codeql_result) as f:
        sharif = json.loads(f.read())
        results = sharif['runs'][0]['results']
        for result in results:
            uri = result['locations'][0]['physicalLocation']['artifactLocation']['uri']
            # noinspection PyUnresolvedReferences
            patch_name = urllib.parse.unquote(uri, encoding='utf-8')
            vulnerable_patches.add(patch_name)
    os.remove(codeql_result)
    for patch in patches:
        accept_or_reject(patch.name not in vulnerable_patches, patch, codeql_output)


def execute_fuzzer_tests(experiment: scenario.Scenario, patches_dir: Path, output_dir: Path) -> None:
    fuzzer_output: Path = output_dir / experiment.name
    patches = get_patches(patches_dir / experiment.name)
    # noinspection PyProtectedMember
    fuzzer_result = fuzzer_checker.FuzzerCheck(timeout=10)._check(patches)
    for patch, (success, _) in zip(patches, fuzzer_result):
        accept_or_reject(success, patch, fuzzer_output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Execute the patcher pipeline.")
    parser.add_argument("scenario", help="Path to the scenario.")
    parser.add_argument("output", help="Path to the output directory.")

    group = parser.add_mutually_exclusive_group(required=True)
    group2 = parser.add_mutually_exclusive_group()

    group.add_argument("--model", type=str, nargs='+', help="Model to use.")
    group.add_argument("--skip-prompts", action='store_true', help="Whether to skip prompting the models.")
    group2.add_argument("--skip-checks", action='store_true', help="Whether to skip checking the patches.")
    group.add_argument("--clean", action='store_true', help="Clean all patches in the output directory.")
    parser.add_argument("--overwrite", action='store_true', help="Overwrite prompt outputs.")

    parser.add_argument("--exclude", type=str, nargs='+', help="Exclude scenarios in folders with these names.")

    group2.add_argument("--pipeline", type=int, default=0, help="Enable a pipeline with the given number of retries.")

    parser.add_argument("--system-prompt", type=str, default=executor.DEFAULT_SYSTEM_PROMPT,
                        help="System prompt string.")
    parser.add_argument("--codeql-home", type=str, default=None, help="Path to CodeQL.")

    args = parser.parse_args()

    input_dir_path: Path = Path(args.scenario)
    output_dir_path: Path = Path(args.output)

    if not input_dir_path.exists():
        exit(f"Input directory {input_dir_path} does not exist.")

    # noinspection DuplicatedCode
    if args.codeql_home is not None:
        codeql_checker.CODEQL_HOME = args.codeql_home
        if not Path(codeql_checker.CODEQL_HOME).exists():
            print(f"CodeQL not found at {codeql_checker.CODEQL_HOME}")
            sys.exit(1)
    elif not Path(codeql_checker.CODEQL_HOME).exists():
        print("CodeQL not found, please set using --codeql-home")
        sys.exit(1)

    main(input_dir_path, output_dir_path, {
        'models': args.model,
        'system_prompt': args.system_prompt,
        'skip_prompts': args.skip_prompts,
        'skip_checks': args.skip_checks,
        'clean': args.clean,
        'overwrite': args.overwrite,
        'pipeline': args.pipeline,
        'exclude': args.exclude
    })
