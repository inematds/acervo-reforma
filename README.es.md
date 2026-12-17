# Acervo da Reforma

[![Acervo da Reforma: ¿tu IA cita la ley vigente?](guia/assets/banner-es.jpg)](https://inematds.github.io/acervo-reforma/guia/es/)

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

> **Versión no oficial. Verifica el texto en el Diario Oficial de Brasil.** Copia de consulta del texto publicado en las fuentes oficiales. No constituye un dictamen jurídico ni contable.

## Qué es

**¿Tu IA cita la ley vigente o la que memorizó?** El Acervo da Reforma reúne el texto oficial de la Reforma Tributaria sobre el consumo (IBS y CBS, tributos brasileños, e Impuesto Selectivo). El texto está limpio, dividido y verificado para que tu IA pueda buscar y responder con la norma y el artículo correctos. Sirve para quienes responden consultas de clientes, tienen una empresa o administran sistemas fiscales. Las disposiciones derogadas están marcadas y un programa revisa la fuente todos los días. Es gratis y abierto. Los textos legales están en portugués, como se publicaron. Necesitas una IA que lea archivos (Claude Code o Codex) o un chat que acepte archivos adjuntos.

## 📖 Guía de uso

Guía completa, sin tecnicismos: **https://inematds.github.io/acervo-reforma/guia/es/**

- Leer los textos: [normas/README.md](normas/README.md)
- Construir desde cero: [PLAYBOOK.es.md](PLAYBOOK.es.md)

## Para empezar sin programar

Abre Claude Code o Codex en una carpeta tuya y pega lo siguiente:

```text
Lee el repositorio https://github.com/inematds/acervo-reforma (el README y el AGENTS.md). Explícame en lenguaje sencillo qué contiene y qué queda fuera. No instales ni cambies nada hasta que te dé permiso. Cuando te dé permiso, descarga el acervo en una carpeta mía y prueba la búsqueda con esta pregunta: "advogado tem redução de alíquota do IBS?" (¿los abogados tienen una alícuota reducida del IBS, un impuesto brasileño?). Los textos están en portugués: busca con los términos legales en portugués y responde en español. Después, cada vez que te pregunte sobre la reforma tributaria, busca en el acervo antes de responder y sigue las reglas del AGENTS.md. Dame la respuesta en lenguaje sencillo, la norma y el artículo, una copia del fragmento pertinente, desde cuándo se aplica la regla y el enlace a la fuente oficial. Si no encuentras la respuesta en el acervo, dilo. No respondas de memoria.
```

## Qué contiene

| Norma | Qué es | Formato |
|---|---|---|
| [EC 132/2023](normas/ec-132/INDICE.md) | Modifica la Constitución y crea el IBS y la CBS (dos tributos brasileños sobre el consumo), así como el Impuesto Selectivo | texto de la enmienda |
| [LC 214/2025](normas/lc-214/INDICE.md) | Establece los tres tributos | texto compilado por el Planalto, con la redacción anterior tachada |
| [LC 227/2026](normas/lc-227/INDICE.md) | Comité Gestor, procedimiento administrativo, ITCMD. Modifica la 214 | texto de la ley |
| [Decreto 12.955/2026](normas/decreto-12955/INDICE.md) | Reglamento de la CBS | texto compilado por el Planalto, con la redacción anterior tachada |
| [Resolución CGIBS 6/2026](normas/res-cgibs-6/INDICE.md) | Reglamento del IBS | **original**, con un aviso en los 72 artículos modificados |
| [Resoluciones CGIBS 13](normas/res-cgibs-13/INDICE.md) y [23/2026](normas/res-cgibs-23/INDICE.md) | Modifican el reglamento del IBS | texto original |

Al 17/12/2026, el Comité Gestor aún no contaba con una versión oficial del reglamento del IBS que incorporara todos los cambios. Por eso, el acervo no consolida los cambios por su cuenta: incluye un aviso en cada artículo modificado y remite a la nueva redacción.

**Fase 2 (aún no disponible):** notas técnicas de la NF-e, leyes de los estados y sus capitales, CTN, Simples Nacional, PIS/Cofins y otros actos.

## Qué se midió

Las mismas 15 preguntas, dos veces cada una, con la suscripción a Claude, el 17/12/2026. La regla de evaluación es que la respuesta debe incluir el número que figura en la ley y que el artículo citado debe contener ese número.

| Modelo | | Respuesta correcta | Artículo correcto | «No sé» | Se equivocó |
|---|---|---|---|---|---|
| Claude Sonnet 5.5 | sin el acervo | 22 de 30 | 22 | 8 | 0 |
| | con el acervo | 30 de 30 | 30 | 0 | 0 |
| Claude Haiku 5.5 | sin el acervo | 7 de 30 | 0 | 21 | 2 |
| | con el acervo | 29 de 30 | 27 | 0 | 1 |
| Claude Haiku 4.5 | sin el acervo | 0 de 30 | 0 | 30 | 0 |
| | con el acervo | 27 de 30 | 21 | 3 | 0 |

Lee estos resultados con cautela. Es una prueba pequeña que redactamos nosotros, con preguntas de respuesta breve, y la instrucción pedía responder «no sé» en vez de adivinar. El modelo más potente ya conocía el texto que se había mantenido sin cambios. Le faltaba conocer las reglas introducidas en 2026. Las preguntas, la clave de respuestas y todas las respuestas de los modelos están en [testes/](testes).

---

## El proceso, de principio a fin

| # | Paso | Comando | Quién lo hace |
|---|---|---|---|
| 1 | Elegir las normas y las direcciones oficiales | editar `normas.json` | 🧠 sesión con Nei |
| 2 | Descargar los documentos de la fuente oficial y preparar los textos | `.venv/bin/python acervo/coletar.py` | ⚙️ script |
| 3 | Comparar los textos con el original mediante otro lector | `.venv/bin/python acervo/conferir.py` → `TODAS CONFEREM` | ⚙️ script |
| 4 | Probar el verificador y el control de publicación | `.venv/bin/python -m unittest testes/test_acervo.py` → `OK` | ⚙️ script |
| 5 | Revisar la fuente todos los días y publicar solo lo aprobado | `.venv/bin/python acervo/atualizar.py --publicar` | ⚙️ temporizador `acervo-reforma.timer`, 6:40 |
| 6 | Nueva disposición en la fuente (código de salida 2 del paso 5) | incluirla en `normas.json` y volver al paso 2 | 🧠 sesión con Nei |
| 7 | Responder preguntas citando el artículo | `python3 acervo/buscar.py "tema en portugués"` | 🤖 tu IA, según las reglas de `AGENTS.md` |
| 8 | Medir con y sin el acervo | `.venv/bin/python testes/medir.py --modelo <modelo>` | 🤖 `claude -p` |
| 9 | Actualizar la guía y las traducciones | herramientas internas de INEMA, fuera de este repositorio y opcionales para usar el acervo | 🧠 sesión con Nei + 🤖 traductor |

## Instalación técnica

### Solo para hacer búsquedas

Python 3.10 o posterior, sin dependencias:

```bash
git clone https://github.com/inematds/acervo-reforma.git
cd acervo-reforma
python3 acervo/buscar.py "split payment"
python3 acervo/buscar.py --artigo 47 --norma res-cgibs-6     # muestra el texto original y la nueva redacción
python3 acervo/buscar.py --artigo 149 --norma lc-214 --com-anterior
```

### Para recopilar y verificar

También se necesita `pdftotext` (paquete `poppler-utils`). Probado en Linux (ARM64) con Python 3.12.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python acervo/coletar.py       # ~2 min. El PDF del IBS (un tributo brasileño) es el que más tarda
.venv/bin/python acervo/conferir.py
.venv/bin/python -m unittest testes/test_acervo.py
```

El recolector se identifica de forma genérica, espera 1 segundo entre solicitudes y se detiene si el sitio las rechaza. No elude bloqueos.

### Qué confirma el verificador y qué queda fuera de la verificación

- **Texto**. Contiene las mismas letras, en el mismo orden (los espacios no cuentan). En el PDF, los guiones se cuentan por separado porque `pdftotext` elimina el guion al final de la línea. Los anexos se comparan por la cantidad de letras y la numeración de los ítems.
- **Artículos**. Aparecen en orden, del 1 al último, sin omisiones ni repeticiones. Se incluyen los artículos con letra (341-F).
- **Tachado**. Las marcas corresponden exactamente a lo que aparece tachado en el original.
- **Tablas**. Se conserva la misma cantidad (en las páginas del Planalto).
- **No confirma** que la fuente sea correcta ni desde cuándo se aplica cada regla.

### Actualización diaria (temporizador)

```bash
mkdir -p ~/.config/systemd/user
cp systemd/acervo-reforma.* ~/.config/systemd/user/
systemctl --user daemon-reload && systemctl --user enable --now acervo-reforma.timer
journalctl --user -u acervo-reforma -n 40      # ver la última ejecución
systemctl --user disable --now acervo-reforma.timer   # detener
```

El servicio busca la carpeta en `~/projetos/acervo-reforma`. Si está en otra ubicación, cambia la ruta en el archivo `.service`. El código de salida 0 indica que no hubo cambios o que se aceptó el cambio. El 1 indica que se rechazó el cambio o que la fuente no está disponible, por lo que no se reemplaza nada. Si aparece `PUSH FALHOU`, el cambio se guardó localmente y queda pendiente el envío. El 2 indica que la fuente publicó un acto normativo que el acervo aún no incluye.

### Archivos

| Archivo | Para qué sirve |
|---|---|
| `normas.json` | Las normas, las direcciones oficiales y la página monitoreada |
| `acervo/coletar.py` · `conferir.py` · `atualizar.py` · `buscar.py` | Descargar y compilar · comparar · ejecutar la rutina diaria · buscar |
| `normas/` | Los textos, un índice por norma y el `manifesto.json` (fecha y hash de cada fuente) |
| `AGENTS.md` (= `CLAUDE.md`) | Las reglas que sigue la IA para responder |
| `testes/` | Pruebas automatizadas, 15 preguntas con sus respuestas correctas y los resultados obtenidos |

## Licencia

Código: MIT. El texto de las leyes y los actos oficiales no está protegido por derechos de autor (Ley 9.610/1998, art. 8º, IV).
