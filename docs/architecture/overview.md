# Arquitectura general

## Qué es Alex-RAG

Alex-RAG es un sistema de recuperación aumentada por generación (**RAG**, *Retrieval-Augmented Generation*) para responder consultas informativas sobre primeros auxilios con apoyo de una base documental. n8n coordina los workflows, Ollama ejecuta localmente los modelos y un bot propio conecta Discord con los webhooks.

El sistema no sustituye la valoración ni las indicaciones de personal sanitario. La ejecución local de modelos tampoco garantiza privacidad absoluta: el tratamiento y la retención de datos dependen de la configuración de los servicios externos, la infraestructura y los workflows.

## Estado y evidencia

Las cuatro exportaciones JSON de n8n están disponibles en el [inventario de workflows](../workflows/README.md). Sus nombres, nodos, conexiones y etiquetas de modelos permiten contrastar las etapas de evolución y la estructura del workflow multiagente vigente. El campo `active` es un valor de la exportación y no demuestra por sí solo qué workflows están habilitados actualmente en el entorno de producción.

## Componentes

| Componente | Responsabilidad | Estado y evidencia |
|---|---|---|
| Discord | Interfaz de entrada y salida para usuarios. | Parte del flujo de producción según confirmación del responsable; el despliegue real no se verifica localmente. |
| `bot-discord` | Filtra mensajes y canales según su configuración, envía solicitudes a webhooks de n8n y devuelve las respuestas. | Código verificable en el repositorio y parte del flujo de producción según confirmación del responsable; el estado del despliegue no se verifica aquí. |
| n8n | Orquesta el workflow multiagente de producción y conserva versiones históricas y el workflow auxiliar de ingesta. | Exportaciones disponibles; consulta [Workflows de n8n](../workflows/README.md). |
| Ollama | Ejecuta los modelos de lenguaje y embeddings localmente. | Servicio definido en Compose; etiquetas y conexiones de modelos visibles en el export vigente. |
| Supabase | Almacenamiento y recuperación vectorial documental. | Nodo de vector store conectado al agente extractor en el workflow vigente; no está provisionado por el Compose local. |
| PostgreSQL Chat Memory | Memoria conversacional conectada a los agentes del workflow vigente. | Nodos y claves de sesión visibles en la exportación multiagente. |
| Nginx | Proxy inverso hacia n8n en la configuración incluida. | Archivo local disponible; el modo TLS del despliegue real está pendiente de verificación. |
| Qdrant | Servicio de base vectorial definido con el perfil `ia`. | Aparece en la primera versión histórica y en nodos de otras exportaciones; no está conectado al agente extractor del workflow vigente. |
| `pdf-extractor` | Herramienta HTTP para extraer texto de PDF con Poppler y OCR selectivo. | Auxiliar, fuera del flujo documental activo. Compose lo inicia por defecto porque el servicio no tiene perfil. |

La definición de infraestructura puede consultarse en [Docker y contenedores](../infrastructure/docker.md) y [Redes Docker](../infrastructure/networking.md).

## Agentes y modelos

| Agente o función | Modelo | Responsabilidad |
|---|---|---|
| Extractor | `llama3.2:3b` | Orienta la recuperación con la pregunta del usuario y sintetiza la información documental recuperada. |
| Validador documental | `qwen3:4b` | Evalúa pertinencia y suficiencia, identifica información complementaria, irrelevante o contradictoria, y prepara observaciones. No redacta la respuesta final. |
| Redactor | `gemma3:4b` | Convierte la información validada en una respuesta natural, clara y coherente; también responde en la ruta social sin investigación documental. |
| Embeddings | `qwen3-embedding:0.6b` | Genera representaciones vectoriales para la recuperación documental. |

Las etiquetas y conexiones de estos cuatro modelos coinciden con los nodos del workflow multiagente vigente. Consulta [Modelos Ollama](../ai/ollama-models.md) y el [JSON de producción](../workflows/Alex-RAG%20multiag%C3%A9ntico%20con%20Discord%20con%20SQL.json).

## Flujos funcionales

### Consulta documental

1. El usuario envía un mensaje desde Discord.
2. `bot-discord` descarta mensajes de bots, mensajes fuera de un servidor y mensajes de canales no configurados; envía el mensaje al webhook asignado al canal.
3. n8n dirige la consulta al workflow principal de procesamiento multiagente.
4. El extractor utiliza la consulta para orientar la recuperación en Supabase y sintetiza la información obtenida.
5. El validador analiza relevancia, suficiencia y posibles contradicciones o elementos irrelevantes, y prepara observaciones.
6. El redactor formula la respuesta final a partir de la información validada.
7. El bot entrega la respuesta en Discord.

El workflow vigente conecta nodos PostgreSQL Chat Memory a los tres agentes, con claves de sesión diferenciadas. La configuración detallada de esos nodos está disponible en la exportación JSON.

### Mensaje social

El workflow vigente contiene una condición que reconoce saludos y mensajes sociales breves, y los dirige directamente al agente de comunicación y respuesta. Las demás consultas siguen la ruta de extracción y validación antes de llegar al redactor. El bot de Discord solo transporta la solicitud al webhook; la condición y el enrutamiento se encuentran en la [exportación multiagente](../workflows/Alex-RAG%20multiag%C3%A9ntico%20con%20Discord%20con%20SQL.json).

### Ingesta documental

La exportación independiente de ingesta está marcada `active: false`. Incluye nodos para descarga desde Google Drive, extracción de archivos, embeddings y vector stores de Supabase y Qdrant. Sin embargo, su grafo no muestra una conexión principal desde `Extract from File1` hacia los vector stores; por eso se documenta como workflow auxiliar de referencia, no como una ruta de ingesta end-to-end activa ni como parte de producción. Consulta [su exportación](../workflows/Alex%20RAG%20%E2%80%94%20Ingesta%20y%20Embedding%20de%20Documentos.json) antes de interpretar sus nodos.

### Diagrama resumido

```mermaid
flowchart LR
    U[Usuario] --> D[Discord]
    D --> B[Bot propio]
    B --> N[n8n]
    N --> R{¿Es un saludo social?}
    R -->|Sí| W[Agente de comunicación y respuesta<br/>gemma3:4b]
    R -->|No| E[Extractor<br/>llama3.2:3b]
    S[(Supabase<br/>base vectorial)] <--> E
    E --> V[Validador<br/>qwen3:4b]
    V --> W
    W --> N
    N --> B
    B --> D
    E <--> M1[(Postgres Chat Memory)]
    V <--> M2[(Postgres Chat Memory)]
    W <--> M3[(Postgres Chat Memory)]
    I[Workflow auxiliar de ingesta<br/>export inactive; conexión end-to-end no verificada]
    H[Workflows RAG anteriores<br/>históricos: Qdrant/Simple Memory<br/>y Supabase/Postgres Chat Memory]
```

El diagrama representa la arquitectura lógica del workflow vigente; el workflow de ingesta y las versiones históricas se muestran aparte porque no forman parte de su ruta de producción. Los detalles de cada exportación están en [docs/workflows/](../workflows/).

## Infraestructura y límites

Docker Compose define n8n, Discord y servicios auxiliares. Ollama y Qdrant pertenecen al perfil `ia`. La base Supabase no se ejecuta como servicio de ese Compose. Aunque `pdf-extractor` no forma parte del workflow documental activo, su servicio está definido sin perfil, así que Compose lo inicia con un `up` normal.

El archivo de Nginx incluido escucha en HTTP/80 y reenvía hacia `127.0.0.1:5678`; Compose, por su parte, configura `N8N_WEBHOOK_URL` con `https://`. Los archivos locales no establecen dónde termina TLS en el despliegue real, por lo que su esquema de acceso público queda pendiente de verificación. Consulta [Nginx](../infrastructure/nginx.md).

La recuperación y la generación dependen de la calidad de los documentos, la configuración de los workflows y los modelos. El repositorio no contiene resultados de evaluación del sistema multiagente; no se atribuyen métricas de precisión, fidelidad, latencia ni estabilidad.

## Relación con implementaciones anteriores

Las dos primeras exportaciones de Alex-RAG son versiones históricas: la primera combina Qdrant con Simple Memory y la segunda utiliza Supabase y PostgreSQL Chat Memory con un único agente. No deben confundirse con el workflow multiagente vigente. El proyecto anterior `agente-alex`, basado en ChromaDB y proveedores externos, también es un antecedente histórico, no la arquitectura actual de Alex-RAG. Alex-RAG funciona de forma independiente y no está integrado con el backend principal de ALEX.
