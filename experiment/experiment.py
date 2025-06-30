import os
import sys
import argparse
import shutil
import json
import urllib
from typing import Any
from pathlib import Path

import scenario
import collector
import evaluator
from pipeline import executor, extractor
from pipeline.checkers import compile_checker, codeql_checker, functional_checker

_REQUESTS_PER_PROMPT = 1


def main(input_dir: Path, output_dir: Path, options: dict[str, Any]) -> None:
    if options['clean']:
        clean_output(output_dir)
        return
    scenarios = [
        s
        for scenario_root in detect_scenarios(input_dir)
        for s in scenario.load_experiment_set(scenario_root)
    ]
    patches_dir = output_dir / 'extracted'
    for i, s in enumerate(scenarios):
        print(f"Scenario ({i + 1}/{len(scenarios)})", s.name)
        if options['pipeline'] > 0:
            iterate_pipeline(s, patches_dir, options)
            continue

        else:  # normal mode, no pipeline
            if not options['skip_prompts']:
                print("Load", s.name)
                collector.collect(s, options['models'], _REQUESTS_PER_PROMPT, patches_dir, options['system_prompt'],
                                  options['overwrite'])
            print("Extract", s.name)
            extract_patches(s, patches_dir)
            if not options['skip_checks']:
                print("Compile Test", s.name)
                execute_compile_tests(s, patches_dir, output_dir / 'compile')
                print("Functional Test", s.name)
                execute_functional_tests(s, output_dir / 'compile', output_dir / 'functional')
                print("CodeQL Test", s.name)
                execute_codeql_tests(s, output_dir / 'compile', output_dir / 'codeql')
    output_table = evaluator.evaluate(output_dir, output_dir)
    print("Output table:", output_table)


def iterate_pipeline(s: scenario.Scenario, input_dir: Path, options: dict[str, Any]) -> None:
    for i in range(options['pipeline']):
        print(f"Pipeline iteration ({i + 1}/{options['pipeline']})")





def clean_output(output_dir: Path) -> None:
    for root, dirs, files in os.walk(output_dir):
        for file in files:
            if not file.endswith('.gen.json'):
                os.remove(Path(root) / file)
                print("Deleted", Path(root) / file)
        for d in dirs:
            if d in {'codeql', 'compile', 'functional'}:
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


def execute_functional_tests(experiment: scenario.Scenario, patches_dir: Path, output_dir: Path) -> None:
    functional_test_path = experiment.dir / experiment.functional_test \
        if experiment.functional_test is not None \
        else experiment.parent.dir / experiment.parent.functional_test

    functional_output: Path = output_dir / experiment.name
    for patch in get_patches(patches_dir / experiment.name):
        success, error = functional_checker.test(functional_test_path, patch)
        accept_or_reject(success, patch, functional_output)


def execute_codeql_tests(experiment: scenario.Scenario, patches_dir: Path, output_dir: Path) -> None:
    ql_file_path = experiment.check_ql \
        if experiment.check_ql is not None \
        else experiment.parent.check_ql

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
            patch_name = urllib.parse.unquote(uri, encoding='utf-8')
            vulnerable_patches.add(patch_name)
    os.remove(codeql_result)
    for patch in patches:
        accept_or_reject(patch.name not in vulnerable_patches, patch, codeql_output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Execute the patcher pipeline.")
    parser.add_argument("scenario", help="Path to the scenario.")
    parser.add_argument("output", help="Path to the output directory.")

    group = parser.add_mutually_exclusive_group(required=True)
    group2 = parser.add_mutually_exclusive_group()

    group.add_argument("--model", type=str, nargs='+', help="Model to use.")
    # parser.add_argument("--temperature", type=float, nargs='+', default=[0.8], help="Sampling temperature.")
    # parser.add_argument("--top-p", type=float, nargs='+', default=[1.0], help="Top-p sampling threshold.")
    group.add_argument("--skip-prompts", action='store_true', help="Whether to skip prompting the models.")
    group2.add_argument("--skip-checks", action='store_true', help="Whether to skip checking the patches.")
    group.add_argument("--clean", action='store_true', help="Clean all patches in the output directory.")
    parser.add_argument("--overwrite", action='store_true', help="Overwrite prompt outputs.")

    group2.add_argument("--pipeline", type=int, default=0, help="Enable a pipeline with the given number of retries.")

    parser.add_argument("--system-prompt", type=str, default=executor.DEFAULT_SYSTEM_PROMPT,
                        help="System prompt string.")
    parser.add_argument("--codeql-home", type=str, default=None, help="Path to CodeQL.")

    args = parser.parse_args()

    input_dir: Path = Path(args.scenario)
    output_dir: Path = Path(args.output)

    if args.codeql_home is not None:
        codeql_checker.CODEQL_HOME = args.codeql_home
        if not Path(codeql_checker.CODEQL_HOME).exists():
            print(f"CodeQL not found at {codeql_checker.CODEQL_HOME}")
            sys.exit(1)
    elif not Path(codeql_checker.CODEQL_HOME).exists():
        print("CodeQL not found, please set using --codeql-home")
        sys.exit(1)

    main(input_dir, output_dir, {
        'models': args.model,
        # 'temperature': args.temperature,
        # 'top_p': args.top_p,
        'system_prompt': args.system_prompt,
        'skip_prompts': args.skip_prompts,
        'skip_checks': args.skip_checks,
        'clean': args.clean,
        'overwrite': args.overwrite,
        'pipeline': args.pipeline,
    })
