# Acervo da Reforma

[![Acervo da Reforma: Does your AI cite the law currently in effect?](guia/assets/banner-en.jpg)](https://inematds.github.io/acervo-reforma/guia/en/)

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

> **Unofficial. Check Brazil's Official Gazette.** This copy is provided for reference and reproduces the text published by official sources. It does not constitute legal or accounting advice.

## What it is

**Does your AI cite the law as it stands today or the version it memorized?** Acervo da Reforma contains the official text of Brazil’s consumption tax reform (IBS and CBS, two Brazilian consumption taxes, and the Selective Tax). The text has been cleaned up, organized into sections, and verified so your AI can search it and cite the right legal provision and article. It’s for anyone who answers client questions, runs a business, or maintains tax software. Repealed provisions are marked, and a program checks the source every day. It’s free and open. The legal texts are in Portuguese, as published. All you need is an AI tool that can read files (Claude Code or Codex) or a chat that accepts attachments.

## 📖 User Guide

Complete guide in plain language: **https://inematds.github.io/acervo-reforma/guia/en/**

- Read the legal texts: [normas/README.md](normas/README.md)
- Build from scratch: [PLAYBOOK.en.md](PLAYBOOK.en.md)

## Getting started without coding

Open Claude Code or Codex in a folder of your own and paste the following:

```text
Read the README and AGENTS.md in the repository at https://github.com/inematds/acervo-reforma. Explain in plain language what the repository contains and what it leaves out. Don't install or change anything before I approve. Once I approve, download the archive into a folder of mine and test the search with the question "advogado tem redução de alíquota do IBS?" (do lawyers get a lower rate of IBS, a Brazilian consumption tax?). The texts are in Portuguese, so search with Portuguese legal terms and answer in English. Then, for every question I ask about tax reform, search the archive before answering and follow the rules in AGENTS.md. Give me a plain-language answer, the legal provision and article number, a direct quote from the text, the date the rule takes effect, and a link to the official source. If you can’t find the answer in the archive, say so. Don’t answer from memory.
```

## What's inside

| Legal instrument | What it does | Format |
|---|---|---|
| [EC 132/2023](normas/ec-132/INDICE.md) | Amends the Constitution and creates IBS and CBS (two Brazilian consumption taxes) and the Selective Tax | amendment text |
| [LC 214/2025](normas/lc-214/INDICE.md) | Establishes the three taxes | compiled by Planalto, with superseded text struck through |
| [LC 227/2026](normas/lc-227/INDICE.md) | Covers the Management Committee, administrative proceedings, and ITCMD; amends LC 214 | statutory text |
| [Decree 12.955/2026](normas/decreto-12955/INDICE.md) | Sets out the CBS regulations | compiled by Planalto, with superseded text struck through |
| [CGIBS Resolution 6/2026](normas/res-cgibs-6/INDICE.md) | Sets out the IBS regulations | **original text**, with a notice in each of the 72 amended articles |
| [CGIBS Resolutions 13](normas/res-cgibs-13/INDICE.md) and [23/2026](normas/res-cgibs-23/INDICE.md) | Amend the IBS regulations | original text |

As of December 17, 2026, the Management Committee had no official version of the IBS regulations incorporating the amendments. The archive therefore leaves the text unconsolidated and flags each affected article with a link to the revised wording.

**Phase 2 (not yet included):** NF-e technical notes, laws from states and state capitals, CTN, Simples Nacional, PIS/Cofins, and other legal acts.

## What we measured

We asked the same 15 questions twice each through the Claude subscription on December 17, 2026. To count as correct, an answer had to give the number specified in the law, and the cited article had to contain that number.

| Model | | Correct answer | Correct article | "I don't know" | Incorrect |
|---|---|---|---|---|---|
| Claude Sonnet 5.5 | without the archive | 22 out of 30 | 22 | 8 | 0 |
| | with the archive | 30 out of 30 | 30 | 0 | 0 |
| Claude Haiku 5.5 | without the archive | 7 out of 30 | 0 | 21 | 2 |
| | with the archive | 29 out of 30 | 27 | 0 | 1 |
| Claude Haiku 4.5 | without the archive | 0 out of 30 | 0 | 30 | 0 |
| | with the archive | 27 out of 30 | 21 | 3 | 0 |

Interpret these results with care. We wrote this small test using short-answer questions, and the prompt instructed the models to say "I don't know" if they would otherwise have to guess. The strongest model already knew the established legal text. Its gaps were in rules introduced in 2026. See [testes/](testes) for the questions, answer key, and all responses.

---

## The process, from start to finish

| # | Step | Command | Who does it |
|---|---|---|---|
| 1 | Select the legal texts and their official URLs | edit `normas.json` | 🧠 session with Nei |
| 2 | Download from the official source and compile the texts | `.venv/bin/python acervo/coletar.py` | ⚙️ script |
| 3 | Compare the texts against the originals using a different parser | `.venv/bin/python acervo/conferir.py` → `TODAS CONFEREM` | ⚙️ script |
| 4 | Test the checker and the approval gate | `.venv/bin/python -m unittest testes/test_acervo.py` → `OK` | ⚙️ script |
| 5 | Check the source daily and publish only approved changes | `.venv/bin/python acervo/atualizar.py --publicar` | ⚙️ timer `acervo-reforma.timer`, 6:40 a.m. |
| 6 | New legal act at the source (exit code 2 from step 5) | add it to `normas.json` and return to step 2 | 🧠 session with Nei |
| 7 | Answer questions by citing the relevant article | `python3 acervo/buscar.py "topic in Portuguese"` | 🤖 your AI, following the rules in `AGENTS.md` |
| 8 | Measure performance with and without the archive | `.venv/bin/python testes/medir.py --modelo <model>` | 🤖 `claude -p` |
| 9 | Update the guide and translations | internal INEMA tools outside this repository (optional for using the archive) | 🧠 session with Nei + 🤖 translator |

## Technical setup

### For searching only

Python 3.10 or later, with no dependencies:

```bash
git clone https://github.com/inematds/acervo-reforma.git
cd acervo-reforma
python3 acervo/buscar.py "split payment"
python3 acervo/buscar.py --artigo 47 --norma res-cgibs-6     # shows the original and revised wording
python3 acervo/buscar.py --artigo 149 --norma lc-214 --com-anterior
```

### For collecting and verifying

You’ll also need `pdftotext` (from the `poppler-utils` package). Tested on Linux (ARM64) with Python 3.12.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python acervo/coletar.py       # ~2 min. The PDF for IBS, a Brazilian tax, takes the longest
.venv/bin/python acervo/conferir.py
.venv/bin/python -m unittest testes/test_acervo.py
```

The collector identifies itself generically, waits 1 second between requests, and stops if the site rejects a request. It respects access blocks.

### What the verifier checks and where those checks stop

- **Text:** The same letters appear in the same order (spaces are ignored). In the PDF, hyphens are counted separately because `pdftotext` removes them at the end of lines. Annexes are compared by letter count and item numbering.
- **Articles:** All articles from 1 through the last appear exactly once and in order, including articles with letter suffixes (341-F).
- **Strikethrough:** The markings match the struck-through text in the original exactly.
- **Tables:** The table count matches (on Planalto pages).
- **It does not verify** that the source itself is correct or when each rule takes effect.

### Daily update (timer)

```bash
mkdir -p ~/.config/systemd/user
cp systemd/acervo-reforma.* ~/.config/systemd/user/
systemctl --user daemon-reload && systemctl --user enable --now acervo-reforma.timer
journalctl --user -u acervo-reforma -n 40      # view the last run
systemctl --user disable --now acervo-reforma.timer   # stop
```

The service expects the folder at `~/projetos/acervo-reforma`. If it’s elsewhere, change the path in the `.service` file. Exit code 0 means nothing changed or a change was accepted. Exit code 1 means verification failed or the source was unavailable, so no files were replaced. It can also mean `PUSH FALHOU` when a change was committed locally and is still waiting to be pushed. Exit code 2 means the source published a legal instrument the archive doesn’t have yet.

### Files

| File | Purpose |
|---|---|
| `normas.json` | Legal instruments, official URLs, and the monitored page |
| `acervo/coletar.py` · `conferir.py` · `atualizar.py` · `buscar.py` | Download and assemble · compare · run daily updates · search |
| `normas/` | Texts, an index for each legal instrument, and `manifesto.json` (date and hash for each source) |
| `AGENTS.md` (= `CLAUDE.md`) | Rules the AI follows when answering |
| `testes/` | Automated tests, 15 questions with an answer key, and the measured results |

## License

Code: MIT. The text of laws and official acts is not subject to copyright (Law 9.610/1998, art. 8º, IV).
