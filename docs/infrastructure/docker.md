# Infraestructura Docker

La infraestructura se declara en [`../../docker-compose.yml`](../../docker-compose.yml). Los siguientes datos corresponden al archivo vigente.

## Servicios

| Servicio | Contenedor | Imagen | Puertos | Función |
|---|---|---|---|---|
| `n8n` | `alex-n8n` | `docker.n8n.io/n8nio/n8n:latest` | `127.0.0.1:5678:5678` | Orquestación y ejecución de workflows. |
| `ollama` | `alex-ollama` | `ollama/ollama:latest` | Sin puertos publicados | Ejecución local de modelos con perfil `ia`. |
| `qdrant` | `alex-qdrant` | `qdrant/qdrant:latest` | Sin puertos publicados | Base de datos vectorial opcional con perfil `ia`. |
| `discord-bot` | `alex-discord-bot` | Construida desde `bot-discord/Dockerfile` | Sin puertos publicados | Puente entre Discord y los webhooks de n8n. |
| `pdf-extractor` | `alex-pdf-extractor` | Construida desde `pdf-extractor/Dockerfile` | Sin puertos publicados | Herramienta auxiliar de extracción temporal de PDF, accesible desde `ia-net`; no forma parte del workflow documental activo. |

Todos los servicios tienen `restart: unless-stopped`.

## Volúmenes

- `n8n_data`: persistencia de n8n en `/home/node/.n8n`.
- `ollama_data`: modelos y datos de Ollama en `/root/.ollama`.
- `qdrant_data`: almacenamiento de Qdrant en `/qdrant/storage`.

El servicio `pdf-extractor` no monta volúmenes persistentes; usa `/tmp` efímero, un `tmpfs` de 256 MiB y límites de 512 MiB de memoria y 1 CPU. Su límite de carga predeterminado es 50 MiB. Consulta [su guía](../../pdf-extractor/README.md) para conocer su API y una posible integración con n8n.

## Perfiles

Ollama y Qdrant pertenecen al perfil `ia`; Compose no los inicia en una ejecución normal sin activar el perfil. Qdrant está definido como componente opcional y no se considera parte de la recuperación documental activa, que usa Supabase según el estado confirmado por el responsable del proyecto.

`pdf-extractor` no tiene perfil. Por ello, `docker compose up -d` sin una lista de servicios lo inicia junto con los demás servicios sin perfil, aunque la herramienta no se use en el procesamiento documental activo. Si se indican servicios explícitos en el comando `up`, Compose inicia los servicios solicitados y sus dependencias, no todos los servicios definidos.

Supabase y PostgreSQL Chat Memory no son servicios declarados en este archivo Compose. Su uso desde n8n está confirmado por el responsable, pero sus conexiones y configuraciones no se pueden verificar en los archivos locales disponibles.

## Configuración de n8n

n8n recibe mediante variables de entorno el host, puerto, protocolo, uso de cookies seguras, clave de cifrado, zona horaria y número de saltos de proxy. También monta el certificado local `certificates/prod-ca-2021.crt` en modo lectura dentro del contenedor.

Compose define `N8N_WEBHOOK_URL=https://${N8N_HOST}/`, mientras que `.env.example` usa `N8N_HOST=localhost` y `N8N_PROTOCOL=http`. La configuración Nginx incluida escucha en HTTP/80. Estos archivos no aclaran dónde termina TLS en el despliegue real; consulta [Nginx](nginx.md) y verifica el entorno antes de describir como confirmado el esquema público.

## Recursos de Ollama

Ollama se limita a:

- un máximo de un modelo paralelo;
- un máximo de un modelo cargado;
- mantenimiento del modelo cargado durante 5 minutos;
- 7 GB de memoria;
- 1.5 CPU.

## Variables de entorno

La plantilla segura está en [`.env.example`](../../.env.example). Los valores reales deben quedar en `.env`, que está excluido de Git. Las variables declaradas cubren n8n, Discord y los secretos compartidos con los webhooks.

No copies claves reales a esta documentación ni a `.env.example`.

## Seguridad

- n8n escucha únicamente en la interfaz loopback del host.
- El bot no publica puertos.
- Ollama y Qdrant no publican puertos.
- `pdf-extractor` tampoco publica puertos; solo es accesible desde redes Docker conectadas.
- `ia-net` es una red Docker interna.
- El certificado montado es de lectura.
- Se debe proteger `.env` y el acceso al servidor.
