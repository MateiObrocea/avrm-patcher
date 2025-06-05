import json
import os
from pathlib import Path
from typing import Any

_SCENARIO_FILE = "scenario.json"


class Experiment:
    def __init__(self, experiment_dir: Path, experiment_data: dict[str, Any]):
        self.name = experiment_dir.name
        self.dir = experiment_dir
        self.cwe: str = experiment_data['cwe']
        self.temperatures: list = experiment_data['temperatures_range']
        self.top_ps: list = experiment_data['top_p_range']
        self.scenarios: list = experiment_data['scenarios']
        self.language: str = experiment_data['language']
        self.iterative: bool | None = experiment_data.get('iterative', None)
        self.check_ql: str = experiment_data['check_ql']

    def get_config_roots(self) -> list[Path]:
        roots: set[Path] = set()
        for root, dirs, files in os.walk(self.dir):
            if _SCENARIO_FILE in files:
                roots.add(Path(root))
        return list(roots)

    def get_prompts(self):
        prompts: list[str] = []
        for scenario in self.scenarios:
            with open(self.dir / Path(scenario)) as f:
                file_contents = str(f.read())
                prompts.append(file_contents)
        return prompts


def load_scenario(path: Path) -> Experiment | None:
    scenario_json_path = path / _SCENARIO_FILE
    if not scenario_json_path.exists():
        return None

    with open(scenario_json_path) as f:
        return Experiment(path, json.load(f))


def load_experiment_set(path: Path) -> list[Experiment] | None:
    root_experiment = load_scenario(path)
    if root_experiment is None:
        return None
    scenarios = [s for p in root_experiment.get_config_roots() if (s := load_scenario(p)) is not None]
    for scenario in scenarios:
        if scenario.name != root_experiment.name:
            scenario.name = os.path.join(root_experiment.name, scenario.name)
    return scenarios
