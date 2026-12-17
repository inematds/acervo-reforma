# Acervo da Reforma

[![Acervo da Reforma: a sua IA cita a lei de hoje?](guia/assets/banner.jpg)](https://inematds.github.io/acervo-reforma/guia/)

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

> **Não oficial; confira no Diário Oficial.** Cópia de leitura do texto publicado nas fontes oficiais. Não é parecer jurídico nem contábil.

## O que é

**A sua IA cita a lei de hoje ou a que ela decorou?** O Acervo da Reforma é o texto oficial da Reforma Tributária do consumo (IBS, CBS e Imposto Seletivo), limpo, dividido e conferido, para a sua IA procurar e responder com a norma e o artigo certos. Serve para quem responde dúvida de cliente, para quem tem empresa e para quem cuida de sistema fiscal. O que foi revogado aparece marcado, e um programa revisita a fonte todo dia. É grátis e aberto; você precisa de uma IA que leia arquivos (Claude Code ou Codex) ou de um chat que aceite anexo.

## 📖 Guia de uso

Guia completo, sem nada técnico: **https://inematds.github.io/acervo-reforma/guia/**

- Ler os textos: [normas/README.md](normas/README.md)
- Construir do zero: [PLAYBOOK.md](PLAYBOOK.md)

## Para começar sem programar

Abra o Claude Code ou o Codex numa pasta sua e cole:

```text
Leia o repositório https://github.com/inematds/acervo-reforma (o README e o AGENTS.md). Me explique em linguagem simples o que ele tem e o que ele não tem. Não instale nem mude nada antes do meu sim. Com o meu sim: baixe o acervo numa pasta minha e teste a busca com a pergunta "advogado tem redução de alíquota do IBS?". Depois, para cada pergunta minha sobre a reforma tributária, procure no acervo antes de responder, siga as regras do AGENTS.md e me dê: a resposta em linguagem simples, a norma e o artigo, o trecho copiado, desde quando a regra vale e o link da fonte oficial. Se não achar no acervo, diga que não achou. Não responda de memória.
```

## O que tem dentro

| Norma | O que é | Forma |
|---|---|---|
| [EC 132/2023](normas/ec-132/INDICE.md) | Muda a Constituição e cria o IBS, a CBS e o Imposto Seletivo | texto da emenda |
| [LC 214/2025](normas/lc-214/INDICE.md) | Institui os três tributos | compilado pelo Planalto, antigo riscado |
| [LC 227/2026](normas/lc-227/INDICE.md) | Comitê Gestor, processo administrativo, ITCMD; altera a 214 | texto da lei |
| [Decreto 12.955/2026](normas/decreto-12955/INDICE.md) | Regulamento da CBS | compilado pelo Planalto, antigo riscado |
| [Resolução CGIBS 6/2026](normas/res-cgibs-6/INDICE.md) | Regulamento do IBS | **original**, com aviso nos 72 artigos alterados |
| [Resoluções CGIBS 13](normas/res-cgibs-13/INDICE.md) e [23/2026](normas/res-cgibs-23/INDICE.md) | Alteram o regulamento do IBS | texto original |

O Comitê Gestor não tinha, em 17/12/2026, uma versão oficial do regulamento do IBS com as mudanças juntas. Por isso o acervo não junta por conta própria: avisa no artigo e aponta a redação nova.

**Fase 2 (ainda não tem):** notas técnicas da NF-e, leis de estados e capitais, CTN, Simples Nacional, PIS/Cofins e outros atos.

## O que foi medido

As mesmas 15 perguntas, duas vezes cada, pela assinatura do Claude, em 17/12/2026. A correção é por regra: a resposta tem de trazer o número que está na lei, e o artigo citado tem de conter esse número.

| Modelo | | Resposta certa | Artigo certo | "Não sei" | Errou |
|---|---|---|---|---|---|
| Claude Sonnet 5.5 | sem o acervo | 22 de 30 | 22 | 8 | 0 |
| | com o acervo | 30 de 30 | 30 | 0 | 0 |
| Claude Haiku 5.5 | sem o acervo | 7 de 30 | 0 | 21 | 2 |
| | com o acervo | 29 de 30 | 27 | 0 | 1 |
| Claude Haiku 4.5 | sem o acervo | 0 de 30 | 0 | 30 | 0 |
| | com o acervo | 27 de 30 | 21 | 3 | 0 |

Leia com cuidado: é um teste pequeno, escrito por nós, com perguntas de resposta curta, e o pedido mandava dizer "não sei" em vez de chutar. O modelo mais forte já sabia o texto estável; o que faltou foram regras criadas em 2026. Perguntas, gabarito e todas as respostas: [testes/](testes).

---

## O processo, do início ao fim

| # | Passo | Comando | Quem faz |
|---|---|---|---|
| 1 | Escolher as normas e os endereços oficiais | editar `normas.json` | 🧠 sessão com o Nei |
| 2 | Baixar da fonte oficial e montar os textos | `.venv/bin/python acervo/coletar.py` | ⚙️ script |
| 3 | Comparar com o original por outro leitor | `.venv/bin/python acervo/conferir.py` → `TODAS CONFEREM` | ⚙️ script |
| 4 | Testar o conferidor e o portão | `.venv/bin/python -m unittest testes/test_acervo.py` → `OK` | ⚙️ script |
| 5 | Revisitar a fonte todo dia e publicar só o aprovado | `.venv/bin/python acervo/atualizar.py --publicar` | ⚙️ timer `acervo-reforma.timer`, 6h40 |
| 6 | Ato novo na fonte (saída 2 do passo 5) | incluir em `normas.json` e voltar ao passo 2 | 🧠 sessão com o Nei |
| 7 | Responder perguntas com o artigo | `python3 acervo/buscar.py "assunto"` | 🤖 a sua IA, pelas regras do `AGENTS.md` |
| 8 | Medir com e sem o acervo | `.venv/bin/python testes/medir.py --modelo <modelo>` | 🤖 `claude -p` |
| 9 | Atualizar o guia e as traduções | ferramentas internas do INEMA, fora deste repositório; não fazem falta para usar o acervo | 🧠 sessão com o Nei + 🤖 tradutor |

## Instalação técnica

### Só para buscar

Python 3.10 ou mais novo, sem nenhuma dependência:

```bash
git clone https://github.com/inematds/acervo-reforma.git
cd acervo-reforma
python3 acervo/buscar.py "split payment"
python3 acervo/buscar.py --artigo 47 --norma res-cgibs-6     # mostra o original e a redação nova
python3 acervo/buscar.py --artigo 149 --norma lc-214 --com-anterior
```

### Para coletar e conferir

Também precisa do `pdftotext` (pacote `poppler-utils`). Testado em Linux (ARM64) com Python 3.12.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python acervo/coletar.py       # ~2 min; o PDF do IBS é o mais demorado
.venv/bin/python acervo/conferir.py
.venv/bin/python -m unittest testes/test_acervo.py
```

O coletor se identifica de forma genérica, espera 1 segundo entre os pedidos e para se o site recusar: não contorna bloqueio.

### O que o conferidor afirma (e o que não afirma)

- **texto:** as mesmas letras, na mesma ordem (espaços não contam). No PDF, os hífens são contados à parte, porque o `pdftotext` apaga o hífen do fim da linha, e os anexos são comparados pela contagem de letras e pela numeração dos itens.
- **artigos:** de 1 ao último, na ordem, sem falta nem repetição; artigos com letra (341-F) incluídos.
- **tachado:** tudo o que está riscado no original está marcado, e só isso.
- **tabelas:** a mesma quantidade (nas páginas do Planalto).
- **Não afirma** que a fonte está certa, nem desde quando cada regra vale.

### Atualização diária (timer)

```bash
mkdir -p ~/.config/systemd/user
cp systemd/acervo-reforma.* ~/.config/systemd/user/
systemctl --user daemon-reload && systemctl --user enable --now acervo-reforma.timer
journalctl --user -u acervo-reforma -n 40      # ver a última rodada
systemctl --user disable --now acervo-reforma.timer   # parar
```

O serviço espera a pasta em `~/projetos/acervo-reforma`; em outro lugar, troque o caminho no `.service`. Saída 0 = nada mudou ou mudança aceita; 1 = reprovado ou fonte fora do ar, nada é trocado (ou `PUSH FALHOU`: mudança gravada aqui e ainda não enviada); 2 = a fonte publicou um ato que o acervo ainda não tem.

### Arquivos

| Arquivo | Para quê |
|---|---|
| `normas.json` | as normas, os endereços oficiais e a página vigiada |
| `acervo/coletar.py` · `conferir.py` · `atualizar.py` · `buscar.py` | baixar e montar · comparar · rotina diária · busca |
| `normas/` | os textos, um índice por norma e o `manifesto.json` (data e hash de cada fonte) |
| `AGENTS.md` (= `CLAUDE.md`) | as regras que a IA segue para responder |
| `testes/` | testes automáticos, 15 perguntas com gabarito e os resultados medidos |

## Licença

Código: MIT. O texto das leis e dos atos oficiais não tem direito autoral (Lei 9.610/1998, art. 8º, IV).
