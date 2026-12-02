# PDF Extractor

`pdf-extractor` es una herramienta opcional desarrollada para el proyecto. Proporciona un servicio HTTP independiente que extrae texto con Poppler (`pdftotext -layout`) en una sola ejecución por documento y usa Tesseract OCR en español únicamente cuando la capa de texto de una página parece defectuosa. Convierte a imagen solo las páginas que necesitan OCR, a 300 DPI. Los PDFs, la salida temporal de Poppler y las imágenes viven en almacenamiento temporal y se eliminan al terminar cada solicitud.

El servicio no forma parte del workflow de procesamiento documental activo ni se presenta como un componente de producción. Docker Compose lo define sin perfil, por lo que un `docker compose up -d` general lo inicia; los comandos que especifican servicios explícitamente pueden omitirlo. No publica puertos en el host.

## Arquitectura y requisitos

- API implementada con FastAPI y servida con Uvicorn.
- Python 3.12 en la imagen del contenedor.
- Poppler (`pdfinfo`, `pdftotext`, `pdftoppm`) para contar páginas, extraer texto y renderizar páginas.
- Tesseract OCR con el paquete de idioma español `spa`.
- Directorio temporal `/tmp`; los archivos se eliminan al completar cada solicitud.
- El contenedor corre como usuario no privilegiado y con sistema de archivos raíz de solo lectura.

El servicio procesa páginas secuencialmente. El OCR solo se ejecuta en páginas marcadas por la heurística de calidad y no garantiza recuperar correctamente todo el texto.

## Construir y levantar solo este servicio

Desde la raíz del proyecto:

```sh
docker compose build pdf-extractor
docker compose up -d --no-deps pdf-extractor
docker compose logs -f pdf-extractor
```

`--no-deps` evita iniciar o reiniciar los demás servicios. El extractor no publica puertos en el host; solo es accesible por la red interna `ia-net` en `http://pdf-extractor:8000`.

El límite de carga predeterminado es 50 MiB y el tiempo máximo total de extracción es **3200 segundos**. Se puede sobrescribir mediante `PDF_EXTRACTION_TIMEOUT_SECONDS` en el entorno del contenedor; el Compose actual no inyecta esa variable. El plazo cubre `pdfinfo`, Poppler, la validación de páginas, el fallback y el OCR. La recepción y copia inicial del upload ocurren antes de iniciar ese plazo. La extracción y el OCR se procesan secuencialmente.

En Compose, el límite de carga se configura con `PDF_MAX_UPLOAD_SIZE_MB` y su valor predeterminado es 50 MiB. El contenedor está limitado a 512 MiB de memoria y 1 CPU; `/tmp` usa un `tmpfs` de hasta 256 MiB con `noexec` y `nosuid`. El plazo de 3200 segundos es el valor predeterminado del código y no se inyecta como variable en el Compose actual. La carga, los archivos temporales y las páginas renderizadas compiten por los recursos disponibles; el límite de memoria y el tamaño de `tmpfs` no son equivalentes a una garantía de que cualquier documento que cumpla el límite de carga pueda procesarse.

## Extracción y correspondencia de páginas

El servicio obtiene una vez el número de páginas con `pdfinfo` y ejecuta una vez `pdftotext -layout -enc UTF-8`, escribiendo su salida a un archivo temporal. Divide esa salida por form-feeds (`\f`), normaliza el separador final y conserva los fragmentos vacíos para mantener el índice de página. Antes de producir diagnósticos, comprueba que el número de fragmentos coincida con `pdfinfo`.

Si la cuenta no coincide o Poppler no genera el archivo de salida, se intenta la extracción individual por página con el tiempo restante del mismo plazo global. Si el fallback falla o se agota el plazo, la solicitud devuelve un error controlado en lugar de asociar texto y diagnósticos a páginas incorrectas.

La heurística de calidad sigue evaluándose individualmente para cada página. El OCR se aplica solo a las páginas marcadas; si su salida sigue vacía o sospechosa, se conserva como `ocr_review` para inspección. Los diagnósticos y el resumen mantienen la correspondencia con los números de página originales.

Los logs informan del inicio y fin, páginas detectadas, extracción Poppler, cantidad de páginas que requieren OCR, progreso periódico y comienzo/fin de cada página OCR. No registran el texto ni el contenido del PDF.

## API

- `GET /health`: comprueba `pdftotext`, `pdfinfo`, `pdftoppm`, Tesseract y el idioma español `spa`. Devuelve `503` si falta alguna herramienta o el idioma; una respuesta sana incluye los indicadores `poppler`, `tesseract` y `spanish_language`.
- `POST /extract`: recibe una parte multipart llamada `file` y conserva los campos del contrato anterior: `success`, `filename`, `text` y `pages`. `pages` es el número detectado por `pdfinfo`.

La respuesta añade `page_diagnostics` (una entrada por página: número, método, si se aplicó OCR y señales de calidad de Poppler) y `summary` (`pages_total`, `pages_poppler`, `pages_ocr`). El texto incluye separadores `--- PAGE N ---` para mantener la relación con las páginas originales.

La evaluación es deliberadamente conservadora: deriva una puntuación de texto vacío o casi vacío, caracteres de control/privados, marcadores comunes de mojibake, secuencias de letras sospechosas (por ejemplo, `DWHQFLyQ`) y una proporción muy alta de caracteres no alfabéticos. Solo se solicita OCR cuando la puntuación alcanza el umbral; una página rica en números o símbolos por sí sola no activa OCR. Esta heurística no garantiza la recuperación de todo el contenido y conviene revisar las páginas marcadas frente al PDF.

Ejemplo para ejecutar desde un contenedor conectado a `ia-net`:

```sh
curl http://pdf-extractor:8000/health
curl -X POST -F "file=@manual.pdf;type=application/pdf" \
  http://pdf-extractor:8000/extract
```

El endpoint devuelve `400` para archivos que no sean PDF, `413` si superan el límite, `422` si Poppler no puede leer o convertir páginas, `502` si Tesseract falla, `504` si vence el tiempo total de extracción y `503` si faltan herramientas.

## Comprobación local de herramientas

Dentro de la imagen o el contenedor se pueden verificar las herramientas e idioma con:

```sh
pdftotext -v
pdfinfo -v
pdftoppm -v
tesseract --version
tesseract --list-langs
```

La lista debe incluir `spa`. La llamada HTTP `GET /health` comprueba lo mismo de forma resumida.

## Nodo HTTP Request de n8n

Configura un nodo **HTTP Request** con método `POST`, URL `http://pdf-extractor:8000/extract` y cuerpo **Form-Data**. Añade un parámetro de tipo **n8n Binary File**, con nombre del campo `file` y el nombre de propiedad binaria que contiene el PDF (por ejemplo, `data`). Selecciona respuesta JSON para recibir el objeto con `text` y `pages`. Para verificar disponibilidad, usa `GET http://pdf-extractor:8000/health`.

## Pruebas automatizadas

Las pruebas usan respuestas simuladas de Poppler, por lo que no requieren un PDF real ni el manual:

```sh
python -m pip install -r pdf-extractor/requirements-dev.txt
cd pdf-extractor
python -m unittest discover -s tests
```

`test_main.py` comprueba el contrato HTTP, validaciones de carga y respuestas de error con dependencias simuladas. `test_extraction.py` simula Poppler y Tesseract para comprobar heurísticas, orden y correspondencia de páginas, fallback, limpieza temporal y manejo de errores y timeouts. Estas pruebas no miden la calidad de OCR sobre PDFs reales, no prueban compatibilidad con una variedad de documentos escaneados, no verifican la integración efectiva con un workflow de n8n y no aportan mediciones de rendimiento o estabilidad en el contenedor desplegado.

En la ejecución local de revisión del 2 de diciembre de 2026, `python -m unittest discover -s tests` terminó con 16 pruebas correctas y 2 errores en Windows con Python 3.13. `test_main.py` no pudo cargarse porque faltaba FastAPI en el entorno (`ModuleNotFoundError`); además, `test_tesseract_failure_is_reported` encontró un `PermissionError` al limpiar un archivo temporal que seguía en uso. Por tanto, esta ejecución no es un resultado satisfactorio de la suite completa: las pruebas HTTP no se ejecutaron y la prueba de limpieza requiere validarse en el entorno de ejecución previsto. Las dependencias de desarrollo no se instalaron durante esta revisión.

La existencia de pruebas automatizadas no equivale a resultados de evaluación del servicio en producción. No se declaran aquí métricas de exactitud, latencia ni cobertura de documentos reales.
