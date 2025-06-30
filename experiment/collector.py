import json
import os
from pathlib import Path
from typing import Any, Generator
from itertools import product

from scenario import Scenario
from pipeline import executor


def get_filename(model: str, temperature: float, top_p: float) -> str:
    return "%s.temp-%.2f.top_p-%.2f.gen.json" % (model, temperature, top_p)


def collect(experiment: Scenario, models: list[str], n: int, output_dir: Path, system_prompt: str,
            overwrite: bool) -> None:
    prompts: list[str] = experiment.get_prompts()
    output_subdir = output_dir / experiment.name

    combinations = list(product(
        models, experiment.temperatures, experiment.top_ps
    ))

    files = {f for f in os.listdir(output_subdir) if os.path.isfile(output_subdir / f) and f.endswith('.gen.json')}

    new_models = set()
    new_temperatures = set()
    new_top_ps = set()

    for m, t, tp in combinations:
        filename = get_filename(m, t, tp)
        if filename in files and not overwrite:
            print(f"Skipping {filename} because it already exists")
            continue
        new_models.add(m)
        new_temperatures.add(t)
        new_top_ps.add(tp)

    responses: Generator[dict[str, Any], None, None] = executor.execute_batch(
        list(sorted(new_models)), prompts, list(sorted(new_temperatures)), list(sorted(new_top_ps)), n, system_prompt)

    for response in responses:
        output_subdir.mkdir(parents=True, exist_ok=True)
        save_response(response, output_subdir)


def save_response(response: dict[str, Any], output_dir: Path):
    file_name = get_filename(response['model'], response['temperature'], response['top_p'])
    file_path = output_dir / file_name
    with open(file_path, 'w') as f:
        f.write(json.dumps(response, indent=2))
        print("Saved", file_path)
