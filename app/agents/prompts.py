from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2] / "skills"


def skill_prompt(*roles):
    return "\n\n".join(
        (SKILLS / role / "SKILL.md").read_text(encoding="utf-8") for role in roles
    )
