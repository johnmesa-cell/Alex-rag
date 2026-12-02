# Arquitectura general

## Qué es Alex-RAG

Alex-RAG es un sistema de recuperación aumentada por generación (**RAG**, *Retrieval-Augmented Generation*) para responder consultas informativas sobre primeros auxilios con apoyo de una base documental. n8n coordina los workflows, Ollama ejecuta localmente los modelos y un bot propio conecta Discord con los webhooks.

El sistema no sustituye la valoración ni las indicaciones de personal sanitario. La ejecución local de modelos tampoco garantiza privacidad absoluta: el tratamiento y la retención de datos dependen de la configuración de los servicios externos, la infraestructura y los workflows.

## Estado y evidencia

La arquitectura funcional que sigue refleja el estado confirmado por el responsable del proyecto. Los archivos de exportación de n8n no están incluidos en el repositorio. Por ello, las funciones generales y asignaciones de modelos se documentan como estado confirmado por el responsable; los nodos, conexiones, prompts, parámetros y detalles de despliegue no se presentan como verificados localmente.

## Componentes

| Componente | Responsabilidad | Estado y evidencia |
|---|---|---|
| Discord | Interfaz de entrada y salida para usuarios. | Parte del flujo de producción según confirmación del responsable; el despliegue real no se verifica localmente. |
| `bot-discord` | Filtra mensajes y canales según su configuración, envía solicitudes a webhooks de n8n y devuelve las respuestas. | Código verificable en el repositorio y parte del flujo de producción según confirmación del responsable; el estado del despliegue no se verifica aquí. |
| n8n | Orquesta el workflow multiagente, la ruta social y el workflow independiente de ingesta documental. | Componente de producción y funciones confirmados por el responsable; exports no versionados. |
| Ollama | Ejecuta los modelos de lenguaje y embeddings localmente. | Servicio definido en Compose; uso en producción y asignación por agente confirmados por el responsable. |
| Supabase | Almacenamiento y recuperación vectorial documental. | Uso en producción confirmado por el responsable; no está provisionado por el Compose local. |
| PostgreSQL Chat Memory | Memoria conversacional conectada desde n8n. | Uso en producción confirmado por el responsable; configuración interna no disponible localmente. |
| Nginx | Proxy inverso hacia n8n en la configuración incluida. | Archivo local disponible; el modo TLS del despliegue real está pendiente de verificación. |
| Qdrant | Servicio de base vectorial definido con el perfil `ia`. | Opcional; no se documenta como parte de la recuperación activa. |
| `pdf-extractor` | Herramienta HTTP para extraer texto de PDF con Poppler y OCR selectivo. | Auxiliar, fuera del flujo documental activo. Compose lo inicia por defecto porque el servicio no tiene perfil. |

La definición de infraestructura puede consultarse en [Docker y contenedores](../infrastructure/docker.md) y [Redes Docker](../infrastructure/networking.md).

## Agentes y modelos

| Agente o función | Modelo | Responsabilidad |
|---|---|---|
| Extractor | `llama3.2:3b` | Orienta la recuperación con la pregunta del usuario y sintetiza la información documental recuperada. |
| Validador documental | `qwen3:4b` | Evalúa pertinencia y suficiencia, identifica información complementaria, irrelevante o contradictoria, y prepara observaciones. No redacta la respuesta final. |
| Redactor | `gemma3:4b` | Convierte la información validada en una respuesta natural, clara y coherente; también responde en la ruta social sin investigación documental. |
| Embeddings | `qwen3-embedding:0.6b` | Genera representaciones vectoriales para la recuperación documental. |

Estas asignaciones reflejan el estado confirmado por el responsable del proyecto; no pueden verificarse contra workflows exportados en este repositorio. Consulta [Modelos Ollama](../ai/ollama-models.md).

## Flujos funcionales

### Consulta documental

1. El usuario envía un mensaje desde Discord.
2. `bot-discord` descarta mensajes de bots, mensajes fuera de un servidor y mensajes de canales no configurados; envía el mensaje al webhook asignado al canal.
3. n8n dirige la consulta al workflow principal de procesamiento multiagente.
4. El extractor utiliza la consulta para orientar la recuperación en Supabase y sintetiza la información obtenida.
5. El validador analiza relevancia, suficiencia y posibles contradicciones o elementos irrelevantes, y prepara observaciones.
6. El redactor formula la respuesta final a partir de la información validada.
7. El bot entrega la respuesta en Discord.

PostgreSQL Chat Memory proporciona memoria conversacional según la configuración confirmada del workflow. Sus reglas de sesión y retención no se pueden describir con precisión sin el export de n8n.

### Mensaje social

Los mensajes que no requieren investigación documental siguen una ruta que evita activar la recuperación RAG y son atendidos por el redactor. El bot de Discord implementa el transporte hacia el webhook, pero la clasificación y el enrutamiento social ocurren dentro de n8n; no se pueden verificar en los fuentes locales del bot.

### Ingesta documental

Un workflow independiente incorpora y procesa documentos para la base documental utilizada por la recuperación. El uso de Supabase y del modelo `qwen3-embedding:0.6b` forma parte del estado confirmado por el responsable. No se especifican aquí etapas como extracción, segmentación, metadatos o reglas de actualización porque los nodos y parámetros del workflow no están disponibles en el repositorio.

### Diagrama resumido

```mermaid
flowchart LR
    U[Usuario] --> D[Discord]
    D --> B[Bot propio]
    B --> N[n8n]
    N --> R{Tipo de mensaje}
    R -->|Social| W[Redactor<br/>gemma3:4b]
    R -->|Documental| E[Extractor<br/>llama3.2:3b]
    S[(Supabase<br/>base vectorial)] <--> E
    E --> V[Validador<br/>qwen3:4b]
    V --> W
    W --> N
    N --> B
    B --> D
    N <--> M[(PostgreSQL Chat Memory)]
    I[Workflow independiente<br/>de ingesta] --> Q[Embeddings<br/>qwen3-embedding:0.6b]
    Q --> S
```

El diagrama es una vista lógica de alto nivel; no representa nodos, conexiones ni parámetros concretos de n8n.

## Infraestructura y límites

Docker Compose define n8n, Discord y servicios auxiliares. Ollama y Qdrant pertenecen al perfil `ia`. La base Supabase no se ejecuta como servicio de ese Compose. Aunque `pdf-extractor` no forma parte del workflow documental activo, su servicio está definido sin perfil, así que Compose lo inicia con un `up` normal.

El archivo de Nginx incluido escucha en HTTP/80 y reenvía hacia `127.0.0.1:5678`; Compose, por su parte, configura `N8N_WEBHOOK_URL` con `https://`. Los archivos locales no establecen dónde termina TLS en el despliegue real, por lo que su esquema de acceso público queda pendiente de verificación. Consulta [Nginx](../infrastructure/nginx.md).

La recuperación y la generación dependen de la calidad de los documentos, la configuración de los workflows y los modelos. El repositorio no contiene resultados de evaluación del sistema multiagente; no se atribuyen métricas de precisión, fidelidad, latencia ni estabilidad.

## Relación con implementaciones anteriores

La documentación anterior describe `agente-alex` como un componente independiente basado en ChromaDB y proveedores externos de inteligencia artificial. Es un antecedente histórico, no la arquitectura vigente de Alex-RAG. Alex-RAG funciona de forma independiente y no está integrado con el backend principal de ALEX.
