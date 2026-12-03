# Integración con Discord

El componente `bot-discord` actúa como puente de comunicación entre Discord y n8n. No realiza recuperación RAG ni ejecuta modelos. La clasificación de mensajes sociales y el enrutamiento hacia agentes corresponden a los workflows de n8n, no al código del bot.

## Comunicación

1. Discord entrega un evento `messageCreate`.
2. El bot descarta mensajes de bots, mensajes fuera de un servidor y mensajes de canales sin ruta configurada.
3. El bot envía el mensaje y sus metadatos al webhook configurado para el canal.
4. n8n procesa la solicitud y devuelve texto; el cliente acepta una respuesta en texto plano o en campos `response`, `output`, `text` o `message`.
5. El bot divide respuestas mayores a 2000 caracteres y las envía a Discord.

El bot procesa mensajes por usuario mediante una cola secuencial y conserva mensajes procesados durante diez minutos para evitar duplicados.

La [exportación del workflow multiagente vigente](../workflows/Alex-RAG%20multiag%C3%A9ntico%20con%20Discord%20con%20SQL.json) muestra el webhook de entrada y una condición que dirige los saludos reconocidos al agente de comunicación y respuesta; las demás consultas pasan por el extractor y el validador antes de la respuesta final. El bot sigue siendo el puente de transporte y no implementa esa clasificación.

## Variables de entorno

La plantilla y los nombres están en [`.env.example`](../../.env.example):

- `DISCORD_TOKEN`: token de autenticación del bot.
- `DISCORD_CHANNEL_ROUTES`: objeto JSON que asigna IDs de canales a URLs de webhooks HTTP(S).
- `DISCORD_LEGACY_SQL_SESSION_CHANNEL_IDS`: canales con formato histórico de sesión SQL.
- `N8N_WEBHOOK_SECRET`: secreto compartido enviado en la cabecera `X-N8N-WEBHOOK-SECRET`.
- `DISCORD_REQUEST_TIMEOUT_MS`: tiempo máximo que el puente espera la respuesta de n8n, expresado en milisegundos. El valor de referencia en [`.env.example`](../../.env.example) es `10800000` ms (tres horas); si la variable no está definida, el código usa `120000` ms. Aumentar este timeout no acelera las ejecuciones, no aumenta la capacidad de procesamiento y no resuelve la contención de recursos del VPS.

Los valores reales no deben registrarse en Git.

## Rutas y sesiones

Cada canal debe aparecer en `DISCORD_CHANNEL_ROUTES`. Dos canales pueden compartir el mismo webhook.

El bot construye:

- sesión simple: `discord:<guildId>:<userId>`;
- sesión histórica SQL: `discord:postgres:<guildId>:<channelId>:<userId>`.

Los IDs históricos solo se aplican a canales incluidos en `DISCORD_LEGACY_SQL_SESSION_CHANNEL_IDS`; no cambian la selección del webhook.

## Payload enviado a n8n

El bot usa `POST` con JSON y envía la cabecera de autenticación `X-N8N-WEBHOOK-SECRET` y los campos:

- `message`;
- `sessionId`;
- `messageId`;
- `guildId`;
- `channelId`.

El secreto debe coincidir con la autenticación que configure el webhook en n8n. No se debe registrar ni publicar su valor.

## Permisos de Discord

El bot requiere las intents de servidor y mensajes de servidor, además de `Message Content Intent`, que debe habilitarse en el portal de Discord. Se recomienda conceder solo permisos para ver canales, leer historial y enviar mensajes.

## Despliegue

El servicio se construye con [`../../bot-discord/Dockerfile`](../../bot-discord/Dockerfile), que usa Node.js 22 Alpine, instala dependencias de producción y ejecuta `src/index.js` como usuario `node`.

El repositorio define estos comandos para ejecutar las pruebas y construir el contenedor:

```bash
npm --prefix bot-discord test
docker compose build discord-bot
```

Las pruebas del bot son pruebas automatizadas locales; su presencia no demuestra por sí sola el estado del servicio desplegado ni el funcionamiento de los workflows de n8n.

## Seguridad

- No publiques `DISCORD_TOKEN` ni `N8N_WEBHOOK_SECRET`.
- Autentica los webhooks configurados en n8n.
- No uses canales o rutas no controlados.
- Limita permisos de Discord a los necesarios.
- Mantén actualizadas las dependencias del contenedor.
