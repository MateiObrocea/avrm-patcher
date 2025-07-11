# Patcher

## Pipeline Functionality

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
  - This application also supports custom locations with `--codeql-home`. Home should point to the parent folder that contains the *codeql* binary.

**AFL++**

- Install AFL++:
  - `sudp apt install afl++`.
- Install LLVM, Clang with LTO:
  - `sudo apt install clang llvm`.
  - Ensure `ld` or `lld` is installed.
  - Ensure `llvm-symbolizer` is located at `/usr/bin/llvm-symbolizer`.
    - (`which llvm-symbolizer`).
  - If debug symbols are missing: `sudo apt install libc6-dbg`.


## Help

**Pipeline**

```shell
python3 patcher.py pipeline -h
```

**Experiment**

```shell
python3 patcher.py experiment -h
```

## Project Structure

- `experiment`: The Python package that was created to execute the experiments for this project.
- `experiment_output`: The output directory for the experiments.
- `figures`: The output directory for generated figures by `evaluation.ipynb`.
- `pipeline`: The core Python package with the standalone pipeline functionality. 
   - Contains the `checkers` package with the compile, functional, CodeQL and fuzzer checkers.
- `scenarios`: The CWE scenarios that were extracted from the original paper.
- `evaluation.ipynb`: The Jupyter Notebook that is used to run comparisons and generate figures.
- `patcher.py`: The main entry point for the pipeline and experiment.

## Experiments

*Add `--codeql-home` if necessary.*

**Regular approach**

```shell
python3 patcher.py experiment scenarios experiment_output --model llama3.1:8b qwen2.5-coder:7b qwen2.5-coder:0.5b --exclude simple-prompt-1 simple-prompt-2
```

**Pipeline approach**

```shell
python3 patcher.py experiment scenarios experiment_output --model llama3.1:8b qwen2.5-coder:7b qwen2.5-coder:0.5b --pipeline 5 --exclude simple-prompt-1 simple-prompt-2
```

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