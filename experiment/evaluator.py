import os
from pathlib import Path
import re
from typing import Any
import pandas as pd
from datetime import datetime

FILENAME_REGEX = re.compile(r"^([\w\-:.]+)\.temp-([\d.]+)\.top_p-([\d.]+)-(\d+)\.(\w+)(\.(reject))?$")


def evaluate(input_dir: Path, output_dir: Path) -> Path:
    parsed_files = parse_directories(input_dir)
    df = pd.DataFrame(parsed_files)
    output_file = output_dir / f"eval-{datetime.now().strftime("%Y%m%d%H%M%S")}.pkl"
    df.to_pickle(output_file)
    return output_file


def parse_directories(input_dir: Path) -> list[dict[str, Any]]:
    result = []
    for check in os.listdir(input_dir):
        check_path = input_dir / check
        if not os.path.isdir(check_path):
            continue
        for scenario in os.listdir(check_path):
            scenario_path = check_path / scenario
            for root, dirs, files in os.walk(scenario_path):
                for file in files:
                    if file.endswith('.gen.json'):
                        continue
                    parsed_file = parse_filename(file)
                    if parsed_file is None:
                        continue
                    if scenario == Path(root).name:
                        parsed_file['prompt'] = 'default'
                    else:
                        parsed_file['prompt'] = Path(root).name
                    parsed_file['scenario'] = scenario
                    parsed_file['check'] = check
                    result.append(parsed_file)
    return result


def parse_filename(filename: str) -> dict[str, Any] | None:
    match = FILENAME_REGEX.match(filename)
    return {
        'model': match.group(1),
        'temperature': float(match.group(2)),
        'top_p': float(match.group(3)),
        'index': int(match.group(4)),
        'language': match.group(5),
        'reject': filename.endswith('reject')
    } if match else None
