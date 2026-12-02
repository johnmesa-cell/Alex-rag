# Workflows de n8n

Esta carpeta conserva las exportaciones JSON de los workflows de n8n como referencia técnica y evidencia de la evolución de Alex-RAG. Sus conexiones y nodos permiten identificar las distintas etapas de la implementación.

Los nombres de archivo de la tabla corresponden a los JSON que existen actualmente en esta carpeta. Su presencia sirve como referencia y no significa que todos estén activos en producción. Antes de incorporar o actualizar una exportación, verifica que no contenga credenciales, tokens ni datos personales.

## Inventario y evolución

| Orden | Workflow | Archivo JSON | Propósito | Estado |
|---:|---|---|---|---|
| 1 | RAG Simple Alex con Discord | [RAG Simple Alex con Discord.json](<RAG Simple Alex con Discord.json>) | Primera implementación funcional del RAG, con Qdrant como vector store y Simple Memory para el contexto conversacional. | Histórico |
| 2 | RAG Simple Alex con Discord con SQL | [RAG Simple Alex con Discord con SQL.json](<RAG Simple Alex con Discord con SQL.json>) | Evolución de un único agente RAG: usa Supabase como vector store y PostgreSQL Chat Memory. | Histórico |
| 3 | Alex RAG — Ingesta y Embedding de Documentos | [Alex RAG — Ingesta y Embedding de Documentos.json](<Alex RAG — Ingesta y Embedding de Documentos.json>) | Workflow independiente para recibir y preparar documentos, extraer y fragmentar su contenido, generar embeddings y almacenar documentos y vectores en Supabase. | Auxiliar |
| 4 | Alex-RAG multiagéntico con Discord con SQL | [Alex-RAG multiagéntico con Discord con SQL.json](<Alex-RAG multiagéntico con Discord con SQL.json>) | Versión vigente de producción: coordina extractor, validador y redactor, e incluye una ruta para mensajes sociales que evita la investigación documental completa cuando no se requiere. | Vigente en producción |

El estado histórico, auxiliar o vigente describe el papel de cada workflow en la evolución del proyecto. El campo `active` incluido en un JSON refleja el valor guardado en esa exportación y no confirma por sí solo el estado actual de activación en una instancia de n8n.

## Descripción de los workflows

### 1. RAG Simple Alex con Discord

Primera aproximación funcional del proyecto. Recuperaba información con Qdrant y utilizaba Simple Memory para mantener el contexto conversacional. Se conserva como antecedente histórico; no es la versión vigente.

**Exportación:** [RAG Simple Alex con Discord.json](<RAG Simple Alex con Discord.json>).

### 2. RAG Simple Alex con Discord con SQL

Segunda etapa de la evolución. Sustituyó Qdrant por Supabase como vector store y Simple Memory por PostgreSQL Chat Memory, manteniendo el diseño de un único agente RAG. Se conserva como registro histórico.

**Exportación:** [RAG Simple Alex con Discord con SQL.json](<RAG Simple Alex con Discord con SQL.json>).

### 3. Alex RAG — Ingesta y Embedding de Documentos

Workflow independiente del procesamiento de consultas. Recibe y prepara documentos, extrae y fragmenta el texto, genera embeddings y almacena el contenido y sus representaciones vectoriales en Supabase. Su estado es auxiliar y no debe confundirse con el workflow principal de conversación.

**Exportación:** [Alex RAG — Ingesta y Embedding de Documentos.json](<Alex RAG — Ingesta y Embedding de Documentos.json>).

### 4. Alex-RAG multiagéntico con Discord con SQL

Es la versión más reciente y está vigente en producción según el estado del proyecto. Distribuye el trabajo documental entre tres agentes:

- **Extractor:** recupera información de la base documental mediante Supabase.
- **Validador:** analiza la pertinencia y suficiencia de la información recuperada.
- **Redactor:** construye la respuesta final dirigida al usuario.

La arquitectura también contempla una ruta social para saludos y mensajes que no necesitan el proceso completo de investigación documental.

Esta es la versión final hasta el momento, no una versión definitiva ni inmodificable del proyecto.

**Exportación:** [Alex-RAG multiagéntico con Discord con SQL.json](<Alex-RAG multiagéntico con Discord con SQL.json>).

## Cómo interpretar las exportaciones

Las exportaciones JSON son artefactos de referencia de n8n. Su presencia en el repositorio documentará versiones y decisiones técnicas, pero no significa que todos los workflows estén activos en producción. Los workflows históricos se conservan como evidencia de la evolución técnica y no deben confundirse con la versión vigente de producción.
