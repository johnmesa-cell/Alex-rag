# Redes Docker

Docker Compose define dos redes puente:

| Red | Tipo | Propósito |
|---|---|---|
| `web-net` | Bridge con acceso normal de Docker | Comunicación entre n8n y el bot de Discord. |
| `ia-net` | Bridge interna | Aislar los componentes de IA y las integraciones internas. |

## Conectividad

- `n8n` está conectado a `web-net` e `ia-net`.
- `discord-bot` está conectado a `web-net` e `ia-net`.
- `ollama` está conectado únicamente a `ia-net`.
- `qdrant` está conectado únicamente a `ia-net`.
- `pdf-extractor` está conectado únicamente a `ia-net`.

De esta forma, n8n puede alcanzar los servicios internos y el bot puede alcanzar n8n. Ollama, Qdrant y `pdf-extractor` no publican puertos en el host. La presencia de `pdf-extractor` en `ia-net` posibilita una integración de red desde n8n, pero no significa que el workflow documental activo lo utilice.

## Comunicación entre Discord, el bot y n8n

La comunicación tiene tres partes distintas:

1. **Discord con el bot:** el bot establece la conexión con Discord mediante discord.js y recibe eventos de mensajes. No es necesario abrir un puerto publicado por Docker para esta conexión.
2. **El bot con n8n:** el bot realiza solicitudes HTTP `POST` a las URLs de los webhooks configuradas en `DISCORD_CHANNEL_ROUTES`.
3. **Comunicación interna:** el bot y n8n comparten `web-net`. El bot puede referirse a n8n mediante el nombre del servicio Docker `n8n` y el puerto interno `5678`, sin depender del proxy Nginx. Las URLs de ejemplo de [`.env.example`](../../.env.example) usan ese patrón.

Nginx proporciona una ruta independiente de acceso desde el exterior hacia n8n mediante el puerto local `127.0.0.1:5678` publicado por Docker Compose. El bot no necesita pasar por Nginx ni por una URL HTTPS para alcanzar n8n dentro de Compose.

Las URLs exactas de los webhooks no deben publicarse con identificadores sensibles.

## Servicios fuera de Compose

Supabase y PostgreSQL Chat Memory forman parte de la arquitectura funcional confirmada por el responsable, pero no están declarados como contenedores en este Compose. Los archivos disponibles no muestran sus endpoints ni permiten determinar cómo están configuradas la conectividad, la autenticación o las políticas de red en el despliegue. No se debe inferir que se comunican a través de `ia-net`.

Los detalles de TLS para el acceso a n8n también quedan pendientes: el proxy local escucha en HTTP/80 y el destino publicado por Compose está en loopback. Consulta [Nginx](nginx.md).

## Consideraciones

- `ia-net` es interna y ayuda a reducir la exposición directa de Ollama y Qdrant.
- n8n sirve como punto de coordinación entre las redes.
- Los usuarios no deben acceder directamente a Ollama o Qdrant.
- Los nombres DNS de Docker Compose permiten referenciar los contenedores dentro de las redes mediante sus nombres de servicio.
- Un `docker compose up -d` sin una lista de servicios inicia `pdf-extractor`, ya que no tiene perfil, aunque la herramienta sea auxiliar y no forme parte del flujo documental activo.
