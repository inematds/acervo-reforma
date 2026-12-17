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
| Uns 50 MB livres, fora as bibliotecas | fontes e textos | — |

No Ubuntu, instale o que faltar com `sudo apt install git poppler-utils python3-venv` e confira com `pdftotext -v`. Testado em Ubuntu, com Python 3.12.3. Não foi testado em Windows nem em Mac. A busca usa só a biblioteca padrão do Python; as bibliotecas extras são do coletor.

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

Há dois caminhos:

- **Usar o que está pronto:** clone o repositório e rode os comandos dos passos 1, 3, 4, 6 e 7. Pule os pedidos 🤖.
- **Construir você mesmo, ou para outra lei:** comece da pasta vazia e faça todos os passos. Em cada um, cole o pedido 🤖 no Claude Code ou no Codex, aberto nessa pasta. Se um programa sair diferente do esperado, compare com o do repositório: cada passo tem o link.

Três palavras que voltam sempre: **hash** é uma impressão digital do arquivo, que muda se uma letra mudar; **manifesto** (`normas/manifesto.json`) é a lista com a data e o hash de cada fonte; **página vigiada** é a do Comitê Gestor, onde a rotina procura ato novo.

### Passo 1 · Preparar a pasta

**Quem faz:** 🧠 você

```bash
git clone https://github.com/inematds/acervo-reforma && cd acervo-reforma
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

Se for construir do zero, no lugar da primeira linha faça isto, e depois rode a segunda:

```bash
mkdir acervo-reforma && cd acervo-reforma && git init -b main
mkdir acervo testes systemd
printf 'beautifulsoup4==4.15.0\nlxml==6.2.1\npdfplumber==0.11.11\n' > requirements.txt
printf '.venv/\n__pycache__/\nfontes/\n' > .gitignore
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

`tipo` é `html` (Planalto) ou `pdf` (Comitê Gestor do IBS). `inicio` é a primeira linha da norma: tudo antes dela, como o menu do site, fica de fora. Campos opcionais:

- `pagina_inicial`: em que página do PDF a norma começa (o do regulamento do IBS abre com o sumário);
- `alterada_por`: os `id` das normas que mudaram esta, quando não há versão oficial com as mudanças juntas;
- `vigiar` e `ignorar`, no fim do arquivo: a página onde a rotina procura ato novo, e os arquivos dela que não interessam.

Copie o [normas.json](normas.json) do repositório para a sua pasta e, se for outra lei, troque as entradas.

**Confira:** `python3 -c "import json; print(len(json.load(open('normas.json'))['normas']))"` → `7`

### Passo 3 · Baixar e montar

**Quem faz:** ⚙️ `acervo/coletar.py` (~500 linhas, [no repositório](acervo/coletar.py))

🤖 O pedido, se for construir:

```text
Escreva acervo/comum.py e acervo/coletar.py. O comum.py guarda só o que os programas compartilham: os caminhos (normas/, fontes/, manifesto), o texto do aviso de que a cópia não é oficial, as marcas de texto riscado e a leitura do normas.json. O coletar.py lê normas.json, baixa cada norma SÓ do endereço oficial que está lá, guarda a cópia crua em fontes/ e grava o texto em Markdown em normas/<id>/, um arquivo por título ou livro nas leis grandes, com INDICE.md. Cada arquivo abre com: norma, parte, artigos, fonte, data da coleta, forma, hash da fonte e o aviso de que não é oficial. Cada artigo da norma vira um título "#### Art. N". Artigo de outra lei citado entre aspas não é artigo da norma: marque a linha com ">". Texto riscado na fonte tem de sair riscado e com a marca [REDAÇÃO ANTERIOR, NÃO VIGENTE]. Preserve tabelas e anexos. No PDF, comece na pagina_inicial. Norma com alterada_por: em cada artigo alterado, ponha uma linha "> ⚠️" que diz quem alterou e aponta o arquivo com a redação nova; não junte os textos por conta própria. Grave normas/manifesto.json com url, hash, data, último artigo e número de arquivos por norma; a data só muda se o hash mudar, e o código que o Planalto troca a cada visita sai antes do hash. Opções: --sem-baixar, --so <id> e --saida <pasta>. No fim, imprima uma linha por norma, neste formato: "lc-214  43 arquivos  até o art. 544". Identifique-se de forma genérica, espere 1 segundo entre os pedidos e pare se o site recusar; não contorne bloqueio.
```

```bash
.venv/bin/python acervo/coletar.py
```

Leva de 2 a 3 minutos. Faça antes do passo 4: a pasta `fontes/` não vem no clone, e sem ela o conferidor reprova tudo.

**Confira:** a saída tem uma linha por norma, entre elas `lc-214  43 arquivos  até o art. 544`.

### Passo 4 · Conferir com outro leitor

**Quem faz:** ⚙️ `acervo/conferir.py` ([no repositório](acervo/conferir.py))

Quem montou a cópia não pode ser quem a confere: se os dois usam o mesmo leitor, os dois repetem o mesmo erro.

🤖 O pedido:

```text
Escreva acervo/conferir.py. Ele compara normas/ com fontes/ lendo o original por OUTRO caminho: html.parser da biblioteca padrão no HTML e pdftotext no PDF. Do projeto, importe só o comum.py, nada do coletor. Reprove se: alguma letra sumiu, sobrou ou trocou de lugar; os artigos não vão de 1 ao último, na ordem, sem falta nem repetição; um trecho riscado no original não está marcado, ou o contrário; o número de tabelas mudou; falta campo no cabeçalho ou o hash não bate. Diga em uma linha por item o que conferiu. Termine com a linha "TODAS CONFEREM" e saída 0 só se tudo passar; senão, diga quantas normas foram reprovadas e saia com 1. Aceite --acervo <pasta>. Depois escreva testes/test_acervo.py, com unittest, que estragam a cópia de propósito (tirar um artigo, repetir outro, trocar uma palavra, tirar a marca do revogado, sumir com uma tabela) e mostre que cada um é reprovado, e que a cópia certa escrita com espaços diferentes passa.
```

```bash
.venv/bin/python acervo/conferir.py
.venv/bin/python -m unittest testes/test_acervo.py
```

**Confira:** a última linha do primeiro é `TODAS CONFEREM`; a do segundo é `OK`.

Construindo do zero, grave agora o primeiro commit. A rotina diária compara com ele (numa máquina nova, o git pede antes o seu nome e e-mail):

```bash
git add -A && git commit -m "acervo: primeira coleta conferida"
```

### Passo 5 · Ensinar a IA a responder

**Quem faz:** 🧠 você escreve, 🤖 a IA segue

O arquivo [AGENTS.md](AGENTS.md) traz as regras. Copie para a sua pasta e ajuste a lista de normas. O Codex lê esse nome; o Claude Code lê `CLAUDE.md`, que é um atalho para ele (`ln -s AGENTS.md CLAUDE.md`). As que mais importam: procurar antes de responder, citar norma e artigo, não usar o que está riscado, conferir desde quando vale e dizer "não achei" quando não achar.

**Confira:** `readlink CLAUDE.md` → `AGENTS.md`

### Passo 6 · Perguntar

**Quem faz:** 🤖 a sua IA, com `acervo/buscar.py` ([no repositório](acervo/buscar.py))

🤖 O pedido:

```text
Escreva acervo/buscar.py só com a biblioteca padrão do Python. Ele lê os arquivos de normas/ e mostra artigos inteiros, cada um com a norma, o número do artigo, o arquivo e o link da fonte. Por assunto: aceita uma frase, ignora acento e palavras vazias, e ordena pelos artigos que têm mais das palavras, com peso maior para as raras. Por artigo: --artigo 127 --norma lc-214; se o artigo foi alterado por outra norma do acervo, mostra também a redação nova. Esconde a redação marcada como não vigente, a não ser com --com-anterior. Opções: -n (quantos resultados, padrão 4) e --limite (letras por resultado). Artigo que não existe: diga isso e saia com 1. Nada encontrado: diga isso. Acrescente testes desses casos em testes/test_acervo.py.
```

```bash
python3 acervo/buscar.py "advogado tem redução de alíquota do IBS?" --limite 600
python3 acervo/buscar.py --artigo 127 --norma lc-214
```

**Confira:** a primeira traz o `Art. 202` do regulamento do IBS e, em seguida, o `Art. 127` da LC 214; a segunda mostra esse artigo inteiro, com o link da fonte.

A busca é por palavras, não por sentido: "desconto" não acha "redução de alíquota". Quem traduz a sua fala para os termos da lei é a IA, pela regra 1 do `AGENTS.md`. Buscando à mão, tente o termo da lei, e use `--norma lc-214` para ver só a lei ou `-n 8` para ver mais resultados.

Agora abra o Claude Code ou o Codex nesta pasta e pergunte do seu jeito.

Construindo do zero, grave outro commit. A medição do passo 7 usa a cópia do último commit; sem isto, ela roda sem a busca e sem as regras:

```bash
git add -A && git commit -m "acervo: busca e regras da IA"
```

### Passo 7 · Medir se adiantou

**Quem faz:** 🤖 `claude -p`, pela assinatura

Escreva as perguntas e o gabarito **antes** de medir, com o artigo que sustenta cada resposta. As nossas estão em [testes/perguntas.json](testes/perguntas.json): copie o formato.

🤖 O pedido:

```text
Escreva testes/medir.py. Ele lê testes/perguntas.json e faz cada pergunta ao `claude -p` dos dois lados: sem o acervo (pasta vazia, sem ferramentas) e com o acervo (cópia do último commit, sem a pasta testes/, só com a busca e a leitura de arquivos). A pergunta e o formato pedido são iguais nos dois lados, e o pedido manda dizer "não sei" em vez de chutar. Antes de perguntar, confira se o valor do gabarito está mesmo no artigo citado. Corrija por regra, sem outra IA: a resposta traz o valor? O artigo citado existe e contém esse valor? Conte certas, artigo certo, "não sei" e erradas. Opções: --modelo, --vezes e --saida.
```

```bash
.venv/bin/python testes/medir.py --modelo claude-sonnet-5-5 --vezes 2 --saida testes/meu-resultado.json
```

São 60 perguntas ao `claude -p` (15 × 2 lados × 2 vezes), que gastam a cota da sua assinatura.

**Confira:** nasce o `testes/meu-resultado.json` com acertos, artigo certo, "não sei" e erros, com e sem o acervo. Os `testes/resultado-*.json` que vêm no repositório são as nossas medições. Publique o número mesmo se a diferença for pequena.

## 5. Agendamento e monitoramento

**Quem faz:** ⚙️ `acervo/atualizar.py` ([no repositório](acervo/atualizar.py)), chamado pelo timer

🤖 O pedido:

```text
Escreva acervo/atualizar.py. Ele roda o coletor numa pasta temporária, passa o conferidor nela e só troca normas/ se tudo conferir; se a coleta falhar ou o conferidor reprovar, não toca em nada e sai com 1. Se normas/ ficou igual ao último commit, diga "Sem mudança na fonte." Se mudou, diga "MUDOU:" com a lista. --commit grava um commit só de normas/; --publicar também faz git push. Se a página vigiada do normas.json tiver um arquivo que o acervo não conhece, avise e saia com 2. Recuse --commit e --publicar se normas/ já tiver mudança sem commit. Teste os casos "sem mudança" e "reprovado" numa cópia. Depois escreva systemd/acervo-reforma.service (roda atualizar.py --publicar, com limite de tempo e de memória) e systemd/acervo-reforma.timer (todo dia, às 6h40).
```

Só ligue depois que os passos 3 e 4 passarem duas vezes seguidas, e teste antes **sem publicar nada**: `.venv/bin/python acervo/atualizar.py` → `Sem mudança na fonte.` (se a lei mudou, aparece `MUDOU:` com a lista).

Para publicar sozinho, a pasta precisa apontar para um repositório seu, e o `git push` tem de funcionar sem pedir senha. Quem clonou o nosso troca o endereço:

```bash
git remote set-url origin git@github.com:<SUA_CONTA>/<SEU_REPO>.git   # pasta criada do zero: git remote add origin …
git add -A && git commit -m "acervo: medição e rotina diária"   # só se construiu do zero
git push -u origin main
```

```bash
mkdir -p ~/.config/systemd/user
cp systemd/acervo-reforma.* ~/.config/systemd/user/
systemctl --user daemon-reload && systemctl --user enable --now acervo-reforma.timer
```

- **O caminho:** o serviço espera a pasta em `~/projetos/acervo-reforma`. Em outro lugar, troque no `.service`.
- **Rodou?** `systemctl --user list-timers acervo-reforma.timer` e `journalctl --user -u acervo-reforma -n 40`.
- **Saída:** 0 = nada mudou, ou mudança aceita; 1 = reprovado ou fonte fora do ar, e nada é trocado, ou `PUSH FALHOU`, com a mudança já gravada na sua pasta e ainda não enviada; 2 = a fonte publicou um ato que o acervo ainda não tem.
- **Parar:** `systemctl --user disable --now acervo-reforma.timer`.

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
