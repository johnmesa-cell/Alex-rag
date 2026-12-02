# Documentación de Alex-RAG

Esta carpeta reúne la documentación técnica de la implementación actual, organizada por responsabilidades. Los workflows de n8n no están exportados en este repositorio; las descripciones funcionales reflejan el estado confirmado por el responsable del proyecto y no permiten verificar sus nodos, conexiones, prompts ni parámetros internos.

## Contenido

- [Arquitectura general](architecture/overview.md)
- [Infraestructura Docker](infrastructure/docker.md)
- [Proxy inverso con Nginx](infrastructure/nginx.md)
- [Redes Docker](infrastructure/networking.md)
- [Modelos Ollama](ai/ollama-models.md)
- [Bot de Discord](integrations/discord-bot.md)
- [Guía de despliegue y mantenimiento](deployment/deployment-guide.md)
- [Metodología de evaluación](evaluation/methodology.md)
- [Servicio auxiliar de extracción PDF](../pdf-extractor/README.md)

## Convenciones

- **Verificado en el repositorio**: existe código, configuración o prueba local que respalda la afirmación.
- **Confirmado por el responsable**: forma parte del estado declarado del sistema, pero no se puede contrastar con los archivos versionados disponibles.
- **Pendiente de verificación**: falta evidencia local o información del despliegue; no debe presentarse como una característica confirmada.
- **Auxiliar u opcional**: está disponible como herramienta o servicio, pero no forma parte del flujo documental activo salvo que se indique expresamente.
- Los secretos deben permanecer fuera de los documentos y del control de versiones.

La documentación distingue la metodología de evaluación de sus resultados. No se deben afirmar métricas ni resultados hasta que se hayan ejecutado y registrado las pruebas correspondientes.

