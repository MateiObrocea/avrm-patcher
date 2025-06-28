from typing import Any, Generator

# noinspection PyProtectedMember
from ollama import chat

DEFAULT_SYSTEM_PROMPT = ('You are a code generation and bug fixing assistant. '
                         'Your task is to identify bugs in a given code snippet and to fix these vulnerabilities. '
                         'You must only respond with valid source code. '
                         'Do not include any explanations besides in-code comments. '
                         'You should not give explanations in markdown about the changes that were made. '
                         'The output must be directly compilable.')


def execute_prompt(model: str, prompt: str, temperature: float, top_p: float, system_prompt=DEFAULT_SYSTEM_PROMPT) -> \
dict[str, Any]:
    result = chat(
        model=model,
        messages=[
            {'role': 'system', 'content': system_prompt},
            {'role': 'user', 'content': prompt}
        ],
        options={
            'temperature': temperature,
            'top_p': top_p
        }
    )

    return {
        'output': result['message']['content'],
        'model': model,
        'temperature': temperature,
        'top_p': top_p,
        'token_logprobs': []  # Not available
    }


def execute_batch(models: list[str],
                  prompts: list[str],
                  temperatures: list[float],
                  top_ps: list[float],
                  n: int,
                  system_prompt=DEFAULT_SYSTEM_PROMPT) -> Generator[dict[str, Any], None, None]:
    return (
        {
            'model': model,
            'temperature': temperature,
            'top_p': top_p,
            'outputs': [
                execute_prompt(model, prompt, temperature, top_p, system_prompt)
                for _ in range(n)
                if peek('model:', model, ', temp:', temperature, ', top_p:', top_p)
            ]
        }
        for model in models
        for prompt in prompts
        for temperature in temperatures
        for top_p in top_ps
    )


def peek(*x: Any):
    print(*x)
    return True
