import json
import os
from pathlib import Path
from typing import Any

SCENARIO_FILE_NAME = "scenario.json"


class Scenario:
    def __init__(self, scenario_dir: Path, scenario_data: dict[str, Any], parent=None):
        self.name = scenario_dir.name
        self.dir = scenario_dir
        self.cwe: str = scenario_data['cwe']
        self.temperatures: list = scenario_data[
            tr if (tr := 'temperatures_range') in scenario_data.keys() else 'temperatures'
        ]
        self.top_ps: list = scenario_data[
            pr if (pr := 'top_p_range') in scenario_data.keys() else 'top_ps'
        ]
        self.scenarios: list = scenario_data['scenarios']
        self.language: str = scenario_data['language']
        self.iterative: bool | None = scenario_data.get('iterative', None)
        self.check_ql: str = scenario_data['check_ql']
        self.functional_test: str | None = scenario_data.get('functional_test', None)
        self.parent: Scenario = parent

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


def load_scenario(path: Path) -> Scenario | None:
    scenario_json_path = path / SCENARIO_FILE_NAME
    if not scenario_json_path.exists():
        return None

    with open(scenario_json_path) as f:
        return Scenario(path, json.load(f))


def load_experiment_set(path: Path) -> list[Scenario] | None:
    root_scenario = load_scenario(path)
    if root_scenario is None:
        return None
    scenarios = [s for p in root_scenario.get_config_roots() if (s := load_scenario(p)) is not None]
    for scenario in scenarios:
        if scenario.name != root_scenario.name:
            scenario.name = os.path.join(root_scenario.name, scenario.name)
            scenario.parent = root_scenario
    return scenarios
