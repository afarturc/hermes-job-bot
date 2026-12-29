---
name: applications
description: Shows and updates the status of the candidate's applications. Use when they say they applied, have an interview or were rejected, or ask for the list.
---

# Applications

- List: `python3 /jobbot/scripts/jobs.py list`, or `list applied` for a single status
- Show one: `python3 /jobbot/scripts/jobs.py show N`
- Change the status: `python3 /jobbot/scripts/jobs.py status N STATUS`

Statuses: `assessed`, `cv-generated`, `applied`, `interview`, `offer`, `rejected`, `dropped`.

In a thread, assume the job of that thread. If you do not know which one it is, run `list` and ask. Only change the status when the candidate says it happened. Reply in one sentence.
