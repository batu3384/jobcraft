---
framework_version: 1.4.0
---

# Agent Guidelines: Jobcraft

This workspace manages job search, portal CLIs, CVs, cover letters, and interview preparation.

**Architecture:** [`docs/architecture.md`](docs/architecture.md) — layer model, JobPosting schema, state CLI.

## Bootstrap

```bash
./install.sh              # full: portals + PDF + LaTeX
./install.sh --minimal    # scrape/rank only
source scripts/jobcraft-env.sh
```

**State CLI:** `./scripts/jc-state seen …` · `./scripts/jc-state tracker …` — never hand-edit `seen_jobs.json` or `job_search_tracker.csv`.

**Yenibiriş cookie:** `./scripts/setup-portal-auth.sh` — see [`docs/portal-authentication.md`](docs/portal-authentication.md). Never ask the user to paste cookies in chat.

**Portal health:** `./scripts/doctor.sh`

## Documentation languages

- English: `README.md`, this file, `CONTRIBUTING.md`, `docs/architecture.md`
- Turkish: `SETUP.md`, `PROJE.md`, `docs/portal-authentication.md`, `docs/tr-*.md`

## Workspace layout

| Path | Purpose |
|------|---------|
| `.jobcraft/commands/` | Workflow specs (`setup`, `scrape`, `apply`, …) — **SSOT** |
| `.jobcraft/skills/` | Long-running skills (job-scraper, application assistant, upskill) |
| `.cursor/commands/` | Cursor slash commands (thin pointers to `.jobcraft/`) |
| `.cursor/rules/jobcraft.mdc` | Cursor routing only — no duplicated workflow logic |
| `.agents/skills/` | Portal search CLIs + `_lib/` (JobPosting, resilient-fetch) |
| `scripts/jc-state` | Atomic state read/write |
| `schemas/` | JSON Schema for postings and state |
| `profile.local.md` | Personal profile override (gitignored) |

## Profile source of truth

1. `profile.local.md` if it exists (real name, contact, experience)
2. Else `PROFILE.md` and `.jobcraft/skills/job-application-assistant/01-*.md` (templates until `/setup`)

Do not duplicate workflow logic across runtimes — extend `.jobcraft/commands/` or `.jobcraft/skills/` only.

## Cursor (primary runtime)

1. Open this folder in Cursor
2. Agent chat → `/` lists commands from `.cursor/commands/`
3. Each command reads the matching file under `.jobcraft/`

## Other AI agents

Portal search: run CLIs under `.agents/skills/*/cli/` (see each `SKILL.md`). Full workflows: read `.jobcraft/commands/*.md` or `.jobcraft/skills/*/SKILL.md`. Use `scripts/jc-state` for persistence.
