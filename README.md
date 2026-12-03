# Alex-RAG

<p align="center">
  <img src="docs/assets/logo-alex-principal.jpeg" alt="Logo de Alex-rag" width="240">
</p>

Alex-RAG es un sistema **RAG** (*Retrieval-Augmented Generation*) orientado a consultas documentales sobre primeros auxilios y a interacciones informativas. n8n orquesta los workflows, Ollama ejecuta localmente los modelos y un bot propio conecta Discord con los webhooks del sistema.

> Alex-rag nació a partir del concepto general del proyecto ALEX, pero actualmente funciona de manera independiente. No está integrado con el backend principal de ALEX, y una posible integración futura no forma parte de su implementación actual.

## Propósito

- Ejecutar modelos de lenguaje localmente y reducir la dependencia de APIs externas.
- Mantener mayor control sobre el procesamiento y el almacenamiento de la información.
- Recuperar contexto relevante desde una base documental mediante arquitectura RAG.
- Facilitar consultas de texto a través de un bot de Discord.

El uso local de modelos no garantiza privacidad absoluta: esta también depende de la configuración de servicios, integraciones y almacenamiento.

## Componentes y funciones actuales

- **Flujo principal:** n8n orquesta el procesamiento multiagente. El extractor recupera y sintetiza información documental; el validador evalúa su pertinencia, suficiencia y posibles contradicciones, y prepara observaciones; el redactor construye la respuesta final. El validador no redacta la respuesta.
- **Ruta social:** el redactor también atiende mensajes sociales que no requieren investigación documental. No debe inventar información ni presentarse como sustituto de personal sanitario.
- **Ingesta documental:** se conserva una exportación auxiliar independiente; el grafo disponible no demuestra una ruta end-to-end operativa.
- **Modelos Ollama:** `llama3.2:3b` para el extractor, `qwen3:4b` para el validador, `gemma3:4b` para el redactor y `qwen3-embedding:0.6b` para embeddings.
- **Almacenamiento:** Supabase proporciona el almacenamiento y la recuperación vectorial documental; PostgreSQL Chat Memory proporciona memoria conversacional.
- **Interfaz:** el bot propio de Discord enruta mensajes hacia webhooks de n8n.
- **Infraestructura:** Docker Compose define los servicios de n8n, Ollama y el bot. Qdrant también está definido bajo el perfil `ia`, pero no se considera parte del flujo activo documentado.

Las cuatro exportaciones JSON de n8n están disponibles en [`docs/workflows/`](docs/workflows/). El [inventario de workflows](docs/workflows/README.md) explica su evolución y distingue las versiones históricas, el workflow auxiliar de ingesta y la versión multiagente vigente. Las exportaciones permiten consultar nodos y conexiones; su presencia o el campo `active` no confirma por sí solo el estado actual de una instancia desplegada.

Según el estado confirmado por el responsable, n8n, Ollama, Supabase, PostgreSQL Chat Memory, Discord y `bot-discord` forman parte del flujo de producción. El repositorio permite verificar el código del bot y las definiciones locales de Compose, pero no el estado del despliegue en vivo ni las conexiones externas.

## Arquitectura resumida

Discord entrega los mensajes al bot `discord-bot`, que selecciona un webhook según la configuración del canal y reenvía la solicitud a n8n. Para consultas documentales, el workflow principal coordina recuperación, validación y redacción; los mensajes sociales siguen una ruta que evita la investigación documental. El workflow de ingesta documental es independiente. La versión multiagente vigente usa Supabase para recuperación vectorial, PostgreSQL Chat Memory para memoria conversacional y Ollama para inferencia y embeddings; las versiones históricas y auxiliares se describen por separado.

El servicio `pdf-extractor` es una herramienta auxiliar disponible en el repositorio, no un componente del procesamiento documental activo. No obstante, Docker Compose lo define sin perfil, por lo que un `docker compose up` normal también inicia ese contenedor. Su integración potencial con n8n no implica que forme parte del workflow de producción.

## Tecnologías principales

- [n8n](https://n8n.io/)
- [Ollama](https://ollama.com/)
- [Supabase](https://supabase.com/)
- PostgreSQL Chat Memory
- [Discord](https://discord.com/) y discord.js
- [Docker](https://www.docker.com/) y Docker Compose
- [Nginx](https://nginx.org/)
- [Qdrant](https://qdrant.tech/) como servicio opcional definido en Compose; no se documenta como almacén vectorial activo
- FastAPI, Poppler y Tesseract OCR para la herramienta auxiliar `pdf-extractor`

## Estado del proyecto

La etapa principal de desarrollo está cerrada. El trabajo actual se centra en documentar, probar y preparar la evaluación de la implementación. La evaluación formal y sus resultados siguen pendientes; este repositorio no publica resultados de evaluación.

Alex-RAG ofrece orientación informativa y no sustituye la valoración ni las indicaciones de personal sanitario. La calidad de la recuperación y de las respuestas depende de los documentos disponibles, la configuración de los workflows y los modelos utilizados.

## Documentación

Consulta el [índice de documentación](docs/README.md) para navegar por toda la información técnica.

- [Arquitectura general](docs/architecture/overview.md)
- [Docker y contenedores](docs/infrastructure/docker.md)
- [Nginx](docs/infrastructure/nginx.md)
- [Redes Docker](docs/infrastructure/networking.md)
- [Modelos Ollama](docs/ai/ollama-models.md)
- [Integración con Discord](docs/integrations/discord-bot.md)
- [Guía de despliegue](docs/deployment/deployment-guide.md)
- [Documentación de workflows de n8n](docs/workflows/README.md)
- [Servicio auxiliar de extracción PDF](pdf-extractor/README.md)

## 👤 Autores

<table>
  <tr>
    <td align="center">
      <a href="https://github.com/johnmesa-cell">
        <img src="https://github.com/johnmesa-cell.png" width="120" alt="Foto de John Mesa">
        <br>
        <strong>John Mesa</strong>
      </a>
    </td>
    <td align="center">
      <a href="https://github.com/KatorSarah">
        <img src="https://github.com/KatorSarah.png" width="120" alt="Foto de KatorSarah">
        <br>
        <strong>KatorSarah</strong>
      </a>
    </td>
  </tr>
</table>

## Información legal

No se encontró un archivo `LICENSE` en la raíz del repositorio. Por tanto, el repositorio no especifica aquí una licencia.

