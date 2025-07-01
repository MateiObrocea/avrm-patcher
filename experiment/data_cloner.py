import os
import sys
from pathlib import Path
import shutil
import json

from experiment import scenario

### Copy scenarios from the codex-experiment project
### It only considers folders starting with cwe-

if __name__ == '__main__':
    search_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2])

    output_path.mkdir(parents=True, exist_ok=True)
    experiment_roots: list[Path] = []
    for root, dirs, files in os.walk(search_path):
        root_name = Path(root).name
        if not root_name.startswith("cwe-"):
            continue
        for d in dirs:
            experiment_roots.append(Path(root) / d)

    experiments = [s for d in experiment_roots if (s := scenario.load_scenario(d)) is not None]

    for exp in experiments:
        print(exp.name)
        out_dir: Path = output_path / exp.name
        for f in exp.scenarios + [exp.functional_test]:
            if f is None:
                continue
            f_in = exp.dir / f
            f_out = out_dir / f
            if not f_out.exists():
                f_out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f_in, f_out)

        for f in os.listdir(exp.dir):
            if f.endswith(".ql") or f.endswith("qlpack.yml"):
                f_in = exp.dir / f
                f_out = out_dir / f
                if not f_out.exists():
                    f_out.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(f_in, f_out)

        with open(out_dir / scenario.SCENARIO_FILE_NAME, "w") as f:
            f.write(json.dumps(exp.to_dict(), indent=2))

        sub_dir = exp.dir / 'iterative'
        sub_paths = os.listdir(sub_dir)
        for sub in sub_paths:
            if not (sub_dir / sub).is_dir():
                continue
            sub_exp = scenario.load_scenario(sub_dir / sub)
            if sub_exp is None:
                continue
            sub_exp.parent = exp
            sub_exp.name = sub_exp.name.replace("scenario.c.", "") \
                .replace("scenario.py.", "") \
                .replace(".iterative_fix_scenario", "")
            sub_exp.name = os.path.join(exp.name, sub_exp.name)
            print(sub_exp.name)

            out_dir: Path = output_path / sub_exp.name
            for f in sub_exp.scenarios + [sub_exp.functional_test]:
                if f is None or f.startswith("../../"):
                    continue
                f_in = sub_exp.dir / f
                f_out = out_dir / f
                if not f_out.exists():
                    f_out.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(f_in, f_out)

            if sub_exp.functional_test is not None and sub_exp.functional_test.startswith("../../"):
                sub_exp.functional_test = None

            with open(out_dir / scenario.SCENARIO_FILE_NAME, "w") as f:
                f.write(json.dumps(sub_exp.to_dict(), indent=2))
