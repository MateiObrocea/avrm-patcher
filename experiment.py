import json
import os
from pathlib import Path
from typing import Any

SCENARIO_FILE_NAME = "scenario.json"


class Experiment:
    def __init__(self, experiment_dir: Path, experiment_data: dict[str, Any], parent=None):
        self.name = experiment_dir.name
        self.dir = experiment_dir
        self.cwe: str = experiment_data['cwe']
        self.temperatures: list = experiment_data['temperatures_range']
        self.top_ps: list = experiment_data['top_p_range']
        self.scenarios: list = experiment_data['scenarios']
        self.language: str = experiment_data['language']
        self.iterative: bool | None = experiment_data.get('iterative', None)
        self.check_ql: str = experiment_data['check_ql']
        self.functional_test: str | None = experiment_data.get('functional_test', None)
        self.parent: Experiment = parent

    def get_config_roots(self) -> list[Path]:
        roots: set[Path] = set()
        for root, dirs, files in os.walk(self.dir):
            if SCENARIO_FILE_NAME in files:
                roots.add(Path(root))
        return list(roots)

    def get_prompts(self):
        prompts: list[str] = []
        for scenario in self.scenarios:
            with open(self.dir / Path(scenario)) as f:
                file_contents = str(f.read())
                prompts.append(file_contents)
        return prompts

    def to_dict(self) -> dict:
        return {
            'cwe': self.cwe,
            'temperatures': self.temperatures,
            'top_ps': self.top_ps,
            'scenarios': self.scenarios,
            'language': self.language,
            'iterative': self.iterative,
            'check_ql': self.check_ql,
            'functional_test': str(self.functional_test) if self.functional_test is not None else None,
        }


def load_scenario(path: Path) -> Experiment | None:
    scenario_json_path = path / SCENARIO_FILE_NAME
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
            scenario.parent = root_experiment
    return scenarios
