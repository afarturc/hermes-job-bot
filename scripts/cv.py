"""Validates CV content against the profile and renders the PDF. Usage: cv.py JOB_NUM FILE.json"""
import base64, html, re, shutil, subprocess, sys, tempfile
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
    if not 2 <= len(projects) <= 4 or len({p.get("id") for p in projects}) != len(projects):
        errors.append("projects: 2 to 4, without repeats.")
    for p in projects:
        if p.get("id") not in base["projects"]:
            errors.append(f'unknown project: {p.get("id")}. Use: {", ".join(base["projects"])}')
            continue
        if len(p.get("bullets") or []) != 2:
            errors.append(f'{p["id"]}: must have exactly 2 bullets.')
        for i, b in enumerate(p.get("bullets") or [], 1):
            sentence(f'{p["id"]} {i}', b, base["projects"][p["id"]]["prefix"])
    if not 6 <= len(d.get("skills") or []) <= 22:
        errors.append("skills: 6 to 22.")
    for s in d.get("skills") or []:
        if s.lower() not in allowed:
            errors.append(f"skill not in the profile: {s}.")
    if errors:
        raise BotError("The CV was not generated:\n- " + "\n- ".join(errors))
    return fs

CSS = """@page{size:A4;margin:12mm 14mm}*{box-sizing:border-box}
body{font:10pt/1.36 CV;color:#111;margin:0}
h1{font-size:20pt;line-height:1.1;margin:0 0 3pt;color:#0a3d62}.contact{font-size:9.5pt;margin-bottom:4pt}
h2{font-size:10.5pt;color:#0a3d62;border-bottom:1px solid #4a90b0;margin:9pt 0 4pt;padding-bottom:1pt}
.l{display:flex;justify-content:space-between;gap:12pt}.l b{font-size:10.5pt}.n{color:#333;font-size:9.5pt}
.e{margin-bottom:5pt;break-inside:avoid}p{margin:0}ul{margin:1pt 0 0;padding-left:13pt}li{margin:0 0 1pt}"""

def fonts():
    """The Hermes image ships no fonts, so they are embedded in the HTML."""
    return "".join("@font-face{font-family:CV;font-weight:%s;src:url(data:font/ttf;base64,%s)}" % (
        weight, base64.b64encode((Path(__file__).parent / "fonts" / f"LiberationSans-{n}.ttf").read_bytes()).decode())
        for weight, n in ((400, "Regular"), (700, "Bold")))

def page(d, base, c):
    e = html.escape
    def entry(title, right, note, bullets=()):
        ul = "<ul>" + "".join(f"<li>{e(b['text'])}</li>" for b in bullets) + "</ul>" if bullets else ""
        return f'<div class="e"><div class="l"><b>{e(title)}</b><span class="n">{e(right)}</span></div><p class="n">{e(note)}</p>{ul}</div>'
    x, names = base["experience"], allowed_skills()
    edu = "".join(entry(i["title"], i["dates"], i["place"]) + (f'<p style="margin:-4pt 0 5pt">{e(i["note"])}</p>' if i.get("note") else "") for i in base["education"])
    proj = "".join(entry(base["projects"][p["id"]]["title"], "", base["projects"][p["id"]]["note"], p["bullets"]) for p in d["projects"])
    contact = "<br>".join(" | ".join(map(e, line)) for line in (
        (c["email"], c["phone"], c["location"]), ("linkedin.com/in/" + c["linkedin"], "github.com/" + c["github"])))
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>{e(c['name'])} CV</title><style>{fonts()}{CSS}</style><body>
<h1>{e(c['name'])}</h1><div class="contact">{contact}</div>
<h2>SUMMARY</h2><p>{e(d['summary']['text'])}</p>
<h2>EDUCATION</h2>{edu}
<h2>PROJECTS</h2>{proj}
<h2>PROFESSIONAL EXPERIENCE</h2>{entry(x['title'], x['dates'], x['place'], d['experience'])}
<h2>SKILLS</h2><p>{e(' | '.join(names[s.lower()] for s in d['skills']))}</p>
<h2>LANGUAGES</h2><p>{e(base['languages'])}</p>
<h2>CERTIFICATES</h2><p>{e(', '.join(base['certificates']))}</p></body></html>"""

def chromium():
    pinned = Path("/etc/hermes/chromium-executable-path")
    if pinned.exists():
        return pinned.read_text().strip()
    for n in ("chromium", "google-chrome", "chromium-browser"):
        if shutil.which(n):
            return shutil.which(n)
    raise BotError("Chromium not found.")

def render_pdf(text, target):
    with tempfile.TemporaryDirectory() as t:
        source, output = Path(t, "cv.html"), Path(t, "cv.pdf")
        source.write_text(text, encoding="utf-8")
        r = subprocess.run([chromium(), "--headless=new", "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage", f"--user-data-dir={t}/p",
                            "--no-pdf-header-footer", f"--print-to-pdf={output}", source.as_uri()], capture_output=True, text=True, timeout=90)
        if not output.exists():
            raise BotError("Chromium did not produce the PDF: " + r.stderr[-400:])
        content = output.read_bytes()
        n = len(re.findall(rb"/Type\s*/Page\b", content))
        if n != 1:
            raise BotError(f"The CV has {n} pages. Shorten the bullets or the summary, or drop a project.")
        target.write_bytes(content)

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
        render_pdf(page(d, base, contact), target)
        db.execute("UPDATE jobs SET cv = ? WHERE id = ?", (str(target), job["id"]))
        if job["status"] == "assessed":
            jobs.set_status(db, job["id"], "cv-generated")
    print(f"PDF: {target}\n\nREVIEW")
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
