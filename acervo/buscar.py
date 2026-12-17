#!/usr/bin/env python3
"""Busca no acervo. Só usa a biblioteca padrão do Python.

  python acervo/buscar.py "split payment"              artigos que mais combinam com as palavras
  python acervo/buscar.py --artigo 47 --norma lc-214   o artigo inteiro
  python acervo/buscar.py cashback gás --norma decreto-12955 -n 5
  python acervo/buscar.py crédito --com-anterior       inclui a redação antiga (tachada)
"""
import argparse
import math
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import NORMAS, RE_ART, TACHADO, normas, rotulo  # noqa: E402

VAZIAS = set("a o as os de da do das dos e em no na nos nas para por com que se um uma ao aos à às ou qual quais quando como "
             "é são ser foi the me sobre pela pelo quanto tem há".split())


def chao(t):
    return unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode()


def radical(p):
    """Corte simples de plural e flexão: 'alíquotas' e 'alíquota' viram o mesmo radical."""
    p = chao(p)
    return p if p.isdigit() else p[:-1][:7] if len(p) > 4 and p.endswith("s") else p[:7]


VAZIAS_R = {radical(v) for v in VAZIAS}


def palavras(t):
    return [r for r in (radical(p) for p in re.findall(r"[0-9A-Za-zÀ-ÿ]+", t)) if r not in VAZIAS_R and len(r) > 1 or r.isdigit()]


def trechos(so=None):
    """Um trecho por artigo (e por artigo reescrito); anexos e aberturas entram inteiros."""
    for n in normas():
        if so and n["id"] != so:
            continue
        for arq in sorted((NORMAS / n["id"]).glob("[0-9]*.md")):
            texto = arq.read_text("utf-8").split("\n---\n", 1)[1]
            parte = re.search(r'^parte: "(.*)"$', arq.read_text("utf-8"), re.M)[1]
            atual, secao, linhas = parte, "", []
            def sai():
                corpo = "\n".join(x for x in linhas if x.strip())
                return (n, arq, atual, secao_do, corpo) if corpo else None
            secao_do = ""
            for x in texto.splitlines():
                if x.startswith("#### "):
                    s = sai()
                    if s:
                        yield s
                    atual, linhas, secao_do = x[5:], [], secao
                elif x.startswith("> ") and (m := re.match(r"> [“\"‘']?\s*" + RE_ART.pattern, x)):
                    # artigo de outra norma, reescrito por esta: vira um trecho próprio
                    s = sai()
                    if s:
                        yield s
                    dono = atual.split(" → ")[0]
                    atual, linhas, secao_do = f"{dono} → nova redação do {rotulo(int(m[1].replace('.', '')), m[2])}", [x], secao
                elif re.match(r"#{1,3} ", x):
                    secao = x.lstrip("# ")
                    if atual == parte:
                        linhas.append(x.lstrip("# "))
                else:
                    linhas.append(x)
            s = sai()
            if s:
                yield s


def sem_anterior(corpo):
    return "\n".join(x for x in corpo.splitlines() if TACHADO not in x)


def mostra(n, arq, nome, secao, corpo, limite):
    print(f"=== {n['curto']} · {nome}" + (f" · {secao}" if secao else ""))
    print(f"    arquivo: {arq.relative_to(NORMAS.parent)}\n    fonte: {n['url']}")
    print(corpo if not limite or len(corpo) <= limite else corpo[:limite] + f"\n[… corte em {limite} letras; veja inteiro com --artigo]")
    print()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("termos", nargs="*")
    ap.add_argument("--artigo")
    ap.add_argument("--norma", choices=[n["id"] for n in normas()])
    ap.add_argument("-n", type=int, default=4)
    ap.add_argument("--limite", type=int, default=3500, help="letras por resultado; 0 = sem corte")
    ap.add_argument("--com-anterior", action="store_true", help="mostra também a redação que não vale mais")
    a = ap.parse_args()
    limpar = (lambda c: c) if a.com_anterior else sem_anterior
    todos = [(n, f, nome, s, limpar(c)) for n, f, nome, s, c in trechos(a.norma)]
    if a.artigo:
        m = re.fullmatch(r"(?:art\.?\s*)?(\d[\d.]*)\s*[ºo°]?\s*-?\s*([A-Za-z])?", a.artigo.strip(), re.I)
        if not m:
            sys.exit("Escreva o artigo assim: 47 ou 341-F")
        alvo = rotulo(int(m[1].replace(".", "")), m[2].upper() if m[2] else None)
        achou = [t for t in todos if t[2] == alvo]
        for t in achou:
            mostra(*t, 0)
            for outra in t[0].get("alterada_por", []):      # regulamento do IBS: mostra junto a redação nova
                for novo in trechos(outra):
                    if novo[2].endswith(f"→ nova redação do {alvo}"):
                        mostra(*novo, 0)
        sys.exit(0 if achou else f"{alvo} não existe" + (f" em {a.norma}" if a.norma else " no acervo"))
    busca = set(palavras(" ".join(a.termos)))
    if not busca:
        ap.error("diga o que procurar, ou use --artigo")
    sacos = [(t, palavras(t[2] + " " + t[3] + " " + t[4])) for t in todos]
    media = sum(len(s) for _, s in sacos) / len(sacos)
    df = {p: sum(p in set(s) for _, s in sacos) for p in busca}
    notas = []
    for t, s in sacos:
        nota = 0
        cab = set(palavras(t[3]))
        for p in busca:
            f = s.count(p)
            if f:
                idf = math.log(1 + (len(sacos) - df[p] + .5) / (df[p] + .5))
                nota += idf * (f * 2.2 / (f + 1.2 * (.25 + .75 * len(s) / media)) + (1 if p in cab else 0))
        if nota:
            notas.append((nota, t))
    notas.sort(key=lambda x: -x[0])
    if not notas:
        sys.exit("Nada encontrado. Tente outras palavras.")
    for _, t in notas[:a.n]:
        mostra(*t, a.limite)


if __name__ == "__main__":
    main()
