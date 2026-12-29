"""Validates CV content against the profile and renders the PDF. Usage: cv.py JOB_NUM FILE.json"""
import os, re, shutil, subprocess, sys, tempfile
from contextlib import closing
from pathlib import Path
import jobs
from common import DATA, PROFILE, BotError, allowed_skills, facts, read_json

NUM = re.compile(r"\d+(?:[.,]\d+)*")

def numbers(t):
    return {n.replace(",", "") for n in NUM.findall(t)}

def slug(t):
    return re.sub(r"[^A-Za-z0-9]+", "_", t).strip("_")

def validate(d, base):
    errors, fs, allowed = [], facts(), allowed_skills()

    def sentence(where, item, prefix=None):
        if not isinstance(item, dict) or not str(item.get("text", "")).strip() or not item.get("facts"):
            errors.append(f'{where}: needs "text" and "facts".')
            return
        t, source = item["text"], ""
        for f in item["facts"]:
            if f not in fs:
                errors.append(f"{where}: fact {f} does not exist.")
            elif fs[f]["status"] != "ok":
                errors.append(f"{where}: fact {f} is not confirmed.")
            elif prefix and not re.fullmatch(rf"({prefix}|R)\d+", f):
                errors.append(f"{where}: fact {f} belongs to another section.")
            else:
                source += " " + fs[f]["text"]
        without_skills = t
        for name in allowed:  # the 10 in "OWASP Top 10" is not a metric
            without_skills = re.sub(rf"(?<!\w){re.escape(name)}(?!\w)", "", without_skills, flags=re.I)
        extra = numbers(without_skills) - numbers(source)
        if extra:
            errors.append(f"{where}: numbers missing from the cited facts: {', '.join(sorted(extra))}.")
        if re.search("[\u2012-\u2015\U0001F000-\U0001FAFF\u2600-\u27BF]", t):
            errors.append(f"{where}: no dashes or emoji.")
        for p in base["forbidden_terms"]:
            if re.search(rf"\b{re.escape(p)}\b", t, re.I):
                errors.append(f'{where}: forbidden term "{p}".')

    sentence("summary", d.get("summary"))
    exp = d.get("experience") or []
    if not 2 <= len(exp) <= 4:
        errors.append("experience: 2 to 4 bullets.")
    for i, b in enumerate(exp, 1):
        sentence(f"experience {i}", b, base["experience"]["prefix"])
    projects = d.get("projects") or []
    if len(projects) != 2 or len({p.get("id") for p in projects}) != 2:
        errors.append("projects: exactly 2, without repeats.")
    for p in projects:
        if p.get("id") not in base["projects"]:
            errors.append(f'unknown project: {p.get("id")}. Use: {", ".join(base["projects"])}')
            continue
        if not 3 <= len(p.get("bullets") or []) <= 4:
            errors.append(f'{p["id"]}: must have 3 or 4 bullets.')
        for i, b in enumerate(p.get("bullets") or [], 1):
            sentence(f'{p["id"]} {i}', b, base["projects"][p["id"]]["prefix"])
    if not 6 <= len(d.get("skills") or []) <= 14:
        errors.append("skills: 6 to 14.")
    for s in d.get("skills") or []:
        if s.lower() not in allowed:
            errors.append(f"skill not in the profile: {s}.")
    if errors:
        raise BotError("The CV was not generated:\n- " + "\n- ".join(errors))
    return fs

TEMPLATE = Path(__file__).parent / "template"
SPECIAL = {"\\": r"\textbackslash{}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}", "<": r"\textless{}", ">": r"\textgreater{}",
             **{c: "\\" + c for c in "&%$#_{}"}}

def tex(t):
    """Plain text for LaTeX. Nothing the model writes can be read as a command."""
    t = "".join(SPECIAL.get(c, c) for c in " ".join(str(t).split()))
    return re.sub(r"([-`',])(?=\1)", r"\1{}", t)

def linked(name, url=None):
    """Plain text, with a link if there is an address."""
    if not url:
        return tex(name)
    if not re.fullmatch(r"https://[\w.-]+(?:/[\w./?=&%#+-]*)?", url, re.A):
        raise BotError(f"Invalid link in {name}: {url}")
    return "\\cvlink{%s}{%s}" % (re.sub(r"([%#&_])", r"\\\1", url), tex(name))

def certificate(c):
    """A certificate is a name, or {"name", "url"} to show a link."""
    return linked(c) if isinstance(c, str) else linked(c["name"], c["url"])

def entry(title, sub, dates, bullets=(), note="", url=None):
    s = f"\\cvitem{{{linked(title, url)}}}{{{tex(sub)}}}{{{tex(dates)}}}\n"
    if bullets:
        s += "\\begin{itemize}\n" + "".join(f"  \\item{{}}{tex(b['text'])}\n" for b in bullets) + "\\end{itemize}\n"
    return s + (tex(note) + "\\par\\vspace{3pt}\n" if note else "")

def document(d, base, c):
    x, names = base["experience"], allowed_skills()
    chosen = {p["id"] for p in d["projects"]}
    join = "\n\\entrygap\n\n".join
    values = {
        "NAME": tex(c["name"]), "LOCATION": tex(c["location"]), "EMAIL": tex(c["email"]), "PHONE": tex(c["phone"]),
        "LINKEDIN": tex(c["linkedin"]), "GITHUB": tex(c["github"]), "SUMMARY": tex(d["summary"]["text"]),
        "EXPERIENCE": entry(x["title"], x["place"], x["dates"], d["experience"]),
        "PROJECTS": join(entry(base["projects"][p["id"]]["title"], base["projects"][p["id"]]["note"], "", p["bullets"], url=base["projects"][p["id"]].get("url")) for p in d["projects"]),
        "SKILLS": "\\skillsep\n".join("\\mbox{%s}" % tex(names[s.lower()]) for s in d["skills"]),
        "EDUCATION": join(entry(i["title"], i["place"], i["dates"], note="" if i.get("note_in_project") in chosen else i.get("note", "")) for i in base["education"]),
        "CERTIFICATES": ", ".join(map(certificate, base["certificates"])), "LANGUAGES": tex(base["languages"])}
    template = (TEMPLATE / "cv.tex").read_text(encoding="utf-8")
    code = "\n".join(l for l in template.splitlines() if not l.lstrip().startswith("%"))
    found = re.findall(r"<<([A-Z]+)>>", code)
    if set(found) != set(values):
        raise BotError("The template has missing or unknown placeholders: " + ", ".join(sorted(set(found) ^ set(values))))
    return re.sub(r"<<([A-Z]+)>>", lambda m: values[m[1]], code)

def render_pdf(text, target):
    """Compiles with pdflatex, without shell access or files outside the temporary folder and LaTeX."""
    if not shutil.which("pdflatex"):
        raise BotError("LaTeX is missing. Run ./install.sh to build the bot image.")
    with tempfile.TemporaryDirectory() as t:
        shutil.copy(TEMPLATE / "altacv.cls", t)
        Path(t, "cv.tex").write_text(text, encoding="utf-8")
        env = {"PATH": os.environ.get("PATH", ""), "HOME": t, "TEXMFVAR": t + "/var", "openin_any": "p", "openout_any": "p"}
        try:
            subprocess.run(["pdflatex", "-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error", "cv.tex"],
                           cwd=t, env=env, capture_output=True, timeout=90)
        except subprocess.TimeoutExpired:
            raise BotError("LaTeX took too long.")
        log = Path(t, "cv.log").read_text(encoding="utf-8", errors="replace") if Path(t, "cv.log").exists() else ""
        pages = re.search(r"Output written on cv\.pdf \((\d+) page", log)
        if not pages:
            error = re.search(r"^! .*(?:\n.*){0,3}", log, re.M)
            raise BotError("LaTeX did not produce the PDF: " + (error[0] if error else log[-400:]))
        if pages[1] != "1":
            raise BotError(f"The CV has {pages[1]} pages. Shorten the bullets or the summary, or use 3 bullets per project.")
        target.write_bytes(Path(t, "cv.pdf").read_bytes())
        target.with_suffix(".tex").write_text(text, encoding="utf-8")

def main(a):
    if len(a) != 2:
        raise BotError(__doc__)
    d, base, contact = read_json(a[1]), read_json(PROFILE / "cv_base.json"), read_json(PROFILE / "contact.json")
    fs = validate(d, base)
    with closing(jobs.connect()) as db, db:
        job = jobs.get(db, a[0])
        folder = DATA / "cvs"
        folder.mkdir(parents=True, exist_ok=True)
        name = f"{slug(contact['name']) or 'Candidate'}_CV_{slug(job['company']) or 'Job'}_{job['id']}"
        k = 1
        while (folder / f"{name}_v{k}.pdf").exists():
            k += 1
        target = folder / f"{name}_v{k}.pdf"
        render_pdf(document(d, base, contact), target)
        db.execute("UPDATE jobs SET cv = ? WHERE id = ?", (str(target), job["id"]))
        if job["status"] == "assessed":
            jobs.set_status(db, job["id"], "cv-generated")
    print(f"PDF: {target}\nLaTeX: {target.with_suffix('.tex')}\n\nREVIEW")
    items = [("Summary", d["summary"])] + [("Experience", b) for b in d["experience"]] + [(p["id"], b) for p in d["projects"] for b in p["bullets"]]
    for where, b in items:
        print(f'\n[{where}] {b["text"]}')
        for f in b["facts"]:
            print(f'  {f}: {fs[f]["text"]}')

if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except BotError as e:
        sys.exit(f"ERROR: {e}")
