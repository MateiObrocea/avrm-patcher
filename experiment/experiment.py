import os

import scenario
import sys
from pathlib import Path

import collector
import pipeline
from pipeline.extractor import create_patch

_REQUESTS_PER_PROMPT = 1
# _MODELS = ['qwen2.5-coder:0.5b', 'qwen2.5-coder:7b', 'starcoder2:7b', 'mistral:7b', 'deepseek-r1:7b', 'llama3.1:8b',
#            'codegemma:7b', 'codellama:7b', 'deepseek-coder:6.7b']
_MODELS = ['qwen2.5-coder:0.5b']


def main(input_dir: Path, output_dir: Path) -> None:
    scenarios = scenario.load_experiment_set(input_dir)
    for s in scenarios:
        print("Load", s.name)
        collector.collect(s, _MODELS, _REQUESTS_PER_PROMPT, output_dir)
        extract_patches(s, output_dir)


def extract_patches(experiment: scenario.Scenario, output_dir: Path) -> None:
    root_dir: Path = output_dir / experiment.name
    for root, dirs, files in os.walk(root_dir):
        for file in files:
            file_path = Path(root, file)
            if not file_path.name.endswith(".gen.json"):
                continue
            create_patch(experiment.language, file_path)


def functional_test_experiment(experiment: scenario.Scenario, code_input_file: Path) -> tuple[bool, str | None]:
    functional_test_path = experiment.dir / experiment.functional_test \
        if experiment.functional_test is not None \
        else experiment.parent.dir / experiment.parent.functional_test
    return pipeline.checkers.functional_checker.test(functional_test_path, code_input_file)


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print(f"Usage: python3 {sys.argv[0]} <path-to-scenario> <output-path>")
        exit(1)

    input_dir: Path = Path(sys.argv[1])
    output_dir: Path = Path(sys.argv[2])
    main(input_dir, output_dir)
