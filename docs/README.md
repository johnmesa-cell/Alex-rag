# Documentación de Alex-RAG

Esta carpeta reúne la documentación técnica de la implementación actual, organizada por responsabilidades. Las cuatro exportaciones JSON de n8n están en [`workflows/`](workflows/); consulta su [inventario y descripción](workflows/README.md) para distinguir la versión vigente de las históricas y del workflow auxiliar. Las exportaciones permiten revisar sus nodos y conexiones, pero no acreditan por sí solas el estado actual de una instancia desplegada.

## Contenido

- [Arquitectura general](architecture/overview.md)
- [Infraestructura Docker](infrastructure/docker.md)
- [Proxy inverso con Nginx](infrastructure/nginx.md)
- [Redes Docker](infrastructure/networking.md)
- [Modelos Ollama](ai/ollama-models.md)
- [Bot de Discord](integrations/discord-bot.md)
- [Guía de despliegue y mantenimiento](deployment/deployment-guide.md)
- [Workflows de n8n](workflows/README.md)
- [Servicio auxiliar de extracción PDF](../pdf-extractor/README.md)

## Convenciones

- **Verificado en el repositorio**: existe código, configuración o prueba local que respalda la afirmación.
- **Confirmado por el responsable**: forma parte del estado declarado del sistema, pero no se puede contrastar con los archivos versionados disponibles.
- **Pendiente de verificación**: falta evidencia local o información del despliegue; no debe presentarse como una característica confirmada.
- **Auxiliar u opcional**: está disponible como herramienta o servicio, pero no forma parte del flujo documental activo salvo que se indique expresamente.
- Los secretos deben permanecer fuera de los documentos y del control de versiones.

La evaluación formal es una actividad pendiente; no se deben afirmar métricas ni resultados hasta que se hayan ejecutado y registrado las pruebas correspondientes.

