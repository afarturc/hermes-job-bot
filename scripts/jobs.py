"""Job tracker in SQLite.
  jobs.py save FILE.json            adds the job and prints its number
  jobs.py status NUM STATUS [note]  changes the status
  jobs.py list [STATUS]
  jobs.py show NUM                  prints everything, including the ad"""
import json, sqlite3, sys
from contextlib import closing
from datetime import datetime
from common import DATA, BotError, read_json

STATUSES = ["assessed", "cv-generated", "applied", "interview", "offer", "rejected", "dropped"]
FIELDS = ["role", "company", "url", "location", "work_model", "seniority", "salary", "deadline", "recommendation", "assessment", "ad"]
RECOMMENDATIONS = ["Apply", "Maybe", "No"]

def connect():
    DATA.mkdir(exist_ok=True)
    db = sqlite3.connect(DATA / "jobs.db")
    db.row_factory = sqlite3.Row
    db.executescript(f"""
      CREATE TABLE IF NOT EXISTS jobs (id INTEGER PRIMARY KEY, {', '.join(c + ' TEXT' for c in FIELDS)},
        status TEXT NOT NULL DEFAULT 'assessed', cv TEXT, created TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS history (job INTEGER NOT NULL REFERENCES jobs(id), at TEXT NOT NULL, status TEXT NOT NULL, note TEXT);""")
    return db

def now():
    return datetime.now().isoformat(timespec="minutes")

def get(db, num):
    job = db.execute("SELECT * FROM jobs WHERE id = ?", (num,)).fetchone()
    if not job:
        raise BotError(f"There is no job {num}.")
    return job

def set_status(db, num, status, note=None):
    if status not in STATUSES:
        raise BotError(f"Invalid status. Use: {', '.join(STATUSES)}")
    get(db, num)
    db.execute("UPDATE jobs SET status = ? WHERE id = ?", (status, num))
    db.execute("INSERT INTO history VALUES (?, ?, ?, ?)", (num, now(), status, note))

def save(db, d):
    for c in ("role", "company", "ad", "recommendation"):
        if not str(d.get(c) or "").strip():
            raise BotError(f'Missing "{c}".')
    if d["recommendation"] not in RECOMMENDATIONS:
        raise BotError(f"recommendation must be one of: {', '.join(RECOMMENDATIONS)}")
    same = db.execute("SELECT id, status FROM jobs WHERE (url <> '' AND url = ?) OR (lower(role) = lower(?) AND lower(company) = lower(?))",
                      (d.get("url") or "", d["role"], d["company"])).fetchone()
    if same:
        raise BotError(f'Already saved as job {same["id"]}, status {same["status"]}.')
    values = [v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) for v in (d.get(c) or "" for c in FIELDS)]
    num = db.execute(f"INSERT INTO jobs ({', '.join(FIELDS)}, created) VALUES ({', '.join('?' * (len(FIELDS) + 1))})", values + [now()]).lastrowid
    db.execute("INSERT INTO history VALUES (?, ?, 'assessed', NULL)", (num, now()))
    return num

def main(a):
    with closing(connect()) as db, db:
        if len(a) == 2 and a[0] == "save":
            print(f"Job {save(db, read_json(a[1]))} saved.")
        elif len(a) >= 3 and a[0] == "status":
            set_status(db, a[1], a[2], " ".join(a[3:]) or None)
            print(f"Job {a[1]}: {a[2]}.")
        elif a[:1] == ["list"] and len(a) <= 2:
            if a[1:] and a[1] not in STATUSES:
                raise BotError(f"Invalid status. Use: {', '.join(STATUSES)}")
            rows = db.execute("SELECT * FROM jobs WHERE ? IS NULL OR status = ? ORDER BY id DESC", (a[1] if a[1:] else None,) * 2).fetchall()
            for j in rows:
                print(f'{j["id"]}. {j["role"]}, {j["company"]} | {j["status"]} | {j["recommendation"]} | {j["created"][:10]}')
            if not rows:
                print("No jobs.")
        elif len(a) == 2 and a[0] == "show":
            job = get(db, a[1])
            for c in job.keys():
                print(f"{c}: {job[c] or 'not stated'}")
            for h in db.execute("SELECT * FROM history WHERE job = ? ORDER BY rowid", (a[1],)):
                print(f'history: {h["at"]} {h["status"]} {h["note"] or ""}'.rstrip())
        else:
            raise BotError(__doc__)

if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except BotError as e:
        sys.exit(f"ERROR: {e}")
