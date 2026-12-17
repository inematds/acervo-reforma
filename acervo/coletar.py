#!/usr/bin/env python3
"""Baixa as normas da fonte oficial e escreve o acervo em Markdown.

  python acervo/coletar.py                 baixa e monta tudo
  python acervo/coletar.py --sem-baixar    remonta a partir da última cópia em fontes/
  python acervo/coletar.py --so lc-214     uma norma só
  python acervo/coletar.py --saida DIR     monta em outra pasta (o atualizador usa isto)
"""
import argparse
import hashlib
import json
import re
import shutil
import sys
import time
import unicodedata
import urllib.request
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import (AVISO, FONTES, NORMAS, RE_ART, TABELA, TACHADO, TRECHO,  # noqa: E402
                   extensao, normas, rotulo)

AGENTE = "Mozilla/5.0 (compatible; acervo-coletor/1.0)"
BLOCO = {"p", "div", "table", "blockquote", "h1", "h2", "h3", "h4", "h5", "h6", "li", "ul", "ol", "center", "body", "hr"}


# ------------------------------------------------------------------ baixar
def baixar(n):
    """Guarda a cópia crua. Site que recusar: registra o erro e para; não tenta contornar."""
    FONTES.mkdir(exist_ok=True)
    destino = FONTES / (n["id"] + extensao(n))
    pedido = urllib.request.Request(n["url"], headers={"User-Agent": AGENTE})
    with urllib.request.urlopen(pedido, timeout=180) as r:
        dados = r.read()
    minimo = 100_000 if n["id"] in ("ec-132", "lc-214", "lc-227", "decreto-12955", "res-cgibs-6") else 5_000
    if len(dados) < minimo:
        raise RuntimeError(f"{n['id']}: veio pequeno demais ({len(dados)} bytes); a fonte pode estar fora do ar")
    if n["tipo"] == "pdf" and not dados.startswith(b"%PDF"):
        raise RuntimeError(f"{n['id']}: a fonte não devolveu um PDF")
    if n["tipo"] == "html":
        # o servidor do Planalto cola no fim um código de segurança que muda a cada visita; sem tirar, o hash mudaria sem a lei mudar
        dados = re.sub(rb'<script id="f5_cspm">.*?</script>', b"", dados, flags=re.S)
    destino.write_bytes(dados)
    time.sleep(1)


# ------------------------------------------------------------------ ler HTML
# Um bloco é ("p", [(texto, tachado), ...]) ou ("t", [[celula, ...], ...]) com celula = [(texto, tachado), ...]
def limpa(trechos):
    saida = []
    for texto, tachado in trechos:
        texto = re.sub(r"\s+", " ", texto.replace("\u00ad", "").replace("\u200b", ""))
        if not texto:
            continue
        if saida and saida[-1][1] == tachado:
            saida[-1][0] = re.sub(r" +", " ", saida[-1][0] + texto)
        elif not texto.strip() and saida:
            saida[-1][0] += " "
        else:
            saida.append([texto, tachado])
    if saida:
        saida[0][0] = saida[0][0].lstrip()
        saida[-1][0] = saida[-1][0].rstrip()
    return [(t, s) for t, s in saida if t.strip()]


def e_tachado(tag):
    return tag.name in ("strike", "s", "del") or "line-through" in (tag.get("style") or "").lower()


def ler_html(caminho):
    from bs4 import BeautifulSoup, Comment, NavigableString
    sopa = BeautifulSoup(caminho.read_bytes().decode("cp1252", "replace"), "lxml")
    for t in sopa(["script", "style", "title"]):
        t.decompose()
    blocos, atual = [], []

    def fecha():
        nonlocal atual
        t = limpa(atual)
        if t:
            blocos.append(("p", t))
        atual = []

    def trechos_de(tag, tachado):
        s = []
        for f in tag.children:
            if isinstance(f, Comment):
                continue
            if isinstance(f, NavigableString):
                s.append((str(f), tachado))
            elif f.name == "br":
                s.append((" ", tachado))
            else:
                s += trechos_de(f, tachado or e_tachado(f))
                if f.name in BLOCO:
                    s.append((" ", tachado))
        return s

    def tabela(tag, tachado):
        linhas, pendentes = [], {}
        for tr in tag.find_all("tr"):
            linha, col = [], 0
            for td in tr.find_all(["td", "th"], recursive=False):
                while pendentes.get(col, 0) > 0:
                    pendentes[col] -= 1
                    linha.append([])
                    col += 1
                tt = tachado or any(e_tachado(a) for a in [td, tr])
                linha.append(limpa(trechos_de(td, tt)))
                largura = int(re.sub(r"\D", "", td.get("colspan") or "") or 1)
                altura = int(re.sub(r"\D", "", td.get("rowspan") or "") or 1)
                for k in range(largura):
                    if altura > 1:
                        pendentes[col] = altura - 1
                    if k:
                        linha.append([])
                    col += 1
            while pendentes.get(col, 0) > 0:
                pendentes[col] -= 1
                linha.append([])
                col += 1
            if any(linha):
                linhas.append(linha)
        if not linhas:
            return
        if len(linhas) == 1 or max(len(x) for x in linhas) == 1:   # tabela só de diagramação
            for x in linhas:
                for c in x:
                    if c:
                        blocos.append(("p", c))
            return
        blocos.append(("t", linhas))

    def anda(tag, tachado):
        for f in tag.children:
            if isinstance(f, Comment):
                continue
            if isinstance(f, NavigableString):
                atual.append((str(f), tachado))
            elif f.name == "br":
                atual.append((" ", tachado))
            elif f.name == "table":
                fecha()
                tabela(f, tachado or e_tachado(f))
            elif f.name in BLOCO:
                fecha()
                anda(f, tachado or e_tachado(f))
                fecha()
            else:
                anda(f, tachado or e_tachado(f))

    anda(sopa.body, False)
    fecha()
    return blocos


# ------------------------------------------------------------------ ler PDF
NOVO_PAR = re.compile(r"(Art\. ?\d|§ ?\d|Parágrafo único|[IVXLC]+(-[A-Z])? ?[-–] |[a-z]{1,2}\) |\d{1,2}(\.\d+)*\. ?[a-zà-ú]|\d{1,2}\) |"
                      r"LIVRO |TÍTULO |CAPÍTULO |Seção |Subseção |ANEXO |TABELA |[“\"]|\.{6,}|RESOLVE|Brasília,|RESOLUÇÃO CGIBS Nº \d+, DE|O COMITÊ GESTOR DO)")


def ler_pdf(caminho, pagina_inicial=1):
    import pdfplumber
    blocos, par, ultimo_fim, margem = [], [], None, 0

    def fecha():
        nonlocal par
        if par:
            texto = par[0]
            for p in par[1:]:
                texto += p if re.search(r"[a-zà-ú]-$", texto) else " " + p
            blocos.append(("p", [(re.sub(r"\s+", " ", texto).strip(), False)]))
        par = []

    with pdfplumber.open(caminho) as pdf:
        for pag in pdf.pages[pagina_inicial - 1:]:
            pag = pag.dedupe_chars()
            tabelas = [t for t in pag.find_tables() if len(t.rows) > 1 and len(t.rows[0].cells) > 1]
            caixas = [t.bbox for t in tabelas]
            fora = pag.filter(lambda o: not any(
                b[0] - 1 <= (o["x0"] + o["x1"]) / 2 <= b[2] + 1 and b[1] - 1 <= (o["top"] + o["bottom"]) / 2 <= b[3] + 1
                for b in caixas) if o["object_type"] == "char" else True)
            itens = [(l["top"], "l", l) for l in fora.extract_text_lines(return_chars=False)]
            itens += [(t.bbox[1], "t", t) for t in tabelas]
            direita = max([l["x1"] for _, k, l in itens if k == "l"], default=0)
            margem = max(margem, direita)
            for topo, tipo, x in sorted(itens, key=lambda i: i[0]):
                if tipo == "t":
                    fecha()
                    linhas = [[[(re.sub(r"\s+", " ", c or "").strip(), False)] if (c or "").strip() else [] for c in r]
                              for r in x.extract()]
                    linhas = [r for r in linhas if any(r)]
                    ant = blocos[-1] if blocos else None
                    if ant and ant[0] == "t" and len(ant[1][0]) == len(linhas[0]):
                        if linhas[0] == ant[1][0]:
                            linhas = linhas[1:]       # cabeçalho repetido na quebra de página
                        ant[1].extend(linhas)
                    else:
                        blocos.append(("t", linhas))
                    ultimo_fim = None
                    continue
                texto = x["text"].strip()
                if re.fullmatch(r"\d{1,3}", texto) and topo > pag.height * 0.9:
                    continue                          # número da página
                curta = ultimo_fim is not None and ultimo_fim < margem - 25
                citacao = par and re.search(r"(\barts?\.|\bnº|§|\b(incisos?|alíneas?|itens|caput|da|do|dos|das))$|"
                                            r"(?<!;)(?<!,) (e|ou)$", par[-1])
                if NOVO_PAR.match(texto) and not citacao:
                    fecha()
                elif curta and par and re.search(r"[.;:”]$|\((NR|Revogado)\)$", par[-1]):
                    fecha()
                par.append(texto)
                ultimo_fim = x["x1"]
    fecha()
    return blocos


# ------------------------------------------------------------------ montar
def texto_puro(b):
    return "".join(t for t, _ in b[1]) if b[0] == "p" else ""


def escapa(t):
    return t.replace("|", "\\|")


def celula(trechos):
    s = ""
    for t, tachado in trechos:
        t = escapa(t)
        nu = t.strip()
        s += t.replace(nu, f"~~{nu}~~", 1) if tachado and nu else t
    return s.strip()


def md_paragrafo(trechos):
    vivo = "".join(t for t, s in trechos if not s)
    morto = any(s for _, s in trechos)
    corpo = ""
    so_nota = not re.sub(r"\([^()]*\)|[\s.;,]", "", vivo)
    for t, s in trechos:
        nu = t.strip()
        if s and nu:
            corpo += t.replace(nu, f"~~{nu}~~" if so_nota else f"{TRECHO} ~~{nu}~~", 1)
        else:
            corpo += t
    return (f"{TACHADO} " if morto and so_nota else "") + corpo.strip()


def md_tabela(linhas):
    larg = max(len(r) for r in linhas)
    linhas = [r + [[]] * (larg - len(r)) for r in linhas]
    tudo_morto = all(s for r in linhas for c in r for _, s in c)
    s = [TABELA, ""] if tudo_morto else []
    for i, r in enumerate(linhas):
        s.append("| " + " | ".join(celula(c) for c in r) + " |")
        if i == 0:
            s.append("|" + " --- |" * larg)
    return "\n".join(s)


ROMANOS = dict(M=1000, D=500, C=100, L=50, X=10, V=5, I=1)


def romano(s):
    v = 0
    for a, b in zip(s, s[1:] + " "):
        v += -ROMANOS[a] if ROMANOS.get(b, 0) > ROMANOS[a] else ROMANOS[a]
    return v


RE_DIV = re.compile(r"(LIVRO|T[ÍI]TULO|ANEXO)\s+([IVXLC]+|ÚNICO)\b")
RE_SUB = re.compile(r"(CAP[ÍI]TULO|Seção|Subseção|SEÇÃO|SUBSEÇÃO)\s+([IVXLC]+(-[A-Z])?|ÚNIC[OA]|Únic[oa])\b")


def slug(t):
    t = unicodedata.normalize("NFD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def montar(n, blocos):
    """Devolve a lista de partes: {nome, titulo, artigos, linhas}."""
    ini = next(i for i, b in enumerate(blocos) if texto_puro(b).startswith(n["inicio"]))
    blocos = blocos[ini:]
    proprio = {}            # índice do bloco -> (num, letra)
    num = 0
    for i, b in enumerate(blocos):
        m = RE_ART.match(texto_puro(b))
        if m:
            k = int(m[1].replace(".", ""))
            if k == num + 1 and not m[2]:
                num = k
                proprio[i] = (k, None)
            elif k == num and num:
                proprio[i] = (k, m[2])
    ultimo = max((i for i, v in proprio.items() if v == (num, None)), default=0)
    com_art = [i for i, b in enumerate(blocos) if re.match(r"[“\"‘']?\s*Art\.", texto_puro(b))]

    def valido(i):
        """Cabeçalho próprio da norma = o próximo 'Art.' depois dele é artigo próprio (não texto citado)."""
        prox = next((j for j in com_art if j > i), None)
        return prox is None or prox in proprio

    partes, linhas, pilha = [], [], {}
    anexo, promulgada, altera = 0, False, False
    aberta = {"titulo": "Abertura", "linhas": linhas, "artigos": []}
    partes.append(aberta)

    def nova(titulo):
        nonlocal aberta
        aberta = {"titulo": titulo, "linhas": [], "artigos": []}
        partes.append(aberta)

    i = 0
    while i < len(blocos):
        b = blocos[i]
        t = texto_puro(b).strip()
        if b[0] == "t":
            aberta["linhas"].append(md_tabela(b[1]))
            i += 1
            continue
        if i > ultimo and re.match(r"Presidência da República", t) and not promulgada:
            promulgada = True
            nova("Partes vetadas e depois promulgadas")
            aberta["linhas"].append(md_paragrafo(b[1]))
            i += 1
            continue
        mdiv, msub = RE_DIV.match(t), RE_SUB.match(t)
        if mdiv and not promulgada:
            tipo = mdiv[1].replace("TITULO", "TÍTULO")
            ok = (i > ultimo and mdiv[2] != "ÚNICO" and romano(mdiv[2]) == anexo + 1) if tipo == "ANEXO" else (i < ultimo and valido(i))
            if ok:
                altera = False
                nome = t
                if b[1][0][1]:
                    nome = md_paragrafo(b[1])
                j = i + 1
                # o nome da divisão vem no parágrafo seguinte (nas páginas do Planalto)
                if " - " not in t and j < len(blocos) and blocos[j][0] == "p":
                    p = texto_puro(blocos[j]).strip()
                    if p and not RE_DIV.match(p) and not RE_SUB.match(p) and not re.match(r"[“\"]?Art\.|\(", p) and len(p) < 600:
                        nome += " · " + md_paragrafo(blocos[j][1])
                        i = j
                curto = f"{mdiv[1]} {mdiv[2]}"
                if tipo == "ANEXO":
                    anexo += 1
                    pilha = {"ANEXO": curto}
                    nova(nome)
                elif tipo == "LIVRO":
                    pilha = {"LIVRO": curto}
                    nova(nome)
                else:
                    so_livro = len(aberta["linhas"]) == 1 and aberta["linhas"][0].startswith("# LIVRO") or aberta.get("so_livro")
                    pilha["TÍTULO"] = curto
                    if so_livro and not aberta["artigos"]:
                        aberta["titulo"] += " / " + nome
                    else:
                        nova((pilha.get("LIVRO", "") + " / " if pilha.get("LIVRO") else "") + nome)
                aberta["curto"] = " ".join(pilha.values())
                aberta["linhas"].append(("# " if tipo != "TÍTULO" else "## ") + nome)
                i += 1
                continue
        if msub and not promulgada and i < ultimo and valido(i):
            altera = False
            nome = md_paragrafo(b[1])
            if " - " not in t and i + 1 < len(blocos) and blocos[i + 1][0] == "p":
                p = texto_puro(blocos[i + 1]).strip()
                if p and not RE_SUB.match(p) and not re.match(r"[“\"]?Art\.|\(", p) and len(p) < 400:
                    nome += " · " + md_paragrafo(blocos[i + 1][1])
                    i += 1
            aberta["linhas"].append("### " + nome)
            i += 1
            continue
        if i in proprio and not promulgada:
            k = rotulo(*proprio[i])
            if k not in aberta["artigos"]:
                aberta["artigos"].append(k)
                aberta["linhas"].append("#### " + k)
            altera = bool(re.search(r"passam? a vigorar|com as seguintes alterações", t))
            aberta["linhas"].append(md_paragrafo(b[1]))
        else:
            if i > ultimo and re.match(r"Brasília,", t):
                altera = False
            aberta["linhas"].append(("> " if altera else "") + md_paragrafo(b[1]))
        i += 1

    for q, p in enumerate(partes):
        p["nome"] = f"{q:02d}-" + (slug(p.get("curto") or p["titulo"])[:60] or "parte") + ".md"
    return partes, num


# ------------------------------------------------------------------ avisos de alteração (regulamento do IBS)
def alteracoes(dir_saida, n):
    """Lê as resoluções que alteram a norma e devolve {rótulo: [(norma, arquivo)]}."""
    achados = {}
    por_id = {x["id"]: x for x in normas()}
    for outro in n.get("alterada_por", []):
        for arq in sorted((dir_saida / outro).glob("[0-9]*.md")):
            for linha in arq.read_text("utf-8").splitlines():
                m = re.match(r"(?:> )?[“\"]?\s*" + RE_ART.pattern, linha)
                if m and linha.startswith("> "):
                    r = rotulo(int(m[1].replace(".", "")), m[2])
                    achados.setdefault(r, [])
                    if (por_id[outro]["curto"], f"../{outro}/{arq.name}") not in achados[r]:
                        achados[r].append((por_id[outro]["curto"], f"../{outro}/{arq.name}"))
    return achados


def avisar(partes, achados):
    """Põe o aviso embaixo do título do artigo alterado; artigo novo (312-A) é avisado no artigo-base."""
    usados = set()
    for p in partes:
        novas = []
        for linha in p["linhas"]:
            novas.append(linha)
            if linha.startswith("#### "):
                base = linha[5:]
                for r, onde in achados.items():
                    if r == base:
                        novas += [f"> ⚠️ ESTE ARTIGO FOI ALTERADO pela {c}. O texto abaixo é o original; a redação nova, e desde quando ela vale, está em [{a}]({a})." for c, a in onde]
                        usados.add(r)
                    elif re.sub(r"-[A-Z]$", "", r) == base:
                        novas += [f"> ⚠️ Depois deste artigo, a {c} incluiu o {r}: ver [{a}]({a})." for c, a in onde]
                        usados.add(r)
        p["linhas"] = novas
    return sorted(set(achados) - usados)


# ------------------------------------------------------------------ gravar
def gravar(n, partes, dir_saida, sha, coletado):
    pasta = dir_saida / n["id"]
    if pasta.exists():
        shutil.rmtree(pasta)
    pasta.mkdir(parents=True)
    indice = [f"# {n['nome']}", "", f"{n['assunto']}.", "",
              f"- Fonte: <{n['url']}>", f"- Forma: {n['forma']}", f"- Coletado em: {coletado}",
              f"- SHA-256 da fonte: `{sha}`", f"- **Aviso:** {AVISO}", "", "| Arquivo | Conteúdo | Artigos |", "|---|---|---|"]
    for p in partes:
        arts = p["artigos"]
        faixa = "" if not arts else arts[0] if len(arts) == 1 else f"{arts[0]} a {arts[-1]}"
        cab = ["---", f"norma: \"{n['nome']}\"", f"parte: \"{p['titulo'].replace(chr(34), chr(39))}\"", f"artigos: \"{faixa}\"",
               f"fonte: {n['url']}", f"coletado_em: {coletado}", f"forma: \"{n['forma']}\"", f"sha256_fonte: {sha}",
               f"aviso: \"{AVISO}\"", "---", ""]
        (pasta / p["nome"]).write_text("\n".join(cab) + "\n" + "\n\n".join(p["linhas"]) + "\n", "utf-8")
        indice.append(f"| [{p['nome']}]({p['nome']}) | {escapa(p['titulo'])} | {faixa} |")
    (pasta / "INDICE.md").write_text("\n".join(indice) + "\n", "utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sem-baixar", action="store_true")
    ap.add_argument("--so")
    ap.add_argument("--saida", type=Path, default=NORMAS)
    a = ap.parse_args()
    manif = a.saida / "manifesto.json"
    antigo = json.loads(manif.read_text("utf-8")) if manif.exists() else \
        json.loads((NORMAS / "manifesto.json").read_text("utf-8")) if (NORMAS / "manifesto.json").exists() else {}
    a.saida.mkdir(parents=True, exist_ok=True)
    todas = normas()
    if a.so and a.so not in {n["id"] for n in todas}:
        sys.exit(f"norma desconhecida: {a.so}")
    # quem altera vem antes de quem é alterado (o aviso depende do arquivo pronto)
    for n in sorted(todas, key=lambda x: bool(x.get("alterada_por"))):
        if a.so and n["id"] != a.so:
            continue
        if not a.sem_baixar:
            baixar(n)
        cru = FONTES / (n["id"] + extensao(n))
        sha = hashlib.sha256(cru.read_bytes()).hexdigest()
        ant = antigo.get(n["id"], {})
        # a data só muda quando a fonte muda; senão todo arquivo mudaria a cada rodada
        coletado = ant["coletado_em"] if ant.get("sha256") == sha else date.today().isoformat()
        blocos = ler_html(cru) if n["tipo"] == "html" else ler_pdf(cru, n.get("pagina_inicial", 1))
        partes, ultimo = montar(n, blocos)
        if n.get("alterada_por"):
            sobra = avisar(partes, alteracoes(a.saida, n))
            if sobra:
                sys.exit(f"{n['id']}: alteração sem artigo correspondente: {sobra}")
        gravar(n, partes, a.saida, sha, coletado)
        antigo[n["id"]] = {"nome": n["nome"], "url": n["url"], "sha256": sha, "coletado_em": coletado,
                           "ultimo_artigo": ultimo, "arquivos": len(partes)}
        print(f"{n['id']:14} {len(partes):3} arquivos  até o art. {ultimo}")
    antigo = {n["id"]: antigo[n["id"]] for n in todas if n["id"] in antigo}
    if len(antigo) == len(todas):
        linhas = ["# As normas do acervo", "", f"**Aviso:** {AVISO}", "", "| Norma | O que é | Arquivos | Artigos | Coletado em | Fonte |", "|---|---|---|---|---|---|"]
        for n in todas:
            x = antigo[n["id"]]
            linhas.append(f"| [{n['curto']}]({n['id']}/INDICE.md) | {n['assunto']} | {x['arquivos']} | 1 a {x['ultimo_artigo']} | {x['coletado_em']} | [original]({n['url']}) |")
        linhas += ["", "Como ler:", "", f"- `{TACHADO}` é texto riscado na fonte: foi trocado ou revogado.",
                   "- ⚠️ no regulamento do IBS (Resolução 6) avisa que o artigo foi alterado; o link leva à redação nova.",
                   "- Linha que começa com `>` é trecho de outra lei que esta norma altera.",
                   "- Para usar num chat de IA sem instalar nada: abra o arquivo do assunto, baixe (botão de download do GitHub) e anexe na conversa."]
        (a.saida / "README.md").write_text("\n".join(linhas) + "\n", "utf-8")
    manif.write_text(json.dumps(antigo, ensure_ascii=False, indent=2) + "\n", "utf-8")


if __name__ == "__main__":
    main()
