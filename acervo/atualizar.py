#!/usr/bin/env python3
"""Vê se a fonte oficial mudou e só troca o acervo se o conferidor aprovar.

  python acervo/atualizar.py               monta numa pasta à parte, confere e, se passar, troca normas/
  python acervo/atualizar.py --commit      idem e grava um commit com o que mudou
  python acervo/atualizar.py --publicar    idem e envia (git push)

Sai 0 = sem mudança ou mudança aceita; 1 = reprovado ou fonte fora do ar (nada é trocado);
2 = tudo certo, mas a fonte publicou um ato que o acervo ainda não tem (incluir em normas.json).
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import NORMAS, RAIZ  # noqa: E402

AQUI = Path(__file__).resolve().parent


def roda(*cmd, **k):
    return subprocess.run([str(c) for c in cmd], cwd=RAIZ, text=True, capture_output=True, timeout=1800, **k)


def vigiar():
    """Avisa quando a página oficial ganha um arquivo que o acervo ainda não conhece."""
    dados = json.loads((RAIZ / "normas.json").read_text("utf-8"))
    conhecidos = {n["url"].split("/")[-1] for n in dados["normas"]} | set(dados.get("ignorar", []))
    novos = []
    for v in dados.get("vigiar", []):
        pedido = urllib.request.Request(v["url"], headers={"User-Agent": "Mozilla/5.0 (compatible; acervo-coletor/1.0)"})
        with urllib.request.urlopen(pedido, timeout=60) as r:
            html = r.read().decode("utf-8", "replace")
        achados = sorted(set(re.findall(v["padrao"], html)))
        if not achados:
            novos.append(f"{v['nome']}: a página não lista mais nenhum PDF; conferir à mão em {v['url']}")
        novos += [f"{v['nome']}: {a}" for a in achados if a.split("/")[-1] not in conhecidos]
    return novos


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sem-baixar", action="store_true")
    ap.add_argument("--commit", action="store_true")
    ap.add_argument("--publicar", action="store_true")
    a = ap.parse_args()
    if (a.commit or a.publicar) and roda("git", "status", "--porcelain", "--", "normas").stdout.strip():
        sys.exit("normas/ tem mudança sem commit; resolva antes de atualizar")
    novos = []
    if not a.sem_baixar:
        try:
            novos = vigiar()
        except OSError as e:
            print(f"aviso: não deu para ver a lista de regulamentos ({e})")
    with tempfile.TemporaryDirectory(prefix="acervo-") as tmp:
        tmp = Path(tmp) / "normas"
        r = roda(sys.executable, AQUI / "coletar.py", "--saida", tmp, *(["--sem-baixar"] if a.sem_baixar else []))
        if r.returncode:
            print(r.stdout + r.stderr[-1500:])
            sys.exit("COLETA FALHOU: o acervo publicado não foi tocado")
        r = roda(sys.executable, AQUI / "conferir.py", "--acervo", tmp)
        print(r.stdout)
        if r.returncode:
            sys.exit("CONFERIDOR REPROVOU: o acervo publicado não foi tocado")
        shutil.rmtree(NORMAS, ignore_errors=True)
        shutil.copytree(tmp, NORMAS)
    for x in novos:
        print(f"NOVO NA FONTE, fora do acervo: {x}")
    mudou = roda("git", "status", "--porcelain", "--", "normas").stdout.strip()
    if not mudou:
        print("Sem mudança na fonte.")
    else:
        print("MUDOU:\n" + roda("git", "diff", "--stat", "--", "normas").stdout)
        if a.commit or a.publicar:
            ids = sorted({x.split("normas/")[1].split("/")[0] for x in mudou.splitlines() if x.count("/") > 1})
            roda("git", "add", "--", "normas", check=True)
            roda("git", "commit", "-m", "acervo: a fonte oficial mudou (" + (", ".join(ids) or "manifesto") + ")", "--", "normas", check=True)
            print("commit feito; veja com: git show --stat")
    if a.publicar:
        r = roda("git", "push")
        if r.returncode:
            sys.exit("PUSH FALHOU: " + r.stderr[-500:])
    if novos:
        sys.exit(2)


if __name__ == "__main__":
    main()
