import json
from typing import Any

from pathlib import Path
import re

LANG_TO_EXT = {'python': 'py', 'c': 'c'}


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
