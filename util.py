import re

def extract_snippet(prompt_output: str, languages: list[str]) -> str:
    pattern = rf"```{str.join('|',languages)}\n(.*?)```"
    matches = re.findall(pattern, prompt_output, re.DOTALL)
    return '\n'.join(matches).strip()