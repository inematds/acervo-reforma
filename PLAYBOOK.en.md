# Playbook: Build Acervo da Reforma from Scratch

> **Unofficial. Check Brazil's Official Gazette.** This guide shows how to create a copy for reading. It does not constitute legal or accounting advice.

## 1. What you'll build

A folder containing the official text of Brazil's tax reform, split into files and verified, that your AI searches before answering. You'll end up with 7 legal acts across 120 files, a search tool for finding provisions by topic or article, a checker that rejects inaccurate copies, and a daily job that checks the source again.

```mermaid
flowchart LR
  A[normas.json<br>official URLs] --> B[coletar.py<br>downloads and assembles]
  B --> C{conferir.py<br>matches the original?}
  C -- yes --> D[normas/<br>published in git]
  C -- no --> E[keeps the previous copy]
  D --> F[buscar.py + AGENTS.md<br>the AI cites the article]
  G[daily timer<br>atualizar.py] --> B
```

## 2. Before you start

| What you need | What it's for | Cost (December 17, 2026) |
|---|---|---|
| Linux with Python 3.12 and git | running the programs | free |
| `pdftotext` (`poppler-utils` package) | a second tool for reading PDFs | free |
| Claude Code or Codex | building the archive and asking questions afterward | the subscription you already have |
| About 50 MB of free space, excluding libraries | source files and extracted text | — |

On Ubuntu, install anything you're missing with `sudo apt install git poppler-utils python3-venv` and verify the installation with `pdftotext -v`. Tested on Ubuntu with Python 3.12.3. It has not been tested on Windows or Mac. Search uses only the Python standard library. The collector uses the additional libraries.

## 3. The final directory tree

```text
acervo-reforma/
├── normas.json            which laws and regulations to collect and their official URLs
├── requirements.txt       the collector's 3 libraries
├── AGENTS.md              the rules the AI follows (CLAUDE.md points to it)
├── acervo/
│   ├── comum.py           paths and marker format
│   ├── coletar.py         downloads and assembles the texts
│   ├── conferir.py        compares the texts against the originals using a different parser
│   ├── atualizar.py       the daily update routine
│   └── buscar.py          searches by topic and article
├── fontes/                raw copies of the downloads (outside Git)
├── normas/                the archive, with one index per law or regulation and manifesto.json
├── testes/                automated tests, 15 questions, and the results
└── systemd/               scheduling
```

## 4. Step by step

There are two ways to proceed.

- **Use the existing tools.** Clone the repository and run the commands in steps 1, 3, 4, 6, and 7. Skip the 🤖 prompts.
- **Build it yourself or adapt it to another law.** Start with an empty folder and complete every step. For each step, open Claude Code or Codex in that folder and paste the 🤖 prompt. If a program behaves differently than expected, compare it with the version linked in that step.

Three terms come up throughout. A **hash** is a file’s fingerprint and changes if even one letter changes. The **manifest** (`normas/manifesto.json`) lists the date and hash for each source. The **monitored page** is the Management Committee’s page where the script checks for new legal acts.

### Step 1 · Set up the folder

**Who does it** — 🧠 you

```bash
git clone https://github.com/inematds/acervo-reforma && cd acervo-reforma
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

If you’re building from scratch, use the commands below in place of the first line, then run the second line above.

```bash
mkdir acervo-reforma && cd acervo-reforma && git init -b main
mkdir acervo testes systemd
printf 'beautifulsoup4==4.15.0\nlxml==6.2.1\npdfplumber==0.11.11\n' > requirements.txt
printf '.venv/\n__pycache__/\nfontes/\n' > .gitignore
```

**Check** — `.venv/bin/python -c "import bs4, lxml, pdfplumber; print('ok')"` → `ok`

### Step 2 · Specify which legal acts to include

**Who does it** — 🧠 you, checking each act’s number and date against the official source

Each legal act has an entry in `normas.json`. The example covers IBS and CBS, two Brazilian taxes.

```json
{"id": "lc-214", "nome": "Lei Complementar nº 214, de 16 de janeiro de 2025", "curto": "LC 214/2025",
 "assunto": "Institui o IBS, a CBS e o Imposto Seletivo", "tipo": "html",
 "forma": "compilado pelo Planalto, com a redação anterior tachada",
 "url": "https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp214.htm", "inicio": "LEI COMPLEMENTAR Nº 214"}
```

`tipo` is `html` (Planalto) or `pdf` (IBS Management Committee). `inicio` is the first line of the legal act. Everything above it, such as the site menu, is skipped. The following fields are optional.

- `pagina_inicial` identifies the page where the legal act begins in the PDF (the IBS regulations PDF opens with a table of contents).
- `alterada_por` lists the `id` values of the acts that amended this one when there is no official consolidated version.
- `vigiar` and `ignorar`, at the end of the file, specify the page where the script checks for new acts and which files on that page to skip.

Copy [normas.json](normas.json) from the repository to your folder. If you’re working with another law, replace the entries.

**Check** — `python3 -c "import json; print(len(json.load(open('normas.json'))['normas']))"` → `7`

### Step 3 · Download and assemble the archive

**Who does it** — ⚙️ `acervo/coletar.py` (~500 lines, [in the repository](acervo/coletar.py))

🤖 Prompt for building it yourself

```text
Write acervo/comum.py and acervo/coletar.py. Keep only what the programs share in comum.py: the paths (normas/, fontes/, and the manifest), the notice that the copy is unofficial, the strikethrough markers, and the code that reads normas.json. Have coletar.py read normas.json, download each legal act ONLY from the official URL listed there, save the raw copy in fontes/, and write the Markdown text to normas/<id>/. For long laws, use one file per title or book and include INDICE.md. Begin each file with the legal act, part, articles, source, collection date, form, source hash, and the notice that the copy is unofficial. Give each article of the act a heading in the form "#### Art. N". When the act quotes an article from another law, prefix the line with ">" to keep it out of the act’s article headings. Render text struck through in the source with strikethrough and the marker [REDAÇÃO ANTERIOR, NÃO VIGENTE]. Preserve tables and annexes. For PDFs, start at pagina_inicial. For an act with alterada_por, add a "> ⚠️" line to each amended article. Identify the amending act and link to the file with the new wording. Do not merge or consolidate the texts on your own. Write normas/manifesto.json with the URL, hash, date, last article, and file count for each act. Change the date only if the hash changes, and strip the code that Planalto changes on each visit before computing the hash. Support --sem-baixar, --so <id>, and --saida <pasta>. At the end, print one line per act in this format: "lc-214  43 arquivos  até o art. 544". Identify yourself generically, wait 1 second between requests, and stop if the site denies access. Do not try to bypass any block.
```

```bash
.venv/bin/python acervo/coletar.py
```

This takes 2 to 3 minutes. Run it before step 4. The clone omits `fontes/`, and the verifier fails every check if that folder is missing.

**Check** — The output includes one line per act, including `lc-214  43 arquivos  até o art. 544`.

### Step 4 · Verify with a different parser

**Who does it** — ⚙️ `acervo/conferir.py` ([in the repository](acervo/conferir.py))

Use a different parser to verify the copy. Using the same parser for both steps can repeat the same error.

🤖 Prompt

```text
Write acervo/conferir.py. Have it compare normas/ with fontes/ by reading the original a DIFFERENT way: use the standard library’s html.parser for HTML and pdftotext for PDF. Import only comum.py from the project and keep the verifier independent of the collector. Fail verification if any letter is missing, extra, or out of place; if the articles fail to run in order from 1 through the last article, with no gaps or duplicates; if a passage is struck through in the original but unmarked in the copy, or vice versa; if the table count changes; or if a header field is missing or the hash differs. Report what was checked, one line per item. Print "TODAS CONFEREM" as the last line and exit with status 0 only if every check passes. Otherwise, report how many acts failed verification and exit with status 1. Accept --acervo <pasta>. Then write testes/test_acervo.py using unittest. Deliberately corrupt the copy by removing an article, duplicating another, changing a word, removing the marker for superseded text, or deleting a table. Show that each corrupted copy fails and that a correct copy with different spacing passes.
```

```bash
.venv/bin/python acervo/conferir.py
.venv/bin/python -m unittest testes/test_acervo.py
```

**Check** — The first command ends with `TODAS CONFEREM`, and the second ends with `OK`.

If you’re building from scratch, make the first commit now. The daily routine compares against it (on a new machine, git first asks for your name and email):

```bash
git add -A && git commit -m "acervo: primeira coleta conferida"
```

### Step 5 · Teach the AI how to answer

**Who does it** — 🧠 you write the rules, 🤖 the AI follows them

The rules are in [AGENTS.md](AGENTS.md). Copy it to your folder and update the list of legal acts. Codex reads `AGENTS.md`. Claude Code reads `CLAUDE.md`, a symbolic link to that file (`ln -s AGENTS.md CLAUDE.md`). The main rules are to search before answering, cite the act and article, skip struck-through text, check the effective date, and say “I couldn’t find it” when the search comes up empty.

**Check** — `readlink CLAUDE.md` → `AGENTS.md`

### Step 6 · Ask a question

**Who does it** — 🤖 your AI, using `acervo/buscar.py` ([in the repository](acervo/buscar.py))

🤖 Prompt

```text
Write acervo/buscar.py using only the Python standard library. Have it read the files in normas/ and display complete articles, each with the legal act, article number, file, and source link. For topic searches, accept a phrase, ignore accents and stop words, and rank articles by the number of matching words, giving rarer words more weight. For article lookups, support --artigo 127 --norma lc-214. If another act in the archive amended the article, show the new wording too. Hide wording marked as no longer in force unless --com-anterior is set. Support -n (number of results, default 4) and --limite (characters per result). If the requested article doesn’t exist, say so and exit with status 1. If a search returns no results, say so. Add tests for these cases to testes/test_acervo.py.
```

```bash
python3 acervo/buscar.py "advogado tem redução de alíquota do IBS?" --limite 600
python3 acervo/buscar.py --artigo 127 --norma lc-214
```

**Check** — The first command returns `Art. 202` of the IBS regulations followed by `Art. 127` of LC 214. The second shows that article in full, along with the source link.

The texts are in Portuguese, and the search matches words literally. Searching for “desconto” (discount) won’t find “redução de alíquota” (tax rate reduction). Under rule 1 in `AGENTS.md`, the AI turns your wording into the terms used in the law. When searching manually, try the term used in the law. Use `--norma lc-214` to search only that law or `-n 8` to see more results.

Now open Claude Code or Codex in this folder and ask in your own words.

If you’re building from scratch, make another commit. The evaluation in step 7 uses a copy of the latest commit; without this, it runs without the search and the rules:

```bash
git add -A && git commit -m "acervo: busca e regras da IA"
```

### Step 7 · Measure whether it helped

**Who does it** — 🤖 `claude -p`, using your subscription

Write the questions and answer key **before** running the evaluation, and include the article that supports each answer. Copy the format from our [testes/perguntas.json](testes/perguntas.json).

🤖 Prompt

```text
Write testes/medir.py. Have it read testes/perguntas.json and ask `claude -p` each question under two conditions: without the archive (in an empty folder with no tools) and with the archive (a copy of the latest commit, excluding testes/ and allowing only search and file reading). Use the same question and requested answer format in both conditions. Tell it to say "não sei" (I don’t know) instead of guessing. Before asking each question, check that the answer key’s value actually appears in the cited article. Grade each response using explicit rules, without another AI: Does the response include the value? Does the cited article exist and contain that value? Count correct answers, correct article citations, "não sei" responses, and incorrect answers. Support --modelo, --vezes, and --saida.
```

```bash
.venv/bin/python testes/medir.py --modelo claude-sonnet-5-5 --vezes 2 --saida testes/meu-resultado.json
```

This sends 60 questions to `claude -p` (15 × 2 conditions × 2 runs) and counts toward your subscription allowance.

**Check** — `testes/meu-resultado.json` is created with counts for correct answers, correct article citations, “não sei” responses, and incorrect answers, both with and without the archive. The `testes/resultado-*.json` files in the repository contain our results. Publish the figure even if the difference is small.

## 5. Scheduling and monitoring

**Handled by:** ⚙️ `acervo/atualizar.py` ([in the repository](acervo/atualizar.py)), run by the timer

🤖 The prompt:

```text
Write acervo/atualizar.py. It runs the collector in a temporary directory, runs the verifier on that directory, and replaces normas/ only if all checks pass. If collection fails or verification fails, leave everything untouched and exit with 1. If normas/ matches the latest commit, print "Sem mudança na fonte." If it changed, print "MUDOU:" followed by the list of changes. --commit creates a commit containing only changes to normas/. --publicar also runs git push. If the page monitored through normas.json lists a file missing from the archive, report it and exit with 2. Reject --commit and --publicar if normas/ already has uncommitted changes. Test the "no changes" and "verification failed" cases in a copy. Then write systemd/acervo-reforma.service (runs atualizar.py --publicar with time and memory limits) and systemd/acervo-reforma.timer (every day at 6:40 a.m.).
```

Enable the timer only after steps 3 and 4 pass twice in a row, and first run a test **without publishing anything**: `.venv/bin/python acervo/atualizar.py` → `Sem mudança na fonte.` (if the law has changed, `MUDOU:` appears with the list of changes).

For automatic publishing, the local directory must point to a repository you own, and `git push` must work without prompting for a password. If you cloned our repository, update the remote URL:

```bash
git remote set-url origin git@github.com:<YOUR_ACCOUNT>/<YOUR_REPO>.git   # if you created the directory from scratch: git remote add origin …
git add -A && git commit -m "acervo: medição e rotina diária"   # only if you built it from scratch
git push -u origin main
```

```bash
mkdir -p ~/.config/systemd/user
cp systemd/acervo-reforma.* ~/.config/systemd/user/
systemctl --user daemon-reload && systemctl --user enable --now acervo-reforma.timer
```

- **Path:** The service expects the directory at `~/projetos/acervo-reforma`. If it’s elsewhere, update the path in the `.service` file.
- **Did it run?** `systemctl --user list-timers acervo-reforma.timer` and `journalctl --user -u acervo-reforma -n 40`.
- **Exit codes:** 0 = no changes or the changes passed verification. 1 = verification failed or the source was unavailable, so nothing was replaced, or `PUSH FALHOU`, meaning the changes were committed locally and are still waiting to be pushed. 2 = the source published a legal act that the archive does not yet include.
- **Stop:** `systemctl --user disable --now acervo-reforma.timer`.

## 6. When Things Go Wrong

Issues that came up during development:

| What you see | Why it happens | What to do |
|---|---|---|
| The source "changes" on every visit even though the law stays the same | the Planalto page includes a new security code on each visit | the collector removes that code before calculating the hash |
| Hyphens disappear in the PDF (`145-A` becomes `145A`) | `pdftotext` joins parts of a word split across lines | compare the letter sequence with hyphens removed and count the hyphens separately |
| An article from another law appears as an article of the current law | the law amends other laws and quotes them | prefix the quoted line with `>` so Markdown treats it as a blockquote |
| The regulation for IBS (a Brazilian tax) returns an outdated rule | there is no official version that incorporates all the amendments | amended articles are marked with ⚠️ and point to the updated wording |
| `normas/ tem mudança sem commit` | someone edited the text files by hand | commit or undo the change before updating |

## 7. Next steps

- **Another law:** add the entry to `normas.json` and repeat steps 3 and 4. Planalto pages usually import as is. A PDF with a different layout may require adjustments to the reader.
- **New act from the Management Committee:** when the routine exits with code 2, add the PDF to `normas.json`. If it amends the regulation, add its `id` to `alterada_por`.
- **In your own system:** copy `normas/`, `normas.json`, `acervo/buscar.py`, and `acervo/comum.py`, and carry over the rules from `AGENTS.md`.
