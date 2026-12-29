"""Script tests, run in a temporary folder. Usage: python3 tests/test_scripts.py"""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

SOURCE = Path(__file__).resolve().parent.parent
T = Path(tempfile.mkdtemp())
shutil.copytree(SOURCE / "profile.example", T / "profile")
(T / "data").mkdir()

def run(script, *args, fails=None):
    r = subprocess.run([sys.executable, str(SOURCE / "scripts" / script), *map(str, args)], capture_output=True, text=True, env={**os.environ, "JOBBOT_ROOT": str(T)})
    assert (r.returncode != 0) == bool(fails), (script, args, r.stdout, r.stderr)
    assert not fails or fails in r.stderr, (fails, r.stderr)
    return r.stdout

def file(d):
    p = T / "data" / "x.json"
    p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    return p

JOB = {"role": "Application Security Engineer", "company": "Example, Ltd", "url": "https://example.com/1", "recommendation": "Apply",
       "ad": "text '; DROP TABLE jobs; -- $(id)"}
CV = {
  "summary": {"text": "Software engineer who builds and maintains web applications, now moving into application security. MSc in Computer Science.", "facts": ["EXP1", "EDU1"]},
  "experience": [
    {"text": "Built and maintained web applications in Python and React, including authentication.", "facts": ["EXP1"]},
    {"text": "Reviewed static analysis and dependency findings in CI and fixed issues before release.", "facts": ["EXP2"]},
    {"text": "Debugged deployed services on Linux with Docker.", "facts": ["EXP3"]}],
  "projects": [
    {"id": "scanner", "bullets": [
      {"text": "Tested access control on a demo web application with admin and low-privilege accounts, using Burp Suite.", "facts": ["SCAN1"]},
      {"text": "Wrote a Python crawler that logs in as 3 user roles and maps 250 unique endpoints.", "facts": ["SCAN2"]},
      {"text": "Found a stored XSS in the comment form and wrote a proof of concept.", "facts": ["SCAN3"]}]},
    {"id": "monitoring", "bullets": [
      {"text": "Built a pipeline that collects Linux logs and raises alerts on suspicious logins.", "facts": ["MON1"]},
      {"text": "Delivered alerts in under 30 seconds in a test with 5 virtual machines.", "facts": ["MON2"]},
      {"text": "Wrote rules for repeated failed logins and for logins outside working hours.", "facts": ["MON4"]}]}],
  "skills": ["Web Application Security Testing", "Access Control Testing", "Secure Development", "Log Monitoring", "OWASP Top 10", "Burp Suite", "Python", "React", "SQL", "Linux", "Docker"]}

def cv(change):
    d = json.loads(json.dumps(CV)); change(d); return file(d)

assert "Job 1" in run("jobs.py", "save", file(JOB))
run("jobs.py", "save", file(JOB), fails="Already saved as job 1")
run("jobs.py", "save", file({**JOB, "ad": ""}), fails='Missing "ad"')
assert "DROP TABLE" in run("jobs.py", "show", 1)

b = lambda d: d["projects"][0]["bullets"][0]
for change, error in [
  (lambda d: b(d).update(text="Found 12 flaws."), "numbers missing"),
  (lambda d: b(d).update(facts=["SCAN99"]), "does not exist"),
  (lambda d: d["summary"].update(facts=["MON3"]), "not confirmed"),
  (lambda d: b(d).update(facts=["MON1"]), "another section"),
  (lambda d: b(d).update(text="Tested the SecretClient platform."), "forbidden term"),
  (lambda d: b(d).update(text="Tested access \u2014 found issues."), "no dashes"),
  (lambda d: d["projects"][0]["bullets"].pop(), "3 or 4 bullets"),
  (lambda d: d["projects"].pop(), "exactly 2"),
  (lambda d: d["skills"].extend(["Bash", "Django", "CI/CD", "JavaScript"]), "6 to 14"),
  (lambda d: d["skills"].append("Kubernetes"), "not in the profile"),
  (lambda d: d["summary"].update(text="Security engineer. " * 400), "pages"),
]:
    run("cv.py", 1, cv(change), fails=error)
assert not list((T / "data").glob("cvs/*.pdf"))

run("answers.py", "add", file({"text": "Ran Kubernetes in a home lab", "skill": "Kubernetes"}))
out = run("cv.py", 1, cv(lambda d: d["skills"].append("Kubernetes")))
assert "REVIEW" in out and "SCAN2:" in out and "Alex_Example_CV_Example_Ltd_1_v1.pdf" in out
assert "cv-generated" in run("jobs.py", "list")
assert "_v2.pdf" in run("cv.py", 1, file(CV))
# Special characters and LaTeX commands come out as text and are never executed.
dirty = r"Tested 100% of A&B_C #1 {x} $y ~ ^ \input{/etc/passwd} \write18{id} <<NAME>> -- [z]"
run("answers.py", "add", file({"text": "Tested 100% of 1 app and 18 others"}))
out = run("cv.py", 1, cv(lambda d: d["summary"].update(text=dirty, facts=["R2"])))
source = Path(out.split("LaTeX: ")[1].splitlines()[0]).read_text()
assert r"\textbackslash{}input\{/etc/passwd\}" in source and r"\textless{}\textless{}NAME" in source and r"100\%" in source
# Links come from cv_base.json, and an education note is left out when its project is in the CV.
base_file = T / "profile" / "cv_base.json"
base = json.loads(base_file.read_text())
base["education"][0]["note_in_project"] = "marketplace"
base_file.write_text(json.dumps(base))
market = {"id": "marketplace", "bullets": [{"text": "Built a marketplace with Django.", "facts": ["MKT1"]}, {"text": "Automated the tests.", "facts": ["MKT2"]}, {"text": "Added role-based permissions.", "facts": ["MKT3"]}]}
source_of = lambda out: Path(out.split("LaTeX: ")[1].splitlines()[0]).read_text()
with_it = source_of(run("cv.py", 1, cv(lambda d: d["projects"].__setitem__(1, market))))
without = source_of(run("cv.py", 1, file(CV)))
assert "example.com/marketplace" in with_it and "Thesis:" not in with_it and "example.com/certificate" in with_it
assert "example.com/marketplace" not in without and "Thesis:" in without
base["certificates"] = [{"name": "Bad", "url": "javascript:alert(1)"}]
base_file.write_text(json.dumps(base))
run("cv.py", 1, file(CV), fails="Invalid link")
run("jobs.py", "status", 1, "applied")
run("jobs.py", "status", 1, "invented", fails="Invalid status")
run("jobs.py", "status", 9, "applied", fails="There is no job")
assert "applied" in run("jobs.py", "list", "applied")
print("All tests passed. PDFs in", T / "data" / "cvs")
