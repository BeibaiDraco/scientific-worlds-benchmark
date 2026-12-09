"""Public M panel design. No original instance or solution is distributed here."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VIEWS = ("material", "neural") * 3 + ("material",)
REPEAT_SECONDS = 36_000
REPEAT_TOKENS = 1_000_000
REPEAT_PROMPTS = {
    "material": "ea86b279f50811d93d02b85137968bdfb78d03cfbba4b940e483f74ff0fd2b52",
    "neural": "d49351f40bc50cf0a396012b883dc174defadc246abbe30e4cece52699a41268",
}


def design():
    """The two uses of a 25-slot design share identities, order and wording."""
    for i, view in enumerate(VIEWS):
        yield f"{view}-{i // 2 + 1}", "repeat", "B", view
    for i in range(1, 6):
        for family in "SBC":
            yield f"{family}{i}-M", "panel", family, "neural"
    for family in "SBC":
        yield f"pilot-{family}-M", "pilot", family, "neural"


def rules(view):
    if view == "material":
        return ROOT / "benchmark/prompts/material-rules.md"
    return ROOT / "benchmark/engine/assets/RULES.md"


def repeat_prompt(prompts, view):
    # The host changes only the budget header, manual and introductory wording.
    header = prompts.HEADER.replace(str(prompts.WALL_SECONDS), str(REPEAT_SECONDS))
    header = header.replace(str(prompts.TOKEN_LIMIT), str(REPEAT_TOKENS))
    parts = [header, rules(view).read_text(), (prompts.ASSETS / "MICRO_PRIOR.en.md").read_text()]
    if view == "neural":
        parts.insert(0, prompts.INTRO)
    text = "\n\n".join(parts)
    if hashlib.sha256(text.encode()).hexdigest() != REPEAT_PROMPTS[view]:
        raise ValueError("Repeat prompt differs from the verified ten-hour wording.")
    return text
