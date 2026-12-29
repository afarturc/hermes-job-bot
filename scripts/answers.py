"""Stores an answer from the candidate as a fact. Usage: answers.py add FILE.json | list
FILE.json: {"text": "the fact", "skill": "optional name"}"""
import json, sys
from datetime import date
from common import ANSWERS, DATA, BotError, answers, read_json

def main(a):
    if a[:1] == ["list"]:
        for r in answers():
            print(f'{r["id"]} ({r["date"]}): {r["text"]}' + (f' [skill: {r["skill"]}]' if r.get("skill") else ""))
        return
    if len(a) != 2 or a[0] != "add":
        raise BotError(__doc__)
    new = read_json(a[1])
    if not str(new.get("text", "")).strip():
        raise BotError('Missing "text".')
    items = answers()
    r = {"id": f"R{len(items) + 1}", "date": date.today().isoformat(), "text": new["text"].strip()}
    if new.get("skill"):
        r["skill"] = new["skill"].strip()
    DATA.mkdir(exist_ok=True)
    ANSWERS.write_text(json.dumps(items + [r], ensure_ascii=False, indent=2), encoding="utf-8")
    print(f'Saved as {r["id"]}.')

if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except BotError as e:
        sys.exit(f"ERROR: {e}")
