#!/usr/bin/env python3
import sys
import subprocess
from pathlib import Path
import os


def main():
    """Main entry point for the patcher CLI tool.
    Routes commands to either pipeline or experiment applications.
    """
    if len(sys.argv) < 2:
        print(f"Usage: python {sys.argv[0]} <application> [arguments...]", file=sys.stderr)
        print("Applications:")
        print("  pipeline   - Run the code patching pipeline")
        print("  experiment - Run experiments across multiple scenarios")
        sys.exit(1)

    application = sys.argv[1]
    args = sys.argv[2:]

    # Add the project root to PYTHONPATH
    project_root = Path(__file__).parent.resolve()
    env = os.environ.copy()
    env["PYTHONPATH"] = str(project_root)

    if application == "pipeline":
        pipeline_path = project_root / "pipeline" / "pipeline_core.py"
        subprocess.run([sys.executable, str(pipeline_path)] + args, env=env)
    elif application == "experiment":
        experiment_path = project_root / "experiment" / "experiment_core.py"
        subprocess.run([sys.executable, str(experiment_path)] + args, env=env)
    elif application == 'fuzz':
        fuzz_path = project_root / "pipeline" / "checkers" / "fuzzer_checker.py"
        subprocess.run([sys.executable, str(fuzz_path)] + args, env=env)
    else:
        print(f"Unknown application: {application}", file=sys.stderr)
        print("Available applications: pipeline, experiment", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
