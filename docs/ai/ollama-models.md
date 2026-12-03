# Modelos Ollama

Alex-RAG utiliza Ollama para ejecutar localmente los modelos de lenguaje y embeddings. Las etiquetas y conexiones que se indican a continuación se verifican en la [exportación del workflow multiagente vigente](../workflows/Alex-RAG%20multiag%C3%A9ntico%20con%20Discord%20con%20SQL.json).

## Asignación actual

| Modelo | Tipo | Agente o función | Responsabilidad |
|---|---|---|---|
| `llama3.2:3b` | Generativo | Extractor | Orienta la recuperación con la pregunta del usuario y sintetiza la información documental recuperada. |
| `qwen3:4b` | Generativo | Validador documental | Evalúa pertinencia y suficiencia, identifica información complementaria, irrelevante o contradictoria, y prepara observaciones para el redactor. No redacta la respuesta final. |
| `gemma3:4b` | Generativo | Redactor | Construye una respuesta natural, clara y coherente a partir de la información validada; también atiende mensajes sociales sin activar investigación documental. |
| `qwen3-embedding:0.6b` | Embeddings | Recuperación documental | Genera representaciones vectoriales utilizadas por el sistema de recuperación documental. |

La exportación vigente conecta cada modelo generativo con el agente correspondiente y el modelo de embeddings con el vector store de Supabase. `qwen2.5:3b`, incluido en versiones previas de esta documentación, no aparece como modelo del workflow actual.

## Uso en la arquitectura

n8n coordina las llamadas a Ollama de acuerdo con el workflow ejecutado:

- En las consultas documentales, el extractor usa la pregunta para orientar la recuperación y sintetiza la información obtenida; el validador aporta la evaluación y las observaciones; el redactor prepara la respuesta para Discord.
- En la ruta social, el redactor responde sin activar innecesariamente la investigación documental.
- El modelo de embeddings se utiliza para la recuperación vectorial asociada a la base documental en Supabase.

Los detalles de invocación, prompts y parámetros están en las exportaciones de n8n. Para distinguir el workflow vigente de las versiones anteriores, consulta la [arquitectura general](../architecture/overview.md) y el [inventario de workflows](../workflows/README.md).

## Disponibilidad y parámetros no documentados

Docker Compose define un servicio Ollama con persistencia de datos y límites de recursos, pero no declara ahí las etiquetas de los modelos ni un proceso de descarga automática. Las exportaciones identifican qué etiquetas usan los nodos; no prueban que esos modelos estén instalados o disponibles en la instancia desplegada.

El repositorio no permite verificar cuantización, dimensiones de embeddings, ventana de contexto, parámetros de generación, versiones exactas ni resultados comparativos. No se asignan valores a esos parámetros ni se presentan modelos de pruebas históricas como responsables del flujo actual.
