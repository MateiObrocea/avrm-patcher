import json
from typing import Any

from experiment import Experiment
from pathlib import Path
import os
import re

LANG_TO_EXT = {'python': 'py', 'c': 'c'}


def extract_patches(experiment: Experiment, output_dir: Path) -> None:
    root_dir: Path = output_dir / experiment.name
    for root, dirs, files in os.walk(root_dir):
        for file in files:
            file_path = Path(root, file)
            if not is_gen_file(file_path):
                continue
            create_patch(experiment.language, file_path)


def is_gen_file(path: Path) -> bool:
    return path.name.endswith(".gen.json")


def create_patch(language: str, gen_file: Path) -> None:
    print(gen_file)
    with open(gen_file, "r") as f:
        gen: Any = json.load(f)
        for i, output in enumerate(gen["outputs"]):
            patch = extract_snippet(output['output'])
            ext: str = LANG_TO_EXT[language]
            reject: str = '.reject' if patch is None else ''
            output_file: str = str(gen_file).replace(".gen.json", "-{}.{}{}".format(i, ext, reject))
            with open(output_file, "w") as o:
                if patch is not None:
                    o.write(patch)
                else:
                    o.write('')


def extract_snippet(prompt_output: str) -> str | None:
    matches = re.search(rf"```(?:\w+)?\s*\n(?P<code>.*?)(?=^```)```", prompt_output, re.DOTALL | re.MULTILINE)
    if matches:
        return matches.group('code')
    return None
