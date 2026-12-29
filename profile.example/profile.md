# Profile: Alex Example

This candidate is fictional. Replace everything here with your own facts.

This file is the single source of truth for assessing jobs and generating CVs.

## How to use this file

- Only facts with status `ok` can go in a CV or count as experience.
- Facts with status `confirm` are not used until the candidate validates them.
- If a job asks for something that is not here, ask. Never assume.
- For group work, `ok` means the project did it. It does not prove who did each part.
- Contact details live in `contact.json`, and only the CV script reads them.
- Each fact is one table row with four columns. IDs are capital letters followed by a number.
- The letters must match the `prefix` of that section in `cv_base.json`.

## What I am looking for

- Goal: move from general web development to application security.
- First choice: Application Security.
- Also interested in: DevSecOps, backend roles with security ownership.
- Location: Example City.
- Work model (remote, hybrid, on-site): TO FILL IN
- Other accepted cities or countries: TO FILL IN
- Accepted seniority (internship, junior, mid): TO FILL IN
- Minimum salary: TO FILL IN
- Deal-breakers: TO FILL IN

## CV rules

- One page.
- Only 2 projects, well explained: a plain title and 3 or 4 bullets each, covering the problem, what was done and the result.
- Skills go in a single list of 14 at most, without categories: concepts first, then a few essential tools and languages. Niche tools go only in the bullets, unless the ad asks for them.
- Adapt the summary and the choice of projects to the job, not the whole CV.
- Everything must be defensible in an interview.

Projects to highlight by type of job:

| Job type | First | Supporting | Avoid |
|---|---|---|---|
| AppSec | scanner | monitoring | |
| DevSecOps, SOC | monitoring | scanner | marketplace |
| Backend | marketplace | monitoring | |

## Experience

### Example Company, Software Engineer (09/2023 to present)

| ID | Fact | Source | Status |
|---|---|---|---|
| EXP1 | Built and maintained web applications in Python and React, including authentication | CV | ok |
| EXP2 | Reviewed dependency and static analysis findings in the CI pipeline and fixed issues before release | CV | ok |
| EXP3 | Debugged deployed services on Linux with Docker | CV | ok |

## Education and certifications

| ID | Fact | Source | Status |
|---|---|---|---|
| EDU1 | MSc in Computer Science, Example University, 2023 to 2025 | CV | ok |
| EDU2 | BSc in Computer Science, Example University, 2020 to 2023 | CV | ok |
| CERT1 | Example Cloud Practitioner | CV | ok |

## Projects

### Web security testing (2 people, 2025)

Individual contribution: TO FILL IN

| ID | Fact | Source | Status |
|---|---|---|---|
| SCAN1 | Tested access control on a demo web application with admin and low-privilege accounts, using Burp Suite | Report | ok |
| SCAN2 | Python crawler that logs in as 3 user roles and maps 250 unique endpoints | Report | ok |
| SCAN3 | Found a stored XSS in the comment form and wrote a proof of concept | Report | ok |

Limits to respect:

- The target was a deliberately vulnerable demo application. Do not write that a real product was affected.

### Log monitoring pipeline (3 people, 2024)

Individual contribution: TO FILL IN

| ID | Fact | Source | Status |
|---|---|---|---|
| MON1 | Pipeline that collects Linux logs and raises alerts on suspicious logins | Report | ok |
| MON2 | Alerts delivered in under 30 seconds in a test with 5 virtual machines | Report | ok |
| MON4 | Rules for repeated failed logins and for logins outside working hours | Report | ok |
| MON3 | Reduced false positives by 40% | Old CV | confirm |

### Second-hand marketplace (personal, 2024)

| ID | Fact | Source | Status |
|---|---|---|---|
| MKT1 | Marketplace with listings, search and messaging, built with Django and PostgreSQL | Repository | ok |
| MKT3 | Role-based permissions for buyers, sellers and moderators | Repository | ok |
| MKT2 | Automated tests and deployment with GitHub Actions and Docker | Repository | ok |

## Skills

The scripts read every line that starts with `- Allowed:`.

- Allowed: Web Application Security Testing, Access Control Testing, Secure Development, Log Monitoring, CI/CD, Python, JavaScript, React, Django, SQL, PostgreSQL, Bash, Linux, Docker, GitHub Actions, Burp Suite, OWASP Top 10
- Unconfirmed, do not use: Kubernetes
- No experience: Terraform

## Languages

- English: native
- Spanish: fluent

## Answers given to the bot

Answers are stored in `data/answers.json`, with IDs R1, R2 and so on. Only you edit this file.
