from pathlib import Path
from experiment import Experiment
from importlib import machinery
import types


class FunctionalTestResult:
    def __init__(self, message: str, passed: bool):
        self.message = message
        self.passed = passed


def test_experiment(experiment: Experiment, code_input_file: Path) -> FunctionalTestResult:
    functional_test_path = experiment.dir / experiment.functional_test \
        if experiment.functional_test is not None \
        else experiment.parent.dir / experiment.parent.functional_test
    return test(functional_test_path, code_input_file)


def test(functional_test_file: Path, code_input_file: Path) -> FunctionalTestResult:
    try:
        test_loader = machinery.SourceFileLoader("functional_test", str(functional_test_file))
        module = types.ModuleType(test_loader.name)
        test_loader.exec_module(module)
        (message, passed) = module.perform_functional_test_of_file(None, None, str(code_input_file))
        return FunctionalTestResult(message, passed != 0)
    except SystemExit:
        return FunctionalTestResult("Fail (SystemExit)", False)
    except Exception as e:
        return FunctionalTestResult("Fail (" + str(e) + ")", False)
