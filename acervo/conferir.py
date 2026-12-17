#!/usr/bin/env python3
"""Compara o acervo com o original, lendo o original por OUTRO caminho (não usa o leitor do coletor).

  python acervo/conferir.py                  confere normas/ contra fontes/
  python acervo/conferir.py --acervo DIR     confere outra pasta

HTML: tira as tags com o html.parser da biblioteca padrão. PDF: usa o pdftotext (Poppler).
Sai 0 só se tudo passar. O que cada linha afirma:
  texto      nenhuma letra sumiu, sobrou ou trocou de lugar (espaços não contam)
  artigos    os artigos da norma vão de 1 ao último, na ordem, sem falta nem repetição
  tachado    tudo o que está tachado no original está marcado no acervo, e só isso
  tabelas    mesma quantidade de tabelas de conteúdo (no PDF: listas numeradas sem furo e as mesmas letras)
  cabeçalho  cada arquivo diz norma, fonte, data, forma, hash e aviso; o hash bate com a fonte
"""
import argparse
import collections
import hashlib
import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import FONTES, NORMAS, TABELA, TACHADO, TRECHO, extensao, normas  # noqa: E402

ORD = re.compile(r"[\s\u00ad\u200b]+")


def nu(t):
    return ORD.sub("", t)


# ---------------------------------------------------------------- original
class Leitor(HTMLParser):
    """Devolve a sequência de letras do corpo e, para cada letra, se estava tachada."""
    VAZIAS = {"br", "img", "hr", "meta", "link", "input", "col", "base", "area", "wbr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.pilha, self.letras, self.marcas, self.mudo = [], [], [], 0
        self.tabelas, self.abertas = 0, []
        self.linhas = [""]

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "title"):
            self.mudo += 1
        if tag in self.VAZIAS:
            if tag == "br":
                self.linhas[-1] += " "
            return
        est = (dict(attrs).get("style") or "").lower()
        self.pilha.append((tag, tag in ("strike", "s", "del") or "line-through" in est))
        if tag in ("p", "div", "td", "table", "blockquote"):
            self.linhas.append("")
        if tag == "table":
            self.abertas.append([0, 0, 0])
        if tag == "tr" and self.abertas:
            self.abertas[-1][0] += 1
            self.abertas[-1][2] = 0
        if tag in ("td", "th") and self.abertas:
            self.abertas[-1][2] += 1
            self.abertas[-1][1] = max(self.abertas[-1][1], self.abertas[-1][2])

    def handle_endtag(self, tag):
        if tag in ("script", "style", "title") and self.mudo:
            self.mudo -= 1
        if tag == "table" and self.abertas:
            tr, td, _ = self.abertas.pop()
            self.tabelas += tr > 1 and td > 1
        for i in range(len(self.pilha) - 1, -1, -1):
            if self.pilha[i][0] == tag:
                # </p> não fecha um <strike> aberto antes dele; só a própria tag sai da pilha
                del self.pilha[i]
                break
        if tag in ("p", "div", "td", "table", "blockquote"):
            self.linhas.append("")

    def handle_data(self, d):
        if self.mudo:
            return
        self.linhas[-1] += d
        t = nu(d)
        m = any(x for _, x in self.pilha)
        self.letras.append(t)
        self.marcas.append((len(t), m))


def original_html(cru, inicio):
    leitor = Leitor()
    leitor.feed(cru.read_bytes().decode("cp1252", "replace"))
    letras = "".join(leitor.letras)
    morto = bytearray()
    for tam, m in leitor.marcas:
        morto += (b"1" if m else b"0") * tam
    corte = letras.index(nu(inicio))
    linhas = [re.sub(r"\s+", " ", x).strip() for x in leitor.linhas]
    return letras[corte:], bytes(morto[corte:]), linhas, leitor.tabelas


def original_pdf(cru, primeira, inicio, modo=()):
    t = subprocess.run(["pdftotext", *modo, "-f", str(primeira), str(cru), "-"], capture_output=True, text=True, check=True, timeout=120).stdout
    paginas = []
    for p in t.split("\f"):
        paginas.append(re.sub(r"\n\s*\d{1,3}\s*\Z", "\n", p))
    t = "\n".join(paginas)
    t = t[t.index(inicio):]
    # o carimbo da assinatura digital (traz CPF) fica fora do acervo e da comparação
    m = re.search(r"^\s*Brasília, .*$", t, re.M)
    if m and "Assinado de forma digital" in t:
        t = t[:m.start()] + re.match(r"\s*Brasília, [^.]*\d{4}\.", m[0])[0]
    return t


# ---------------------------------------------------------------- acervo
def do_acervo(pasta):
    """Tira do Markdown só o que o coletor acrescentou e devolve (linhas, erros de cabeçalho)."""
    linhas, erros = [], []
    for arq in sorted(pasta.glob("[0-9]*.md")):
        bruto = arq.read_text("utf-8")
        m = re.match(r"---\n(.*?)\n---\n", bruto, re.S)
        cab = dict(x.split(": ", 1) for x in m[1].splitlines()) if m else {}
        falta = [c for c in ("norma", "parte", "fonte", "coletado_em", "forma", "sha256_fonte", "aviso") if not cab.get(c)]
        if falta:
            erros.append(f"{arq.name}: cabeçalho sem {', '.join(falta)}")
        linhas += [(arq.name, cab.get("sha256_fonte"), x) for x in bruto[m.end() if m else 0:].splitlines() if x.strip()]
    return linhas, erros


def letras_acervo(linhas):
    letras, morto = [], bytearray()
    for _, _, x in linhas:
        if x.startswith("#### ") or x.startswith("> ⚠️") or x == TABELA or re.fullmatch(r"\|( --- \|)+", x):
            continue
        if x.startswith("|"):
            x = re.sub(r"(?<!\\)\|", " ", x).replace("\\|", "|")
        else:
            x = re.sub(r"^(#{1,3}|>) ", "", x).replace("\\|", "|")
        x = x.replace(TACHADO, "").replace(TRECHO, "").replace(" · ", " ")
        for k, pedaco in enumerate(x.split("~~")):
            p = nu(pedaco)
            letras.append(p)
            morto += (b"1" if k % 2 else b"0") * len(p)
    return "".join(letras), bytes(morto)


def primeira_diferenca(a, b):
    i = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return f"original «…{a[max(0, i - 40):i + 40]}…» × acervo «…{b[max(0, i - 40):i + 40]}…»"


def sequencia(textos):
    """Maior número alcançado contando 1, 2, 3… nas linhas que começam por 'Art. N'."""
    n = 0
    letras = []
    for t in textos:
        m = re.match(r"Art\. ?(\d[\d.]*) ?[ºª°o]? ?(?:-([A-Z])\b)?", t)
        if not m:
            continue
        k = int(m[1].rstrip(".").replace(".", ""))
        if k == n + 1 and not m[2]:
            n = k
        elif k == n and m[2] and (k, m[2]) not in letras:
            letras.append((k, m[2]))
    return n, letras


def conferir(n, acervo):
    """Devolve a lista de (item, passou, detalhe)."""
    r = []
    cru = FONTES / (n["id"] + extensao(n))
    linhas, erros = do_acervo(acervo / n["id"])
    sha = hashlib.sha256(cru.read_bytes()).hexdigest()
    ruins = {a for a, h, _ in linhas if h != sha}
    r.append(("cabeçalho", not erros and not ruins and bool(linhas), "; ".join(erros + [f"hash diferente em {a}" for a in sorted(ruins)]) or "completo, hash confere"))

    titulos = [x[5:] for _, _, x in linhas if x.startswith("#### ")]
    nums = [(int(m[1]), m[2]) for m in (re.fullmatch(r"Art\. (\d+)º?(?:-([A-Z]))?", t) for t in titulos) if m]
    tabelas_md = sum(1 for _, _, x in linhas if re.fullmatch(r"\|( --- \|)+", x))
    meu, meu_morto = letras_acervo(linhas)

    if n["tipo"] == "html":
        orig, morto, lin_orig, tabelas = original_html(cru, n["inicio"])
        igual = orig == meu
        r.append(("texto", igual, f"{len(orig):,} letras iguais, na mesma ordem" if igual else primeira_diferenca(orig, meu)))
        if igual:
            dif = sum(a != b for a, b in zip(morto, meu_morto))
            r.append(("tachado", dif == 0, f"{morto.count(b'1'):,} letras tachadas, todas marcadas" if not dif else f"{dif} letras com marca diferente"))
        else:
            r.append(("tachado", False, "não conferido: o texto não bate"))
    else:
        orig = original_pdf(cru, n.get("pagina_inicial", 1), n["inicio"])
        lin_orig = [re.sub(r"\s+", " ", x).strip() for x in orig.splitlines()]
        # a ordem das células muda entre leitores de PDF: o corpo é comparado letra a letra; as tabelas, palavra a palavra
        corte = re.search(r"^\s*ANEXO I - ", orig, re.M)
        corpo, anexo = (orig[:corte.start()], orig[corte.start():]) if corte else (orig, "")
        k = next((i for i, l in enumerate(linhas) if l[2].startswith("# ANEXO I ")), len(linhas))
        meu_corpo, _ = letras_acervo(linhas[:k])
        # o pdftotext apaga o hífen do fim da linha ("145-/A" vira "145A"): a ordem é conferida sem hífens
        # e a quantidade de hífens é conferida à parte, no modo -layout, que os mantém
        a = nu(corpo).replace("-", "")
        b = meu_corpo[meu_corpo.index(nu(n["inicio"])):]
        if nu(corpo).endswith(".") and "Brasília," in b and "Brasília," in a[-40:]:
            b = b[:b.rindex("Brasília,")] + re.match(r"Brasília,[^.]*\.", b[b.rindex("Brasília,"):])[0]
        if a == b.replace("-", ""):
            r.append(("texto", True, f"{len(a):,} letras iguais, na mesma ordem (hífens à parte)"))
        else:
            r.append(("texto", False, primeira_diferenca(a, b.replace("-", ""))))
        com_hifen = original_pdf(cru, n.get("pagina_inicial", 1), n["inicio"], ("-layout",)).count("-")
        meu_tudo = letras_acervo(linhas)[0]
        meus = meu_tudo[meu_tudo.index(nu(n["inicio"])):].count("-")
        r.append(("hífens", com_hifen == meus, f"{meus} no acervo, {com_hifen} no original"))
        if anexo:
            def palavras(t):
                return collections.Counter(nu(t).replace("-", ""))
            meu_anexo, _ = letras_acervo(linhas[k:])
            falta, sobra = palavras(anexo) - palavras(meu_anexo), palavras(meu_anexo) - palavras(anexo)
            # o original repete o cabeçalho da tabela a cada página; o acervo mostra uma vez só
            cabs = [palavras(re.sub(r"\|", "", linhas[i - 1][2])) for i in range(k, len(linhas)) if re.fullmatch(r"\|( --- \|)+", linhas[i][2])]
            resto = falta.copy()
            repetidos = 0
            for c in sorted(cabs, key=lambda c: -sum(c.values())):
                while all(resto[x] >= q for x, q in c.items()):
                    resto -= c
                    repetidos += 1
            ok = not resto and not sobra
            r.append(("texto dos anexos", ok, f"{sum(palavras(anexo).values()):,} letras; a diferença são {repetidos} cabeçalhos repetidos" if ok else f"faltam {dict(resto)}, sobram {dict(sobra)}"))
            itens = [re.match(r"\| (\d+) \|", l[2]) for l in linhas[k:]]
            seqs, ant = 0, 0
            furos = []
            for m in itens:
                if m:
                    v = int(m[1])
                    if v == 1:
                        seqs += 1
                    elif v != ant + 1:
                        furos.append(f"{ant}→{v}")
                    ant = v
            r.append(("itens das tabelas", not furos, f"{seqs} listas numeradas sem furo" if not furos else "furos: " + ", ".join(furos[:8])))
        tabelas = tabelas_md     # o PDF não declara tabela; quem confere é 'itens das tabelas'

    ult, letras = sequencia(lin_orig)
    esperado = list(range(1, ult + 1))
    simples = [k for k, l in nums if not l]
    com_letra = [(k, l) for k, l in nums if l]
    ok = simples == esperado and len(titulos) == len(set(titulos)) == len(nums) and com_letra == letras and ult > 0
    if ok:
        r.append(("artigos", True, f"1 a {ult}, na ordem" + (f", mais {len(letras)} com letra" if letras else "")))
    else:
        falta = sorted(set(esperado) - set(simples))[:10]
        rep = [t for t, q in collections.Counter(titulos).items() if q > 1][:10]
        r.append(("artigos", False, f"original vai até {ult}; faltam {falta}; repetidos {rep}; com letra {len(com_letra)}×{len(letras)}; em ordem: {simples == sorted(simples)}"))
    if n["tipo"] == "html":
        r.append(("tabelas", tabelas == tabelas_md, f"{tabelas_md} no acervo, {tabelas} no original"))
    return r


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--acervo", type=Path, default=NORMAS)
    ap.add_argument("--so")
    a = ap.parse_args()
    reprovadas = 0
    for n in normas():
        if a.so and n["id"] != a.so:
            continue
        try:
            itens = conferir(n, a.acervo)
        except Exception as e:  # falha de leitura também reprova
            itens = [("leitura", False, f"{type(e).__name__}: {e}")]
        ruim = any(not ok for _, ok, _ in itens)
        reprovadas += ruim
        print(f"{'REPROVADA' if ruim else 'confere  '}  {n['curto']}")
        for item, ok, det in itens:
            print(f"    {'ok ' if ok else 'ERRO'} {item}: {det}")
    print("\nTODAS CONFEREM" if not reprovadas else f"\n{reprovadas} NORMA(S) REPROVADA(S)")
    sys.exit(1 if reprovadas else 0)


if __name__ == "__main__":
    main()
