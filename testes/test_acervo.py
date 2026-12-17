"""Testes do conferidor, da montagem e do portão. Rodar: python -m unittest -v testes/test_acervo.py"""
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "acervo"))
import coletar  # noqa: E402
import conferir  # noqa: E402
from comum import NORMAS, TACHADO, normas  # noqa: E402


def norma(i):
    return next(n for n in normas() if n["id"] == i)


class Conferidor(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        for i in ("lc-227", "decreto-12955", "res-cgibs-6"):
            shutil.copytree(NORMAS / i, self.tmp / i)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def mexe(self, i, padrao, troca):
        """Troca a primeira ocorrência em qualquer arquivo da norma."""
        for f in sorted((self.tmp / i).glob("[0-9]*.md")):
            t = f.read_text("utf-8")
            cab, corpo = t.split("\n---\n", 1)
            novo, q = re.subn(padrao, troca, corpo, count=1, flags=re.S)
            if q:
                f.write_text(cab + "\n---\n" + novo, "utf-8")
                return
        self.fail("padrão não achado")

    def erros(self, i):
        return {item for item, ok, _ in conferir.conferir(norma(i), self.tmp) if not ok}

    def test_certa(self):
        self.assertEqual(self.erros("lc-227"), set())
        self.assertEqual(self.erros("decreto-12955"), set())

    def test_certa_escrita_de_outro_jeito(self):
        """Quebra de linha e espaço a mais não mudam o texto: tem de passar."""
        f = self.tmp / "lc-227" / "01-livro-i-titulo-i.md"
        t = f.read_text("utf-8")
        cab, corpo = t.split("\n---\n", 1)
        f.write_text(cab + "\n---\n" + corpo.replace("\n\n", "\n\n\n").replace(", ", ",  "), "utf-8")
        self.assertEqual(self.erros("lc-227"), set())

    def test_artigo_sumiu(self):
        self.mexe("lc-227", r"#### Art\. 12\n.*?(?=#### Art\. 13\n)", "")
        self.assertLessEqual({"texto", "artigos"}, self.erros("lc-227"))

    def test_artigo_duplicado(self):
        self.mexe("lc-227", r"(#### Art\. 12\n.*?)(?=#### Art\. 13\n)", r"\1\1")
        self.assertLessEqual({"texto", "artigos"}, self.erros("lc-227"))

    def test_uma_palavra_trocada(self):
        self.mexe("decreto-12955", r"sessenta por cento", "setenta por cento")
        self.assertIn("texto", self.erros("decreto-12955"))

    def test_revogado_passando_por_vigente(self):
        self.mexe("decreto-12955", re.escape(TACHADO) + r" ~~([^~]+)~~", r"\1")
        self.assertEqual(self.erros("decreto-12955"), {"tachado"})

    def test_tabela_sumiu(self):
        self.mexe("decreto-12955", r"\n\| .*?\n\n", "\n\n")
        self.assertLessEqual({"texto", "tabelas"}, self.erros("decreto-12955"))

    def test_pdf_linha_de_tabela_sumiu(self):
        self.mexe("res-cgibs-6", r"\| 3 \| Capítulo 01[^\n]*\n", "")
        self.assertLessEqual({"itens das tabelas"}, self.erros("res-cgibs-6"))

    def test_hash_velho(self):
        f = next((self.tmp / "lc-227").glob("01*.md"))
        f.write_text(re.sub(r"sha256_fonte: \w+", "sha256_fonte: 0", f.read_text("utf-8")), "utf-8")
        self.assertEqual(self.erros("lc-227"), {"cabeçalho"})


class Montagem(unittest.TestCase):
    def test_tachado_inteiro_e_parcial(self):
        self.assertEqual(coletar.md_paragrafo([("I - velho;", True), (" (Revogado)", False)]), f"{TACHADO} ~~I - velho;~~ (Revogado)")
        self.assertNotIn(TACHADO, coletar.md_paragrafo([("I - vale ", False), ("isto não", True)]))

    def test_artigo_citado_nao_vira_artigo_da_norma(self):
        b = [("p", [(t, False)]) for t in ("LEI X", "Art. 1º A Lei Y passa a vigorar com as seguintes alterações:", "“Art. 2º Texto da Lei Y.” (NR)", "Art. 2º Esta Lei entra em vigor hoje.")]
        partes, ultimo = coletar.montar({"inicio": "LEI X"}, b)
        linhas = [x for p in partes for x in p["linhas"]]
        self.assertEqual(ultimo, 2)
        self.assertIn("> “Art. 2º Texto da Lei Y.” (NR)", linhas)
        self.assertEqual([x for x in linhas if x.startswith("####")], ["#### Art. 1º", "#### Art. 2º"])

    def test_avisos_do_regulamento_do_ibs(self):
        """Todo artigo que as Resoluções 13 e 23 alteram tem aviso no texto original."""
        tudo = "\n".join(f.read_text("utf-8") for f in (NORMAS / "res-cgibs-6").glob("[0-9]*.md"))
        for art, res in (("5º", 23), ("47", 23), ("617", 13)):
            bloco = re.search(rf"#### Art\. {art}\n(.*?)(?=\n####|\Z)", tudo, re.S)[1]
            self.assertIn(f"ALTERADO pela Resolução CGIBS {res}/2026", bloco)
        bloco = re.search(r"#### Art\. 312\n(.*?)(?=\n####|\Z)", tudo, re.S)[1]
        self.assertIn("incluiu o Art. 312-A", bloco)


class Portao(unittest.TestCase):
    """O atualizador roda numa cópia do projeto só com a LC 227, uma vez sadio e uma vez com o coletor estragado."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        for d in ("acervo", "fontes", "normas"):
            shutil.copytree(RAIZ / d, self.tmp / d, ignore=lambda p, nomes: [x for x in nomes if x == "__pycache__" or (d != "acervo" and x[:2] in ("ec", "lc", "de", "re") and "lc-227" not in x)])
        import json
        n = json.loads((RAIZ / "normas.json").read_text("utf-8"))
        (self.tmp / "normas.json").write_text(json.dumps({"normas": [x for x in n["normas"] if x["id"] == "lc-227"]}), "utf-8")
        self.git("init", "-q")
        self.git("add", "normas")
        self.git("commit", "-qm", "base")
        self.roda()                         # acerta o manifesto da cópia (só uma norma)
        self.base = self.git("rev-parse", "HEAD").stdout

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def git(self, *a):
        return subprocess.run(["git", "-c", "user.name=teste", "-c", "user.email=teste@exemplo.invalid", *a], cwd=self.tmp, capture_output=True, text=True)

    def roda(self):
        self.git("config", "user.name", "teste")
        self.git("config", "user.email", "teste@exemplo.invalid")
        return subprocess.run([sys.executable, self.tmp / "acervo/atualizar.py", "--sem-baixar", "--commit"], capture_output=True, text=True)

    def test_sem_mudanca_nao_gera_commit(self):
        r = self.roda()
        self.assertEqual((r.returncode, "Sem mudança" in r.stdout), (0, True), r.stdout + r.stderr)
        self.assertEqual(self.git("rev-parse", "HEAD").stdout, self.base)

    def test_reprovado_nao_troca_nem_commita(self):
        f = self.tmp / "acervo/coletar.py"
        f.write_text(f.read_text("utf-8").replace("    blocos = blocos[ini:]\n", "    blocos = blocos[ini:]\n    del blocos[200]\n"), "utf-8")
        r = self.roda()
        self.assertEqual((r.returncode, "REPROVOU" in r.stderr), (1, True), r.stdout + r.stderr)
        self.assertEqual(self.git("rev-parse", "HEAD").stdout, self.base)
        self.assertEqual(self.git("status", "--porcelain", "normas").stdout, "")


class Busca(unittest.TestCase):
    def busca(self, *a):
        return subprocess.run([sys.executable, RAIZ / "acervo/buscar.py", *a], capture_output=True, text=True)

    def test_artigo_mostra_redacao_nova(self):
        s = self.busca("--artigo", "617", "--norma", "res-cgibs-6").stdout
        self.assertIn("FOI ALTERADO", s)
        self.assertIn("nova redação do Art. 617", s)

    def test_tachado_so_aparece_se_pedir(self):
        self.assertNotIn(TACHADO, self.busca("--artigo", "440", "--norma", "lc-214").stdout)
        self.assertIn(TACHADO, self.busca("--artigo", "440", "--norma", "lc-214", "--com-anterior").stdout)

    def test_artigo_que_nao_existe(self):
        r = self.busca("--artigo", "999")
        self.assertEqual((r.returncode, "não existe" in r.stderr), (1, True))


if __name__ == "__main__":
    unittest.main()
