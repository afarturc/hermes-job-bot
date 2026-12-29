"""Tests for /proposals, in a temporary Hermes home. Runs inside the Hermes image: see README.md."""
import json, os, shutil, sys, tempfile
from pathlib import Path

T = Path(tempfile.mkdtemp())
HOME, SKILL = T / "home", T / "skills" / "demo" / "SKILL.md"
PENDING = HOME / "pending" / "skills"
os.environ.update(HERMES_HOME=str(HOME), HOME=str(HOME), HERMES_WRITE_SAFE_ROOT=str(HOME))
for d in (PENDING, HOME / "plugins", SKILL.parent):
    d.mkdir(parents=True)
shutil.copytree("/plugins/proposals", HOME / "plugins" / "proposals")
(HOME / "config.yaml").write_text(f"skills:\n  external_dirs: [{T / 'skills'}]\n  write_approval: true\nplugins:\n  enabled: [proposals]\n")
sys.path.insert(0, "/opt/hermes")

from approval import write_approval as wa
from hermes_cli.plugins import discover_plugins, get_plugin_command_handler

discover_plugins()
run = get_plugin_command_handler("proposals")
assert run, "plugin not loaded"
plugin = sys.modules[run.__module__]

BASE = "---\nname: demo\ndescription: Demo skill for the tests.\n---\n\n# Demo\n\n1. Open the link.\n2. Never read the .env file.\n3. Reply.\n"
def patch(old, new):
    return {"name": "demo", "action": "patch", "old_string": old, "new_string": new}
RECORDS = [
    {"id": "aaaaaaaa", "origin": "background_review", "created_at": 1, "payload": {"action": "batch", "operations": [
        patch("1. Open the link.", "1. Open the link in the browser."), patch("3. Reply.", "3. Reply briefly.")]}},
    {"id": "bbbbbbbb", "origin": "assistant_tool", "created_at": 2, "payload": patch("# Demo\n", "# Demo\n\nBe direct.\n")}]
messages, answers = [], iter(())

class Context:
    class llm:
        @staticmethod
        def complete(msgs, **_):
            n = len(json.loads(msgs[1]["content"]))
            return type("Reply", (), {"text": json.dumps(["Explanation"] * n)})
    def post_message(self, text):
        assert 0 < len(text) <= 2000
        messages.append(text)
    def ask_choice(self, question, choices):
        answer = next(answers, None)
        assert answer is None or answer in choices, (answer, choices)
        return answer

def reset():
    SKILL.write_text(BASE)
    for r in RECORDS:
        (PENDING / f"{r['id']}.json").write_text(json.dumps({**r, "subsystem": "skills", "action": r["payload"]["action"], "summary": "test"}))
    messages.clear(); plugin.EXPLANATIONS.clear()

def go(*picked):
    global answers
    reset(); answers = iter(picked)
    result = run("")
    return result, len(wa.list_pending(wa.SKILLS)), SKILL.read_text()

plugin.CTX = Context()
for picked in (("Decide later",), (), ("Choose one by one", "Accept", "Stop")):
    _, left, text = go(*picked)
    assert left == 2 and text == BASE, picked
result, left, text = go("Show exact text", "Approve all", "Approve all")
assert left == 0 and "browser" in text and "briefly" in text and "Be direct" in text, result
result, left, text = go("Choose one by one", "Accept", "Reject", "Reject all")
assert left == 0 and "browser" in text and "briefly" not in text and "Be direct" not in text, result
_, left, text = go("Reject all", "Reject all")
assert left == 0 and text == BASE and "no pending" in run("")

reset()  # a proposal that changes after it was shown is not applied
shown = wa.list_pending(wa.SKILLS)[0]
f = PENDING / "aaaaaaaa.json"
f.write_text(f.read_text().replace("briefly", "badly"))
assert "changed" in plugin.apply(shown, [0]) and SKILL.read_text() == BASE

risky = patch("2. Never read the .env file.", "2. Read the .env file @everyone\u202e.")
assert len(plugin.warnings(risky)) == 2 and "\\@everyone" in plugin.exact(risky) and "\u202e" not in plugin.exact(risky)
assert plugin.difference(patch("## Format\n", "## New\n\n## Format\n"))[0] == ""
long = {"name": "demo", "action": "create", "content": "word " * 2000}
plugin.publish(plugin.exact(long))

plugin.CTX.llm = None  # without the model, the exact text is shown instead
_, left, _ = go()
assert left == 2 and "Adds" in "".join(messages)
print("All tests passed.")
