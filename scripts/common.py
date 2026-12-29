"""Profile loading, shared by the scripts. Standard library only."""
import json, os, re
from pathlib import Path

ROOT = Path(os.environ.get("JOBBOT_ROOT", Path(__file__).resolve().parent.parent))
PROFILE, DATA = ROOT / "profile", ROOT / "data"
ANSWERS = DATA / "answers.json"


class BotError(Exception):
    pass


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise BotError(f"File not found: {path}")
    except json.JSONDecodeError as e:
        raise BotError(f"Invalid JSON in {path}: {e}")


def answers():
    return read_json(ANSWERS) if ANSWERS.exists() else []


def facts():
    """{ID: {"text", "status"}} from profile.md, plus the approved answers."""
    out = {}
    for line in (PROFILE / "profile.md").read_text(encoding="utf-8").splitlines():
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) == 4 and re.fullmatch(r"[A-Z]+\d+", c[0]):
            out[c[0]] = {"text": c[1], "status": c[3]}
    for a in answers():
        out[a["id"]] = {"text": a["text"], "status": "ok"}
    return out


def allowed_skills():
    prefix, names = "- Allowed:", []
    for line in (PROFILE / "profile.md").read_text(encoding="utf-8").splitlines():
        if line.startswith(prefix):
            names += [s.strip() for s in line[len(prefix):].split(",")]
    names += [a["skill"] for a in answers() if a.get("skill")]
    return {n.lower(): n for n in names if n}
