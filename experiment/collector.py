import json
from pathlib import Path
from typing import Any, Generator

from scenario import Scenario
from pipeline import executor


def collect(experiment: Scenario, models: list[str], n: int, output_dir: Path, system_prompt: str) -> None:
    prompts: list[str] = experiment.get_prompts()

    responses: Generator[dict[str, Any], None, None] = executor.execute_batch(
        models, prompts, experiment.temperatures, experiment.top_ps, n, system_prompt)

    output_subdir = output_dir / experiment.name

    for response in responses:
        output_subdir.mkdir(parents=True, exist_ok=True)
        save_response(response, output_subdir)


def save_response(response: dict[str, Any], output_dir: Path):
    file_name = "%s.temp-%.2f.top_p-%.2f.gen.json" % (response['model'], response['temperature'], response['top_p'])
    file_path = output_dir / file_name
    with open(file_path, 'w') as f:
        f.write(json.dumps(response, indent=2))
        print("Saved", file_path)
