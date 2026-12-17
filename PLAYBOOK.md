# Playbook: construir o Acervo da Reforma do zero

> **Não oficial; confira no Diário Oficial.** Este manual monta uma cópia de leitura. Não é parecer jurídico nem contábil.

## 1. O que você vai construir

Uma pasta com o texto oficial da Reforma Tributária, dividido e conferido, em que a sua IA procura antes de responder. No fim você tem 7 normas em 120 arquivos, uma busca por assunto e por artigo, um conferidor que barra cópia com erro e uma rotina diária que revisita a fonte.

```mermaid
flowchart LR
  A[normas.json<br>endereços oficiais] --> B[coletar.py<br>baixa e monta]
  B --> C{conferir.py<br>igual ao original?}
  C -- sim --> D[normas/<br>publicado no git]
  C -- não --> E[fica a cópia anterior]
  D --> F[buscar.py + AGENTS.md<br>a IA responde com o artigo]
  G[timer diário<br>atualizar.py] --> B
```

## 2. Antes de começar

| Precisa | Para quê | Custo (17/12/2026) |
|---|---|---|
| Linux com Python 3.12 e git | rodar os programas | grátis |
| `pdftotext` (pacote `poppler-utils`) | segundo leitor dos PDFs | grátis |
| Claude Code ou Codex | construir e, depois, perguntar | a assinatura que você já tem |
| Uns 50 MB livres, fora o Python | fontes e textos | — |

Testado em Ubuntu, com Python 3.12.3. Não foi testado em Windows nem em Mac. A busca usa só a biblioteca padrão do Python; as bibliotecas extras são do coletor.

## 3. A árvore final

```text
acervo-reforma/
├── normas.json            quais normas, de que endereço oficial
├── requirements.txt       as 3 bibliotecas do coletor
├── AGENTS.md              as regras que a IA segue (CLAUDE.md aponta para ele)
├── acervo/
│   ├── comum.py           caminhos e o formato das marcas
│   ├── coletar.py         baixa e monta os textos
│   ├── conferir.py        compara com o original por outro leitor
│   ├── atualizar.py       a rotina diária
│   └── buscar.py          a busca por assunto e por artigo
├── fontes/                cópia crua do que foi baixado (fora do git)
├── normas/                o acervo: um índice por norma e o manifesto.json
├── testes/                testes automáticos, 15 perguntas e os resultados
└── systemd/               o agendamento
```

## 4. Passo a passo

Há dois caminhos. **Usar o que está pronto:** passos 1, 3, 4, 6 e 7. **Construir você mesmo, ou para outra lei:** todos, com os pedidos 🤖.

### Passo 1 · Preparar a pasta

**Quem faz:** 🧠 você

```bash
git clone https://github.com/inematds/acervo-reforma && cd acervo-reforma
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

Se for construir do zero, crie uma pasta vazia, rode `git init` e grave este `requirements.txt` antes da segunda linha:

```text
beautifulsoup4==4.15.0
lxml==6.2.1
pdfplumber==0.11.11
```

**Confira:** `.venv/bin/python -c "import bs4, lxml, pdfplumber; print('ok')"` → `ok`

### Passo 2 · Dizer quais normas entram

**Quem faz:** 🧠 você, conferindo número e data na fonte oficial

Cada norma é uma entrada em `normas.json`:

```json
{"id": "lc-214", "nome": "Lei Complementar nº 214, de 16 de janeiro de 2025", "curto": "LC 214/2025",
 "assunto": "Institui o IBS, a CBS e o Imposto Seletivo", "tipo": "html",
 "forma": "compilado pelo Planalto, com a redação anterior tachada",
 "url": "https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp214.htm", "inicio": "LEI COMPLEMENTAR Nº 214"}
```

`tipo` é `html` (Planalto) ou `pdf` (Comitê Gestor do IBS). `inicio` é a primeira linha da norma: tudo antes dela, como o menu do site, fica de fora. O arquivo completo, com a página vigiada, está em [normas.json](normas.json).

**Confira:** `python3 -c "import json; print(len(json.load(open('normas.json'))['normas']))"` → `7`

### Passo 3 · Baixar e montar

**Quem faz:** ⚙️ `acervo/coletar.py` (~500 linhas, [no repositório](acervo/coletar.py))

🤖 O pedido, se for construir:

```text
Escreva acervo/coletar.py. Ele lê normas.json, baixa cada norma SÓ do endereço oficial que está lá, guarda a cópia crua em fontes/ e grava o texto em Markdown em normas/<id>/, um arquivo por título ou livro nas leis grandes, com INDICE.md. Cada arquivo abre com: norma, parte, artigos, fonte, data da coleta, forma, hash da fonte e o aviso de que não é oficial. Cada artigo da norma vira um título "#### Art. N". Artigo de outra lei citado entre aspas não é artigo da norma: marque a linha com ">". Texto riscado na fonte tem de sair riscado e com a marca [REDAÇÃO ANTERIOR, NÃO VIGENTE]. Preserve tabelas e anexos. Identifique-se de forma genérica, espere 1 segundo entre os pedidos e pare se o site recusar; não contorne bloqueio.
```

```bash
.venv/bin/python acervo/coletar.py
```

**Confira:** a saída tem uma linha por norma, entre elas `lc-214  43 arquivos  até o art. 544`.

### Passo 4 · Conferir com outro leitor

**Quem faz:** ⚙️ `acervo/conferir.py` ([no repositório](acervo/conferir.py))

Quem montou a cópia não pode ser quem a confere: se os dois usam o mesmo leitor, os dois repetem o mesmo erro.

🤖 O pedido:

```text
Escreva acervo/conferir.py. Ele compara normas/ com fontes/ lendo o original por OUTRO caminho: html.parser da biblioteca padrão no HTML e pdftotext no PDF. Não importe nada do coletor. Reprove se: alguma letra sumiu, sobrou ou trocou de lugar; os artigos não vão de 1 ao último, na ordem, sem falta nem repetição; um trecho riscado no original não está marcado, ou o contrário; o número de tabelas mudou; falta campo no cabeçalho ou o hash não bate. Diga em uma linha por item o que conferiu. Saia com 0 só se tudo passar. Depois escreva testes que estragam a cópia de propósito (tirar um artigo, repetir outro, trocar uma palavra, tirar a marca do revogado, sumir com uma tabela) e mostre que cada um é reprovado, e que a cópia certa escrita com espaços diferentes passa.
```

```bash
.venv/bin/python acervo/conferir.py
.venv/bin/python -m unittest testes/test_acervo.py
```

**Confira:** a última linha do primeiro é `TODAS CONFEREM`; a do segundo é `OK`.

### Passo 5 · Ensinar a IA a responder

**Quem faz:** 🧠 você escreve, 🤖 a IA segue

O arquivo [AGENTS.md](AGENTS.md) traz as regras. O Codex lê esse nome; o Claude Code lê `CLAUDE.md`, que é um atalho para ele (`ln -s AGENTS.md CLAUDE.md`). As que mais importam: procurar antes de responder, citar norma e artigo, não usar o que está riscado, conferir desde quando vale e dizer "não achei" quando não achar.

**Confira:** `readlink CLAUDE.md` → `AGENTS.md`

### Passo 6 · Perguntar

**Quem faz:** 🤖 a sua IA, com `acervo/buscar.py` ([no repositório](acervo/buscar.py))

```bash
python3 acervo/buscar.py "advogado tem redução de alíquota do IBS?" --limite 600
python3 acervo/buscar.py --artigo 127 --norma lc-214
```

**Confira:** a primeira traz `Art. 127` da LC 214; a segunda mostra esse artigo inteiro, com o link da fonte.

Agora abra o Claude Code ou o Codex nesta pasta e pergunte do seu jeito.

### Passo 7 · Medir se adiantou

**Quem faz:** 🤖 `claude -p`, pela assinatura

Escreva as perguntas e o gabarito **antes** de medir, com o artigo que sustenta cada resposta. As nossas estão em [testes/perguntas.json](testes/perguntas.json).

```bash
.venv/bin/python testes/medir.py --modelo claude-sonnet-5-5 --vezes 2
```

**Confira:** nasce um `testes/resultado-*.json` com acertos, artigo certo, "não sei" e erros, com e sem o acervo. Publique o número mesmo se a diferença for pequena.

## 5. Agendamento e monitoramento

Só ligue depois que os passos 3 e 4 passarem duas vezes seguidas. Para publicar sozinho, a pasta precisa de um repositório seu no `origin` e de um `git push` que funcione sem pedir senha.

```bash
mkdir -p ~/.config/systemd/user
cp systemd/acervo-reforma.* ~/.config/systemd/user/
systemctl --user daemon-reload && systemctl --user enable --now acervo-reforma.timer
```

- **O caminho:** o serviço espera a pasta em `~/projetos/acervo-reforma`. Em outro lugar, troque no `.service`.
- **Rodou?** `systemctl --user list-timers acervo-reforma.timer` e `journalctl --user -u acervo-reforma -n 40`.
- **Saída:** 0 = nada mudou, ou mudança aceita; 1 = reprovado ou fonte fora do ar, e nada é trocado; 2 = a fonte publicou um ato que o acervo ainda não tem.
- **Parar:** `systemctl --user disable --now acervo-reforma.timer`.

**Confira sem publicar nada:** `.venv/bin/python acervo/atualizar.py` → `Sem mudança na fonte.` (se a lei mudou, aparece `MUDOU:` com a lista).

## 6. Quando der errado

Casos que aconteceram na construção:

| O que aparece | Por quê | O que fazer |
|---|---|---|
| A fonte "muda" a cada visita, com a lei igual | a página do Planalto traz um código de segurança novo por visita | o coletor tira esse código antes de calcular o hash |
| Hífens somem no PDF (`145-A` vira `145A`) | o `pdftotext` junta a palavra no fim da linha | a ordem das letras é comparada sem hífens, e os hífens são contados à parte |
| Artigo de outra lei aparece como artigo da norma | a lei altera outras e as cita entre aspas | a linha citada ganha `>` e não vira título |
| O regulamento do IBS responde a regra antiga | não há versão oficial com as mudanças juntas | os artigos alterados levam ⚠️ e apontam a redação nova |
| `normas/ tem mudança sem commit` | alguém mexeu nos textos à mão | faça o commit ou desfaça a mudança antes de atualizar |

## 7. Próximos passos

- **Outra lei:** acrescente a entrada em `normas.json` e refaça os passos 3 e 4. Página do Planalto costuma entrar direto; PDF com outro desenho pode exigir ajuste no leitor.
- **Ato novo do Comitê Gestor:** quando a rotina sair com 2, inclua o PDF em `normas.json`; se ele altera o regulamento, ponha o `id` em `alterada_por`.
- **Dentro do seu sistema:** copie `normas/`, `normas.json`, `acervo/buscar.py` e `acervo/comum.py` e leve as regras do `AGENTS.md`.
