import collector
import experiment
import sys
from pathlib import Path

import extractor

_REQUESTS_PER_PROMPT = 1
# _MODELS = ['qwen2.5-coder:0.5b', 'qwen2.5-coder:7b', 'starcoder2:7b', 'mistral:7b', 'deepseek-r1:7b', 'llama3.1:8b',
#            'codegemma:7b', 'codellama:7b', 'deepseek-coder:6.7b']
_MODELS = ['qwen2.5-coder:0.5b']


def main(input_dir: Path, output_dir: Path) -> None:
    scenarios = experiment.load_experiment_set(input_dir)
    for scenario in scenarios:
        print("Load", scenario.name)
        # collector.collect(scenario, _MODELS, _REQUESTS_PER_PROMPT, output_dir)
        extractor.extract_patches(scenario, output_dir)


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print("Usage: python3 patcher.py <path-to-experiment> <output-path>")
        exit(1)

    input_dir: Path = Path(sys.argv[1])
    output_dir: Path = Path(sys.argv[2])
    main(input_dir, output_dir)
