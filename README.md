# Hermes job bot

A personal Discord bot that assesses job ads against your real experience and writes tailored one-page CVs. It runs on [Hermes Agent](https://github.com/NousResearch/hermes-agent) in Docker.

Paste a job link in a channel. The bot opens a thread, tells you whether the job makes sense, generates the CV when you ask for it, and tracks the application.

## How it works

1. You write your experience in `profile/profile.md` as a table of facts, each with an ID.
2. The model reads the ad, compares it with those facts and recommends Apply, Maybe or No.
3. For a CV, the model writes only the text, and every sentence must cite fact IDs.
4. `scripts/cv.py` validates that text, adds your fixed details and contacts, and compiles the PDF with LaTeX.

The script refuses to create the PDF if it finds:

- a fact that does not exist, is not confirmed or belongs to another section
- a number that is not in the cited facts
- a skill that is not in your profile, or a term you have forbidden
- a project without exactly 2 bullets
- more than one page

It cannot detect exaggerated wording. The bot shows each bullet next to its source facts, so **read that review before you send a CV**.

## Requirements

- Linux with Docker and Docker Compose, usable without sudo
- About 7 GB of disk space for the image (Hermes plus LaTeX)
- A Discord account and an API key from an AI provider that Hermes supports

## Setup

### 1. Create the Discord bot

1. Create a private server with a text channel for jobs.
2. Create an application at https://discord.com/developers/applications and open **Bot**.
3. Enable **Message Content Intent** and **Server Members Intent**.
4. Press **Reset Token** and copy the token. Do not share it or paste it in a chat.
5. In **OAuth2**, use the URL generator with the scopes `bot` and `applications.commands`. Permissions: view channels, send messages, create public threads, send messages in threads, attach files, embed links, read message history and add reactions. Open the generated link and invite the bot.
6. In Discord, enable **Developer Mode** under Settings, Advanced. Right-click to copy your user ID and the channel ID.

### 2. Write your profile

```
./install.sh
```

The first run creates `profile/` from a fictional example and stops. Edit its three files:

| File | Contents |
|---|---|
| `profile.md` | Your facts, skills and job preferences |
| `cv_base.json` | Education, job title, project titles and other fixed CV details |
| `contact.json` | Name and contact details |

### 3. Install

Run `./install.sh` again. It asks for the token, the two IDs and the AI provider. You can run it again later without losing data.

Use an API key created only for this bot, with a spending limit.

## Usage

- Paste a job link, or the text of the ad, in the channel. One per message.
- In the thread: "generate the CV", "I applied", "I have an interview on the 12th".
- "list my applications" shows everything.

## Approving what the bot learns

The bot can propose changes to its own skills after a conversation. Nothing changes until you approve it.

Run `/proposals` in Discord. The bot explains each change in plain language and shows buttons to approve, reject or choose one by one. **Show exact text** displays what is removed and added, without going through the model. The explanation uses one model call per proposal.

The bot does not notify you about proposals it creates on its own, so run the command from time to time. To undo a change:

```
docker exec -u hermes hermes-job-bot hermes curator ledger
docker exec -u hermes hermes-job-bot hermes curator rollback <id>
```

Approved changes edit the files in `skills/`, so they also show up in `git diff`.

## Changing the CV design

Edit `scripts/template/cv.tex`. You can change colours, sizes, headings and the section order, as long as you keep every `<<PLACEHOLDER>>`. The template uses the AltaCV class.

Each PDF is saved in `data/cvs/` with its `.tex` source. To adjust one by hand, compile that file next to `scripts/template/altacv.cls`.

## Commands

```
docker compose logs -f            see what it is doing
docker compose down               stop
docker compose up -d              start
docker compose restart            reload after changing a skill
./install.sh                      update Hermes and rebuild the image
python3 tests/test_scripts.py     test the scripts (needs pdflatex and the template packages)
```

To test `/proposals`, which needs Hermes:

```
docker run --rm -i --network none --user hermes --entrypoint python3 -w /opt/hermes \
  -v "$PWD/plugins:/plugins:ro" nousresearch/hermes-agent:latest - < tests/test_proposals.py
```

To change the model, stop the bot first. Otherwise the model wizard and the bot compete for the same data folder:

```
docker compose down
docker compose run --rm hermes model
docker compose up -d
```

## Troubleshooting

- **The container is up but the bot is offline:** look for `Temporary failure in name resolution` in `hermes-data/logs/gateway.log`. The bot uses the Cloudflare and Quad9 DNS servers set in `docker-compose.yml`. If your network blocks external DNS, replace them with your own and run `docker compose up -d`.
- **The bot does not answer:** it only works while the computer is on, awake and online.

## Folders

| Folder | Contents | Can the bot change it? | In Git? |
|---|---|---|---|
| `profile.example/` | Fictional candidate | Not mounted | Yes |
| `profile/` | Your facts and contacts | No | No |
| `skills/` | Bot instructions | With your approval | Yes |
| `plugins/` | The `/proposals` command | No | Yes |
| `scripts/` | Tracker, validation and PDF | No | Yes |
| `data/` | Database, answers and CVs | Yes | No |
| `hermes-data/` | Hermes configuration, keys and memory | Yes | No |

## Security and privacy

- The container only sees the folders listed in `docker-compose.yml`, and publishes no ports.
- The bot does not apply to jobs or contact anyone.
- It reads third-party pages and has access to the AI key and the Discord token. The skills tell it to ignore instructions in job ads, but that is not a technical barrier. If something looks wrong, run `docker compose down` and replace both credentials.
- Approval covers the Hermes skill tool. `skills/` is writable, so a terminal command could also change it. Reject any command that touches `/jobbot/skills`.
- The skills tell the model not to read `contact.json`. This is also an instruction, not a block.
- Your profile and the job ads are sent to the AI provider you choose.
- If you fork this repository, check `git status` before you commit. Your profile, data and keys are in `.gitignore`.

## Third-party files

`scripts/template/altacv.cls` is [AltaCV](https://github.com/liantze/AltaCV) by LianTze Lim, under the LaTeX Project Public License 1.3 or later.
