# Guía de despliegue y mantenimiento

Esta guía incluye únicamente operaciones comprobables mediante los archivos actuales.

## Requisitos

- Docker con Docker Compose.
- Archivo `.env` basado en `.env.example`.
- Acceso a Nginx si se usa el proxy inverso incluido.
- Bot registrado en Discord con permisos e intent configurados.
- Servicio de n8n disponible y Ollama iniciado cuando los workflows que se vayan a utilizar lo requieran.
- Acceso a Supabase y a PostgreSQL Chat Memory según las conexiones configuradas en n8n.

Supabase y PostgreSQL Chat Memory forman parte de la arquitectura funcional confirmada por el responsable, pero no se provisionan en el Compose del repositorio. Sus endpoints, credenciales y requisitos de red deben verificarse en el entorno de despliegue.

## Preparación

1. Copia la plantilla de variables:

```bash
cp .env.example .env
```

2. Completa las variables sin publicar los valores reales.
3. Configura las rutas de canales y los webhooks de n8n en `DISCORD_CHANNEL_ROUTES`.
4. Añade el secreto compartido en `N8N_WEBHOOK_SECRET`.
5. Confirma que n8n y el certificado montado están disponibles.

## Inicio de servicios según perfiles

`n8n`, `discord-bot` y `pdf-extractor` no tienen perfil asignado. Al indicar servicios explícitos, se inician los servicios solicitados y sus dependencias:

```bash
docker compose up -d n8n discord-bot
```

Este comando no inicia `pdf-extractor`, porque no se incluyó entre los servicios solicitados. El extractor es una herramienta auxiliar y no forma parte del workflow documental activo.

Para iniciar Ollama junto con n8n y Discord, sin iniciar Qdrant ni el extractor:

```bash
docker compose --profile ia up -d n8n ollama discord-bot
```

`ollama` y `qdrant` pertenecen al perfil `ia`. Para iniciar todos los servicios del archivo Compose, incluidos Ollama, Qdrant y el extractor auxiliar:

```bash
docker compose --profile ia up -d
```

Un `docker compose up -d` sin una lista de servicios inicia los servicios sin perfil, incluido `pdf-extractor`, pero no inicia Ollama ni Qdrant. Qdrant no se considera necesario para la recuperación documental activa, que usa Supabase según el estado confirmado por el responsable del proyecto.

Selecciona los servicios explícitamente si no necesitas iniciar la herramienta de extracción PDF. El extractor no publica puertos en el host; consulta [su guía](../../pdf-extractor/README.md) para el uso de su API desde una red Docker.

## Bot de Discord

Construye y valida el bot:

```bash
npm --prefix bot-discord test
docker compose build discord-bot
docker compose up -d discord-bot
```

No se consideran confirmados otros scripts o procesos de administración del bot si no existen en el repositorio.

## Nginx

Consulta la configuración disponible en [`../infrastructure/nginx.md`](../infrastructure/nginx.md). Antes de habilitarla, valida DNS, escucha local de n8n y sintaxis de Nginx.

```bash
sudo nginx -t
sudo systemctl reload nginx
```

El bloque actual ofrece HTTP en el puerto 80 y no incluye TLS.

Los archivos del repositorio no permiten confirmar dónde termina TLS en el despliegue real. Compose configura una URL de webhook `https://`, mientras que `.env.example` usa `localhost` y `http`; verifica los valores reales y el proxy antes de exponer n8n.

## Persistencia

Los volúmenes Docker persisten:

- datos de n8n;
- modelos y datos de Ollama;
- datos de Qdrant.

Conviene mantener copias de seguridad de los volúmenes y de la configuración, siguiendo las políticas del servidor.

## Actualización

Las imágenes de n8n, Ollama y Qdrant usan la etiqueta `latest`. Antes de actualizar:

- revisa cambios de compatibilidad;
- realiza copia de seguridad;
- valida variables y volúmenes;
- prueba los workflows vigentes;
- verifica Discord y Nginx.

La disponibilidad de los modelos asignados y la conectividad de Supabase y PostgreSQL Chat Memory dependen del entorno desplegado; no están verificadas por los archivos Compose.

## Diagnóstico básico

```bash
docker compose ps
docker compose logs n8n
docker compose logs discord-bot
```

Para Ollama o Qdrant con el perfil activo:

```bash
docker compose --profile ia logs ollama
docker compose --profile ia logs qdrant
```
