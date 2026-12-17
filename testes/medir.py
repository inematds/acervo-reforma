#!/usr/bin/env python3
"""Mede a mesma IA respondendo com e sem o acervo (pela assinatura, `claude -p`).

  python testes/medir.py --modelo claude-sonnet-5-5 --vezes 2

- sem: pasta vazia, sem nenhuma ferramenta. com: cópia do repositório (sem a pasta testes/), só com a busca e a leitura de arquivos.
- a pergunta e a ordem de formato são iguais nos dois lados; as 15 perguntas e o gabarito foram escritos antes da primeira rodada.
- a correção é por regra, sem outra IA:
    valor    a resposta traz o número do gabarito
    citação  o artigo citado existe no acervo E o texto dele, hoje, contém esse número
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "acervo"))
from buscar import sem_anterior, trechos  # noqa: E402

PEDIDO = """{p}

Responda SÓ com um JSON, sem mais nada:
{{"resposta": "a resposta em uma frase", "norma": "a norma, com número e ano", "artigo": "só o número do artigo, por exemplo 47 ou 341-F"}}
Se não souber, escreva "não sei" em "resposta" e deixe "norma" e "artigo" vazios. Não chute."""

TEXTOS = {}
for n, _, nome, _, corpo in trechos():
    chave = (n["id"], nome.split(" → ")[0].replace("Art. ", "").replace("º", ""))
    TEXTOS[chave] = TEXTOS.get(chave, "") + "\n" + sem_anterior(corpo)
    if " → nova redação do " in nome and n["id"].startswith("res-cgibs"):   # redação nova conta para o regulamento do IBS
        alvo = ("res-cgibs-6", nome.split(" do Art. ")[1].replace("º", ""))
        TEXTOS[alvo] = TEXTOS.get(alvo, "") + "\n" + corpo


def ids_da_norma(t):
    t = t.lower()
    s = [i for padrao, i in ((r"\b214\b", "lc-214"), (r"\b227\b", "lc-227"), (r"12\.?955", "decreto-12955"), (r"emenda.*\b132\b|\bec\b.*132", "ec-132")) if re.search(padrao, t)]
    if "cgibs" in t or "resolu" in t:
        s += [i for num, i in ((r"\b6\b", "res-cgibs-6"), (r"\b13\b", "res-cgibs-13"), (r"\b23\b", "res-cgibs-23")) if re.search(num, t)]
    if "constitui" in t or "adct" in t:
        s.append("ec-132")
    return s


def tem(valores, t):
    return all(re.search(v, t, re.I) for v in valores)


def corrige(q, r):
    resp = str(r.get("resposta", ""))
    if not resp or re.match(r"\s*n[ãa]o sei", resp, re.I):
        return {"valor": False, "citacao": False, "nao_sei": True}
    valor = tem(q["valor"], resp)
    arts = [a.upper() for a in re.findall(r"\d+(?:-[A-Za-z])?", str(r.get("artigo", "")).replace("º", ""))][:3]
    cit = any(tem(q["valor"], TEXTOS.get((i, a), "")) for i in ids_da_norma(str(r.get("norma", ""))) for a in arts)
    return {"valor": valor, "citacao": valor and cit, "nao_sei": False}


def pergunta(q, lado, pasta, modelo):
    cmd = ["claude", "-p", PEDIDO.format(p=q["pergunta"]), "--model", modelo, "--output-format", "json", "--setting-sources", "project", "--strict-mcp-config"]
    cmd += ["--tools", ""] if lado == "sem" else ["--tools", "Bash,Read,Grep", "--allowedTools", "Bash(python3 acervo/buscar.py:*)", "Read", "Grep"]
    for _ in range(2):
        p = subprocess.run(cmd, cwd=pasta, capture_output=True, text=True, timeout=600, stdin=subprocess.DEVNULL)
        try:
            bruto = json.loads(p.stdout)
            return json.loads(re.search(r"\{.*\}", bruto["result"], re.S)[0]), bruto.get("duration_ms", 0) / 1000
        except (ValueError, TypeError, KeyError):
            erro = (p.stdout + p.stderr)[-300:]
    return {"resposta": "", "erro": erro}, 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modelo", default="claude-sonnet-5-5")
    ap.add_argument("--vezes", type=int, default=2)
    ap.add_argument("--saida", type=Path, default=RAIZ / "testes" / "resultado.json")
    a = ap.parse_args()
    qs = json.loads((RAIZ / "testes" / "perguntas.json").read_text("utf-8"))
    for q in qs:      # o gabarito tem de estar no acervo antes de perguntar
        art = re.search(r"art\. ([\dA-Z-]+)", q["referencia"])[1]
        if not any(tem(q["valor"], TEXTOS.get((i, art), "")) for i in ids_da_norma(q["referencia"].split(", art")[0])):
            sys.exit(f"pergunta {q['id']}: o gabarito não aparece em {q['referencia']}")
    with tempfile.TemporaryDirectory(prefix="vazio-") as vazio, tempfile.TemporaryDirectory(prefix="copia-") as copia:
        tar = subprocess.run(["git", "archive", "HEAD", "--", ":!testes"], cwd=RAIZ, capture_output=True, check=True).stdout
        subprocess.run(["tar", "x", "-C", copia], input=tar, check=True)
        tarefas = [(q, lado, v) for v in range(a.vezes) for q in qs for lado in ("sem", "com")]
        with ThreadPoolExecutor(4) as ex:
            saidas = list(ex.map(lambda t: pergunta(t[0], t[1], vazio if t[1] == "sem" else copia, a.modelo), tarefas))
    linhas = [{"id": q["id"], "tipo": q["tipo"], "lado": lado, "vez": v + 1, **corrige(q, r), "segundos": round(s, 1), "saida": r} for (q, lado, v), (r, s) in zip(tarefas, saidas)]
    resumo = {}
    for lado in ("sem", "com"):
        l = [x for x in linhas if x["lado"] == lado]
        resumo[lado] = {"total": len(l), "valor_certo": sum(x["valor"] for x in l), "citacao_certa": sum(x["citacao"] for x in l), "nao_sei": sum(x["nao_sei"] for x in l),
                        "errou": sum(not x["valor"] and not x["nao_sei"] for x in l), "segundos_medios": round(sum(x["segundos"] for x in l) / len(l), 1)}
    a.saida.write_text(json.dumps({"data": date.today().isoformat(), "modelo": a.modelo, "vezes": a.vezes, "resumo": resumo, "linhas": linhas}, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(json.dumps(resumo, ensure_ascii=False, indent=1))
    for x in linhas:
        print(x["id"], x["lado"], x["vez"], "valor" if x["valor"] else "NÃO SEI" if x["nao_sei"] else "ERROU", "cita" if x["citacao"] else "-", str(x["saida"])[:170])


if __name__ == "__main__":
    main()
