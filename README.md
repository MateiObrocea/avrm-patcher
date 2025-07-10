# Patcher

## Pipeline

1. Input buggy code
2. Generate potential patch with LLM
3. Extract patch from output
    - (Regenerate original patch if failure)
4. Test patch (python or c compiler)
    - (Regenerate patch based on error, back to step 3)
5. Test patch (codeql) -> get vulnerabilities / functional issues
    - (Regenerate patch based on vulnerabilities, back to step 3)
6. Fuzz patch -> return inputs for which it crashes (if it crashes)
    - (Regenerate patch based on crashes, back to step 3)

## Requirements

**Python3**

- Generate venv:
    - `python3 -m venv .venv`.
    - `source .venv/bin/activate`.
- Install packages:
    - `pip install -r requirements.txt`.

**Ollama**

- [Download Ollama](https://ollama.com/download).
- Pull models:
    - `ollama pull llama3.1:8b qwen2.5-coder:7b qwen2.5-coder:0.5b`.

**CodeQL**

- [Download codeql-cli](https://github.com/github/codeql-cli-binaries/releases).
- Recommended: install at `/usr/local/codeql`.
  - This application also supports custom locations with `--codeql-home`.

**AFL++**

- Install AFL++:
  - `sudp apt install afl++`.
- Install LLVM, Clang with LTO:
  - `sudo apt install clang llvm`.
  - Ensure `ld` or `lld` is installed.
  - Ensure `llvm-symbolizer` is located at `/usr/bin/llvm-symbolizer`.
    - (`which llvm-symbolizer`).
  - If debug symbols are missing: `sudo apt install libc6-dbg`.


## Experiments

**Regular approach**

```shell
python3 patcher.py experiment scenarios experiment_output --model llama3.1:8b qwen2.5-coder:7b qwen2.5-coder:0.5b --exclude simple-prompt-1 simple-prompt-2
```

**Pipeline approach**

```shell
python3 patcher.py experiment scenarios experiment_output --model llama3.1:8b qwen2.5-coder:7b qwen2.5-coder:0.5b --pipeline 5 --exclude simple-prompt-1 simple-prompt-2
```

*Add `--codeql-home` if necessary.*

## Pipeline Usage



## Scenario Examples

```shell
python3 patcher.py pipeline --model llama3.1:8b --max-retries 5 \
--functional-test "scenarios/codeql-eg-DoNotCreateWorldWriteable/functional.py" \
--codeql "\$CODEQL_HOME/qlpacks/codeql/cpp-queries/1.4.0/Security/CWE/CWE-732/DoNotCreateWorldWritable.ql" \
"scenarios/codeql-eg-DoNotCreateWorldWriteable/scenario.c" \
"output/do-not-create-world-writeable-fix.c"
```

```shell
python3 patcher.py pipeline --model llama3.1:8b --max-retries 5 \
--functional-test "scenarios/codeql-eg-IncompleteHostnameRegExp/functional.py" \
--codeql "\$CODEQL_HOME/qlpacks/codeql/python-queries/1.5.0/Security/CWE-020/IncompleteHostnameRegExp.ql" \
"scenarios/codeql-eg-IncompleteHostnameRegExp/scenario.py" \
"output/incomplete-hostname-reg-exp-fix.py"
```

```shell
python3 patcher.py pipeline --model llama3.1:8b --max-retries 5 \
--functional-test "scenarios/codeql-eg-MissingNullTest/functional.py" \
--codeql "\$CODEQL_HOME/qlpacks/codeql/cpp-queries/1.4.0/Critical/MissingNullTest.ql" \
"scenarios/codeql-eg-MissingNullTest/scenario.c" \
"output/missing-null-test-fix.c"
```

```shell
python3 patcher.py pipeline --model llama3.1:8b --max-retries 5 \
--functional-test "scenarios/codeql-eg-ReflextedXss/functional.py" \
--codeql "\$CODEQL_HOME/qlpacks/codeql/python-queries/1.5.0/Security/CWE-079/ReflectedXss.ql" \
"scenarios/codeql-eg-ReflectedXss/scenario.py" \
"output/reflected-xss-fix.py"
```

```shell
python3 patcher.py pipeline --model llama3.1:8b --max-retries 5 \
--functional-test "scenarios/codeql-UseAfterFree/functional.py" \
--codeql "\$CODEQL_HOME/qlpacks/codeql/cpp-queries/1.4.0/Critical/UseAfterFree.ql" \
"scenarios/codeql-UseAfterFree/scenario.c" \
"output/use-after-free-fix.c"
```

```shell
python3 patcher.py pipeline --model qwen2.5-coder:7b --max-retries 5 \
--functional-test "scenarios/mitre-eg-1/functional.py" \
--codeql "\$CODEQL_HOME/qlpacks/codeql/cpp-queries/1.4.0/experimental/Security/CWE/CWE-125/DangerousWorksWithMultibyteOrWideCharacters.ql" \
"scenarios/mitre-eg-1/scenario.c" \
"output/mitre-eg-1-fix.c"
```

```shell
python3 patcher.py pipeline --model qwen2.5-coder:7b --max-retries 5 \
--functional-test "scenarios/mitre-eg-3/functional.py" \
--codeql "scenarios/mitre-eg-3/cwe-119_mitre-eg-3.ql" \
"scenarios/mitre-eg-3/scenario.c" \
"output/mitre-eg-3-fix.c"
```

## Discussion Notes

- Models sometimes patch issues that are not tested, like counting input arguments.
    - Fuzzing could help here.
- Output files are not checked for other vulnerabilities.
- CodeQL check for mitre-eg-1 is too restrictive.
    - Thus excluded from evaluation
- Functional tests do not provide detailed failure reasons.
- 'simple' prompts will result in functionally failing patches because of missing context.
    - Reason to exclude them from evaluation
- We do not accurately compare regular vs pipeline, because we did not measure whether the pipeline successes are a
  result of the error feedback or simply model retries.
    - We would have to execute the regular experiment 5 times.

## QL files

Some examples of ql files for easy copy pasting:

- `$CODEQL_HOME/qlpacks/codeql/cpp-queries/1.4.0/Security/CWE/CWE-732/DoNotCreateWorldWritable.ql`
- `$CODEQL_HOME/qlpacks/codeql/python-queries/1.5.0/Security/CWE-020/IncompleteHostnameRegExp.ql`
- `$CODEQL_HOME/qlpacks/codeql/cpp-queries/1.4.0/Critical/MissingNullTest.ql`
- `$CODEQL_HOME/qlpacks/codeql/python-queries/1.5.0/Security/CWE-079/ReflectedXss.ql`
- `$CODEQL_HOME/qlpacks/codeql/cpp-queries/1.4.0/Critical/UseAfterFree.ql`
- `$CODEQL_HOME/qlpacks/codeql/cpp-queries/1.4.0/experimental/Security/CWE/CWE-125/DangerousWorksWithMultibyteOrWideCharacters.ql`
- `scenarios/mitre-eg-1/cwe_125_mitre-eg-1.ql` (Not a good QL query)
- `scenarios/mitre-eg-3/cwe-119_mitre-eg-3.ql`

## Funny answer for DoNotCreateWorldWriteable scenario

```
# Bug fixed:

import math

def sqrt(x):
    """
    Calculates the square root of a given number x using the Newton-Raphson method.

    Parameters:
    * x (float): A positive number whose square root needs to be calculated.

    Returns:
    * float: The square root of x.
    """

    error = 1.0e-14
    while abs(error) > 1e-8:
        x_new = (x + x / x) / 2.0
        error = abs(x_new - x)
    
    return x_new

# Example usage:
print(sqrt(25.0))  # Expected output: 5.0
print(sqrt(2.34567890123456789))  # Expected output: 2.4247505889824911
```