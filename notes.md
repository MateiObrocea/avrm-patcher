# Patcher

## Pipeline

1. Input buggy code
2. Generate potential patch with LLM
3. Extract patch from output
    - (Regenerate original patch if failure)
4. Test patch (python or c compiler)
    - (Regenerate patch based on error, back to step 3)
5. Test patch (codeql) -> get vulnerabilities / functional issues
    - (Regenerate patch based on issues, back to step 3)
6. Fuzz patch -> return inputs for which it crashes (if it crashes)
    - (Regenerate patch based on crashes, back to step 3)

## TODO

- Better command line arguments for patcher.py
    - Max repetition on regeneration
    - Ability to overwrite config (models, temperatures, top_p)
    - Ability to input code file only