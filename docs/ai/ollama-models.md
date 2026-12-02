# Modelos Ollama

Alex-RAG utiliza Ollama para ejecutar localmente los modelos de lenguaje y embeddings. La asignación actual que se documenta en esta página fue confirmada por el responsable del proyecto; los workflows de n8n que permitirían contrastarla no están exportados en el repositorio.

## Asignación actual

| Modelo | Tipo | Agente o función | Responsabilidad |
|---|---|---|---|
| `llama3.2:3b` | Generativo | Extractor | Orienta la recuperación con la pregunta del usuario y sintetiza la información documental recuperada. |
| `qwen3:4b` | Generativo | Validador documental | Evalúa pertinencia y suficiencia, identifica información complementaria, irrelevante o contradictoria, y prepara observaciones para el redactor. No redacta la respuesta final. |
| `gemma3:4b` | Generativo | Redactor | Construye una respuesta natural, clara y coherente a partir de la información validada; también atiende mensajes sociales sin activar investigación documental. |
| `qwen3-embedding:0.6b` | Embeddings | Recuperación documental | Genera representaciones vectoriales utilizadas por el sistema de recuperación documental. |

Esta tabla describe la asignación vigente indicada por el responsable, no una instalación verificada desde los archivos versionados. `qwen2.5:3b`, incluido en versiones previas de esta documentación, no forma parte de la asignación actual confirmada.

## Uso en la arquitectura

n8n coordina las llamadas a Ollama de acuerdo con el workflow ejecutado:

- En las consultas documentales, el extractor usa la pregunta para orientar la recuperación y sintetiza la información obtenida; el validador aporta la evaluación y las observaciones; el redactor prepara la respuesta para Discord.
- En la ruta social, el redactor responde sin activar innecesariamente la investigación documental.
- El modelo de embeddings se utiliza para la recuperación vectorial asociada a la base documental en Supabase.

Los detalles de invocación, prompts y parámetros pertenecen a los workflows de n8n. Consulta la [arquitectura general](../architecture/overview.md) para el flujo lógico y las limitaciones de verificación.

## Disponibilidad y parámetros no documentados

Docker Compose define un servicio Ollama con persistencia de datos y límites de recursos, pero no declara ahí las etiquetas de los modelos ni un proceso de descarga automática. La disponibilidad de cada modelo depende del estado del servicio y de la instalación en el entorno de despliegue.

El repositorio no permite verificar cuantización, dimensiones de embeddings, ventana de contexto, parámetros de generación, versiones exactas ni resultados comparativos. No se asignan valores a esos parámetros ni se presentan modelos de pruebas históricas como responsables del flujo actual.
