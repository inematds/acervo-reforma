# Playbook: construir el Acervo da Reforma desde cero

> **No oficial. Consulta el Diario Oficial de Brasil.** Este manual explica cómo crear una copia para consulta. No constituye un dictamen jurídico ni contable.

## 1. Lo que vas a construir

Una carpeta con el texto oficial de la Reforma Tributaria, dividido y verificado, donde tu IA busca antes de responder. Al final tendrás 7 normas en 120 archivos, una búsqueda por tema y por artículo, una herramienta de verificación que bloquea las copias con errores y una rutina diaria que vuelve a consultar la fuente.

```mermaid
flowchart LR
  A[normas.json<br>direcciones oficiales] --> B[coletar.py<br>descarga y organiza]
  B --> C{conferir.py<br>¿coincide con el original?}
  C -- sí --> D[normas/<br>publicado en git]
  C -- no --> E[se conserva la copia anterior]
  D --> F[buscar.py + AGENTS.md<br>la IA responde con el artículo]
  G[temporizador diario<br>atualizar.py] --> B
```

## 2. Antes de empezar

| Qué necesitas | Para qué | Costo (17/12/2026) |
|---|---|---|
| Linux con Python 3.12 y git | ejecutar los programas | gratis |
| `pdftotext` (paquete `poppler-utils`) | segundo lector de los PDF | gratis |
| Claude Code o Codex | construir y luego hacer preguntas | la suscripción que ya tienes |
| Unos 50 MB libres, sin contar las bibliotecas | fuentes y textos | — |

En Ubuntu, instala lo que falte con `sudo apt install git poppler-utils python3-venv` y verifica la instalación con `pdftotext -v`. Se probó en Ubuntu con Python 3.12.3. No se probó en Windows ni en Mac. La búsqueda solo usa la biblioteca estándar de Python. El recolector usa las bibliotecas adicionales.

## 3. El árbol final

```text
acervo-reforma/
├── normas.json            qué normas y de qué dirección oficial
├── requirements.txt       las 3 bibliotecas del recolector
├── AGENTS.md              las reglas que sigue la IA (CLAUDE.md apunta a este archivo)
├── acervo/
│   ├── comum.py           rutas y formato de las marcas
│   ├── coletar.py         descarga y arma los textos
│   ├── conferir.py        compara con el original mediante otro lector
│   ├── atualizar.py       la rutina diaria
│   └── buscar.py          la búsqueda por tema y por artículo
├── fontes/                copia sin procesar de lo descargado (fuera de git)
├── normas/                el acervo: un índice por norma y el manifesto.json
├── testes/                pruebas automáticas, 15 preguntas y los resultados
└── systemd/               la programación de tareas
```

## 4. Paso a paso

Hay dos opciones:

- **Usar lo que ya está listo:** clona el repositorio y ejecuta los comandos de los pasos 1, 3, 4, 6 y 7. Omite las instrucciones 🤖.
- **Construirlo por tu cuenta o adaptarlo a otra ley:** empieza con una carpeta vacía y sigue todos los pasos. En cada uno, pega la instrucción 🤖 en Claude Code o en Codex, con la herramienta abierta en esa carpeta. Si un programa da un resultado distinto del esperado, compáralo con el del repositorio. Cada paso incluye el enlace.

Tres términos que aparecen con frecuencia. El **hash** es la huella digital del archivo y cambia si se modifica una sola letra. El **manifiesto** (`normas/manifesto.json`) es la lista con la fecha y el hash de cada fuente. La **página monitoreada** es la del Comité Gestor, donde la rutina busca nuevas disposiciones.

### Paso 1 · Preparar la carpeta

**Quién lo hace:** 🧠 tú

```bash
git clone https://github.com/inematds/acervo-reforma && cd acervo-reforma
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

Si vas a construirlo desde cero, sustituye la primera línea por lo siguiente y luego ejecuta la segunda:

```bash
mkdir acervo-reforma && cd acervo-reforma && git init -b main
mkdir acervo testes systemd
printf 'beautifulsoup4==4.15.0\nlxml==6.2.1\npdfplumber==0.11.11\n' > requirements.txt
printf '.venv/\n__pycache__/\nfontes/\n' > .gitignore
```

**Verifica:** `.venv/bin/python -c "import bs4, lxml, pdfplumber; print('ok')"` → `ok`

### Paso 2 · Indicar qué normas se incluyen

**Quién lo hace:** 🧠 tú, verificando el número y la fecha en la fuente oficial

Cada norma corresponde a una entrada en `normas.json`:

```json
{"id": "lc-214", "nome": "Lei Complementar nº 214, de 16 de janeiro de 2025", "curto": "LC 214/2025",
 "assunto": "Institui o IBS, a CBS e o Imposto Seletivo", "tipo": "html",
 "forma": "compilado pelo Planalto, com a redação anterior tachada",
 "url": "https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp214.htm", "inicio": "LEI COMPLEMENTAR Nº 214"}
```

`tipo` es `html` (Planalto) o `pdf` (Comité Gestor del IBS). `inicio` indica la primera línea de la norma. Se omite todo lo anterior, como el menú del sitio. Los campos opcionales son los siguientes:

- `pagina_inicial` indica en qué página del PDF comienza la norma (el PDF del reglamento del IBS empieza con el índice).
- `alterada_por` contiene los `id` de las normas que modificaron esta, cuando no existe una versión oficial que reúna los cambios.
- `vigiar` e `ignorar`, al final del archivo, indican la página donde la rutina busca nuevas disposiciones y qué archivos de esa página debe omitir.

Copia el [normas.json](normas.json) del repositorio a tu carpeta. Si vas a trabajar con otra ley, reemplaza las entradas.

**Verifica:** `python3 -c "import json; print(len(json.load(open('normas.json'))['normas']))"` → `7`

### Paso 3 · Descargar y preparar la copia

**Quién lo hace:** ⚙️ `acervo/coletar.py` (~500 líneas, [en el repositorio](acervo/coletar.py))

🤖 La instrucción, si vas a construirlo:

```text
Escribe acervo/comum.py y acervo/coletar.py. En comum.py guarda únicamente lo que comparten los programas: las rutas (normas/, fontes/, manifiesto), el texto del aviso de que la copia no es oficial, las marcas de texto tachado y la lógica para leer normas.json. El programa coletar.py lee normas.json, descarga cada norma SOLO desde la dirección oficial indicada allí, guarda la copia original en fontes/ y escribe el texto en Markdown en normas/<id>/. Para las leyes extensas, genera un archivo por título o libro y un INDICE.md. Cada archivo comienza con la norma, la parte, los artículos, la fuente, la fecha de recopilación, la forma, el hash de la fuente y el aviso de que la copia no es oficial. Convierte cada artículo de la norma en un encabezado "#### Art. N". Si aparece entre comillas un artículo de otra ley, marca la línea con ">" para distinguir la cita. Conserva el tachado del texto que aparece tachado en la fuente y añade la marca [REDAÇÃO ANTERIOR, NÃO VIGENTE]. Conserva las tablas y los anexos. En los PDF, empieza en pagina_inicial. Si una norma tiene alterada_por, añade a cada artículo modificado una línea "> ⚠️" que indique qué norma lo modificó y apunte al archivo con la nueva redacción. No consolides los textos por tu cuenta. Guarda en normas/manifesto.json la URL, el hash, la fecha, el último artículo y la cantidad de archivos de cada norma. Actualiza la fecha solo si cambia el hash. Antes de calcularlo, elimina siempre el código que el Planalto cambia en cada visita. Opciones: --sem-baixar, --so <id> y --saida <pasta>. Al final, imprime una línea por norma con este formato: "lc-214  43 arquivos  até o art. 544". Identifícate de forma genérica, espera 1 segundo entre solicitudes y detente si el sitio rechaza la solicitud. No eludas ningún bloqueo.
```

```bash
.venv/bin/python acervo/coletar.py
```

Tarda de 2 a 3 minutos. Hazlo antes del paso 4. La carpeta `fontes/` se genera en este paso y el verificador rechaza todas las normas si falta.

**Verifica:** la salida muestra una línea por norma, entre ellas `lc-214  43 arquivos  até o art. 544`.

### Paso 4 · Verificar con otro lector

**Quién lo hace:** ⚙️ `acervo/conferir.py` ([en el repositorio](acervo/conferir.py))

La verificación debe ser independiente de la preparación de la copia. Si ambas usan el mismo lector, pueden repetir el mismo error.

🤖 La instrucción:

```text
Escribe acervo/conferir.py. Debe comparar normas/ con fontes/ leyendo el original por OTRA vía: html.parser de la biblioteca estándar para HTML y pdftotext para PDF. Del proyecto importa únicamente comum.py, nada del recolector. Rechaza la copia si falta, sobra o cambia de lugar alguna letra, si los artículos no van del 1 al último en orden y sin saltos ni repeticiones, si falta la marca de un fragmento tachado en el original o se añade donde no corresponde, si cambia la cantidad de tablas, si falta un campo en el encabezado o si el hash no coincide. Indica en una línea por elemento qué verificaste. Termina con la línea "TODAS CONFEREM" y el código de salida 0 solo si todo pasa. En caso contrario, indica cuántas normas fueron rechazadas y sal con el código 1. Acepta --acervo <pasta>. Luego escribe testes/test_acervo.py con unittest. Introduce errores deliberados en la copia (eliminar un artículo, repetir otro, cambiar una palabra, quitar la marca de texto derogado y eliminar una tabla). Demuestra que la verificación rechaza cada uno de esos cambios y acepta la copia correcta aunque cambien los espacios.
```

```bash
.venv/bin/python acervo/conferir.py
.venv/bin/python -m unittest testes/test_acervo.py
```

**Verifica:** la última línea del primer comando es `TODAS CONFEREM` y la del segundo es `OK`.

Si estás construyendo el proyecto desde cero, crea ahora el primer commit. La rutina diaria compara con él (en una máquina nueva, git pide antes tu nombre y tu correo):

```bash
git add -A && git commit -m "acervo: primeira coleta conferida"
```

### Paso 5 · Enseñarle a la IA a responder

**Quién lo hace:** 🧠 tú escribes las reglas y 🤖 la IA las sigue

El archivo [AGENTS.md](AGENTS.md) contiene las reglas. Cópialo a tu carpeta y ajusta la lista de normas. Codex lee el archivo con ese nombre. Claude Code lee `CLAUDE.md`, un enlace al mismo archivo (`ln -s AGENTS.md CLAUDE.md`). Las reglas principales son buscar antes de responder, citar la norma y el artículo, omitir el texto tachado, verificar desde cuándo está vigente la disposición y decir «no lo encontré» si la búsqueda no da resultados.

**Verifica:** `readlink CLAUDE.md` → `AGENTS.md`

### Paso 6 · Hacer preguntas

**Quién lo hace:** 🤖 tu IA, con `acervo/buscar.py` ([en el repositorio](acervo/buscar.py))

🤖 La instrucción:

```text
Escribe acervo/buscar.py usando solo la biblioteca estándar de Python. Debe leer los archivos de normas/ y mostrar artículos completos, cada uno con la norma, el número de artículo, el archivo y el enlace a la fuente. Para buscar por tema, acepta una frase, ignora los acentos y las palabras vacías, y ordena los artículos por la cantidad de palabras que coinciden, con mayor peso para las menos frecuentes. Para buscar por artículo, acepta --artigo 127 --norma lc-214. Si otra norma del acervo modificó el artículo, muestra también la nueva redacción. Oculta la redacción marcada como no vigente, salvo cuando se use --com-anterior. Opciones: -n (cantidad de resultados, 4 por defecto) y --limite (caracteres por resultado). Si el artículo no existe, indícalo y sal con el código 1. Si la búsqueda no arroja resultados, indícalo. Añade pruebas de estos casos en testes/test_acervo.py.
```

```bash
python3 acervo/buscar.py "advogado tem redução de alíquota do IBS?" --limite 600
python3 acervo/buscar.py --artigo 127 --norma lc-214
```

**Verifica:** el primer comando devuelve el `Art. 202` del reglamento del IBS, seguido del `Art. 127` de la LC 214. El segundo muestra ese artículo completo, con el enlace a la fuente.

Los textos están en portugués y la búsqueda compara palabras literalmente: «desconto» no encuentra «redução de alíquota». La IA convierte tu pregunta en los términos de la ley, en portugués, según la regla 1 de `AGENTS.md`. Si buscas a mano, usa el término de la ley en portugués. Usa `--norma lc-214` para ver solo esa ley o `-n 8` para ver más resultados.

Ahora abre Claude Code o Codex en esta carpeta y pregunta con tus propias palabras.

Si construyes desde cero, crea otro commit. La medición del paso 7 usa la copia del último commit; sin esto, se ejecuta sin la búsqueda y sin las reglas:

```bash
git add -A && git commit -m "acervo: busca e regras da IA"
```

### Paso 7 · Medir si mejoraron las respuestas

**Quién lo hace:** 🤖 `claude -p`, mediante la suscripción

Escribe las preguntas y las respuestas esperadas **antes** de medir. Incluye el artículo que respalda cada respuesta. Nuestras preguntas están en [testes/perguntas.json](testes/perguntas.json). Copia el formato.

🤖 La instrucción:

```text
Escribe testes/medir.py. Debe leer testes/perguntas.json y hacerle cada pregunta a `claude -p` en dos condiciones: sin el acervo (carpeta vacía, sin herramientas) y con el acervo (copia del último commit, sin la carpeta testes/, con acceso únicamente a la búsqueda y la lectura de archivos). Usa la misma pregunta y el mismo formato de respuesta en ambas condiciones. Indica que debe responder "não sei" (no sé) en vez de adivinar. Antes de hacer la pregunta, verifica que el valor esperado aparezca en el artículo citado. Califica mediante reglas, sin recurrir a otra IA. ¿La respuesta incluye el valor esperado? ¿El artículo citado existe y contiene ese valor? Cuenta los aciertos, las citas del artículo correcto, las respuestas "não sei" y los errores. Opciones: --modelo, --vezes y --saida.
```

```bash
.venv/bin/python testes/medir.py --modelo claude-sonnet-5-5 --vezes 2 --saida testes/meu-resultado.json
```

Son 60 preguntas a `claude -p` (15 × 2 condiciones × 2 veces) que consumen parte de la cuota de tu suscripción.

**Verifica:** se crea `testes/meu-resultado.json` con los aciertos, las citas del artículo correcto, las respuestas «não sei» y los errores, con y sin el acervo. Los archivos `testes/resultado-*.json` del repositorio contienen nuestras mediciones. Publica el resultado aunque la diferencia sea pequeña.

## 5. Programación y monitoreo

**Quién lo hace:** ⚙️ `acervo/atualizar.py` ([en el repositorio](acervo/atualizar.py)), ejecutado por el temporizador

🤖 La instrucción:

```text
Escribe acervo/atualizar.py. Ejecuta el recolector en una carpeta temporal, pasa el verificador en esa carpeta y reemplaza normas/ solo si todo coincide. Si falla la recolección o el verificador detecta un problema, no modifiques nada y termina con el código 1. Si normas/ sigue igual que en el último commit, muestra "Sem mudança na fonte." Si cambió, muestra "MUDOU:" seguido de la lista. --commit crea un commit que solo incluye normas/ y --publicar también ejecuta git push. Si la página que se monitorea en normas.json contiene un archivo que el acervo no reconoce, avisa y termina con el código 2. Rechaza --commit y --publicar si normas/ ya tiene cambios sin registrar en un commit. Prueba en una copia los casos en que no hay cambios y en que falla la verificación. Luego escribe systemd/acervo-reforma.service (ejecuta atualizar.py --publicar, con límites de tiempo y memoria) y systemd/acervo-reforma.timer (todos los días a las 6:40).
```

Actívalo solo después de que los pasos 3 y 4 se completen correctamente dos veces seguidas. Primero haz una prueba **sin publicar nada** con `.venv/bin/python acervo/atualizar.py` → `Sem mudança na fonte.` (si la ley cambió, aparece `MUDOU:` seguido de la lista).

Para que la publicación sea automática, la carpeta debe apuntar a un repositorio tuyo y `git push` debe funcionar sin pedir contraseña. Si clonaste nuestro repositorio, cambia la dirección:

```bash
git remote set-url origin git@github.com:<TU_CUENTA>/<TU_REPO>.git   # carpeta creada desde cero: git remote add origin …
git add -A && git commit -m "acervo: medição e rotina diária"   # solo si lo construiste desde cero
git push -u origin main
```

```bash
mkdir -p ~/.config/systemd/user
cp systemd/acervo-reforma.* ~/.config/systemd/user/
systemctl --user daemon-reload && systemctl --user enable --now acervo-reforma.timer
```

- **La ruta:** el servicio espera encontrar la carpeta en `~/projetos/acervo-reforma`. Si está en otro lugar, cambia la ruta en el archivo `.service`.
- **¿Se ejecutó?** `systemctl --user list-timers acervo-reforma.timer` y `journalctl --user -u acervo-reforma -n 40`.
- **Código de salida:** 0 = no hubo cambios o se aceptaron los cambios. 1 = la verificación falló o la fuente no está disponible, y no se reemplaza nada. El código 1 también corresponde a `PUSH FALHOU`, cuando el cambio ya quedó guardado en tu carpeta y aún no se ha enviado. 2 = la fuente publicó un acto normativo que el acervo aún no contiene.
- **Detener:** `systemctl --user disable --now acervo-reforma.timer`.

## 6. Cuando algo salga mal

Estos casos ocurrieron durante el desarrollo.

| Qué aparece | Por qué | Qué hacer |
|---|---|---|
| La fuente "cambia" en cada visita, aunque la ley sigue igual | la página del Planalto genera un código de seguridad nuevo en cada visita | el recolector elimina ese código antes de calcular el hash |
| Desaparecen guiones en el PDF (`145-A` se convierte en `145A`) | `pdftotext` une las partes de una palabra dividida al final de la línea | se compara el orden de las letras sin los guiones y se cuentan los guiones por separado |
| Un artículo de otra ley aparece como artículo de la norma | la ley modifica otras leyes y las cita entre comillas | se agrega `>` a la línea citada para que no se convierta en un encabezado |
| El reglamento del IBS (impuesto brasileño sobre bienes y servicios) devuelve la regla anterior | no hay una versión oficial que reúna los cambios | los artículos modificados se marcan con ⚠️ e indican la nueva redacción |
| `normas/ tem mudança sem commit` | alguien modificó los textos manualmente | haz el commit o deshaz el cambio antes de actualizar |

## 7. Próximos pasos

- **Otra ley:** agrega la entrada en `normas.json` y vuelve a realizar los pasos 3 y 4. Una página del Planalto suele incorporarse directamente; un PDF con un diseño distinto puede requerir un ajuste en el lector.
- **Nuevo acto del Comité Gestor:** cuando la rutina termine con el código 2, incluye el PDF en `normas.json`. Si modifica el reglamento, agrega el `id` en `alterada_por`.
- **En tu sistema:** copia `normas/`, `normas.json`, `acervo/buscar.py` y `acervo/comum.py` e incorpora las reglas de `AGENTS.md`.
