"""Regras que o coletor, o conferidor e a busca compartilham (só caminhos e o formato das marcas)."""
import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
FONTES = RAIZ / "fontes"          # cópia crua baixada (fora do git)
NORMAS = RAIZ / "normas"          # o acervo em Markdown
MANIFESTO = NORMAS / "manifesto.json"
AVISO = ("Não oficial. Cópia de leitura do texto publicado na fonte indicada; "
         "confira no Diário Oficial antes de usar. Não é parecer jurídico nem contábil.")
TACHADO = "[REDAÇÃO ANTERIOR, NÃO VIGENTE]"
TRECHO = "[TRECHO TACHADO NA FONTE]"
TABELA = "[TABELA TACHADA NA FONTE, NÃO VIGENTE]"
RE_ART = re.compile(r"Art\.\s*(\d[\d.]*)\s*(?:[ºª°]|o(?=[\s.-]))?\s*(?:-\s?([A-Z])(?![a-zà-ú]))?")


def normas():
    return json.loads((RAIZ / "normas.json").read_text("utf-8"))["normas"]


def rotulo(num, letra=None):
    """1 -> 'Art. 1º'; 10 -> 'Art. 10'; (7,'A') -> 'Art. 7º-A'"""
    n = f"{num}º" if num < 10 else f"{num}"
    return f"Art. {n}" + (f"-{letra}" if letra else "")


def extensao(n):
    return ".pdf" if n["tipo"] == "pdf" else ".htm"
