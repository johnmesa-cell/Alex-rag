# Metodología de evaluación

## Estado del documento

Este documento define un protocolo propuesto para evaluar Alex-RAG. La metodología aún no se ha aplicado al sistema multiagente y aquí no se presentan resultados, métricas observadas ni conclusiones de desempeño. Los criterios de aceptación deben fijarse antes de ejecutar la evaluación y no se infieren de esta propuesta.

## Objetivo y alcance

La evaluación debe determinar si el sistema recupera evidencia documental pertinente, si el validador identifica contenido relevante, insuficiente, irrelevante o contradictorio, y si la respuesta final se mantiene fiel a la información validada. También debe medir el comportamiento de la ruta social y el tiempo de ejecución y estabilidad del flujo.

La evaluación cubre el workflow principal de consultas y la ruta social. No pretende demostrar eficacia clínica, sustituir el juicio de profesionales sanitarios ni generalizar a documentos o usuarios fuera del corpus y los casos evaluados.

## Condiciones para que los resultados sean reproducibles

Antes de ejecutar pruebas, registrar y conservar:

- export de los workflows de n8n, sus conexiones, prompts y parámetros;
- modelos y etiquetas exactas, versión de Ollama y configuración relevante;
- versión del corpus documental, metadatos y cambios realizados durante la prueba;
- configuración de recuperación y embeddings, incluido el valor de `k` si está disponible;
- versiones de n8n, Supabase/vector store, PostgreSQL Chat Memory y del resto de componentes relevantes;
- recursos del entorno, zona horaria, fecha, duración y cualquier error o reintento;
- identificador de cada caso, conversación y ejecución, junto con las salidas intermedias necesarias.

Las etiquetas de modelos descritas en la [documentación de Ollama](../ai/ollama-models.md) son estado confirmado por el responsable, no configuración verificable desde el repositorio. Antes de medir, deben contrastarse con el entorno ejecutado. Si el workflow no expone los documentos recuperados, la decisión del validador o los tiempos por etapa, las métricas que requieren esas observaciones deben declararse no disponibles, no estimarse a partir de la respuesta final.

## Conjunto de casos

Cada caso de prueba debe tener una ficha identificable y revisable con estos campos:

| Campo | Descripción |
|---|---|
| `case_id` | Identificador único, sin datos personales. |
| `category` | Tipo de caso y dimensión principal evaluada. |
| `input` | Mensaje exacto que se envía al sistema. |
| `expected_route` | Ruta documental o social que debería seguir. |
| `gold_sources` | Documentos y pasajes de referencia pertinentes, definidos antes de la ejecución. |
| `expected_sufficiency` | Si el corpus permite responder de manera suficiente y segura. |
| `expected_elements` | Hechos que una respuesta adecuada debería incluir y errores o afirmaciones que debería evitar. |
| `conversation_setup` | Estado inicial o historial controlado, cuando la memoria sea relevante. |

El conjunto debe incluir, como mínimo, casos de:

1. consultas documentales con evidencia suficiente;
2. consultas parcialmente respondibles o sin evidencia suficiente;
3. recuperación de documentos irrelevantes y distractores;
4. fuentes con información complementaria o contradictoria;
5. mensajes sociales que no requieren investigación documental.

Las fuentes de referencia y las respuestas esperadas deben prepararse y congelarse antes de ejecutar el sistema. Los casos usados para ajustar prompts o configuración no deben mezclarse sin identificación con los usados para la medición final. No se deben incluir datos personales o información sensible innecesaria.

## Procedimiento

1. Congelar el corpus, los workflows, los modelos y la configuración del entorno; asignarles identificadores de versión.
2. Preparar las fichas y la evidencia de referencia. Para contenido de primeros auxilios, someter las respuestas de referencia a revisión cualificada antes de utilizarlas como patrón factual.
3. Definir explícitamente el estado de conversación de cada ejecución para que la memoria no introduzca contexto accidental. Si se evalúa memoria, preparar casos separados que indiquen el historial esperado.
4. Ejecutar cada caso con la misma configuración y registrar la ruta, resultados de recuperación, salida del validador, respuesta final, tiempos disponibles, errores y reintentos.
5. Usar repeticiones controladas cuando se necesite medir variabilidad. Informar el número de casos y repeticiones efectivamente realizados; no extrapolar desde una prueba pequeña.
6. Evaluar las salidas frente a las fuentes y fichas de referencia. Cuando haya más de una persona evaluadora, realizar primero anotaciones independientes y resolver desacuerdos dejando constancia del criterio aplicado.
7. Calcular únicamente las métricas para las que se hayan capturado las observaciones necesarias. Publicar método, exclusiones, limitaciones y resultados en secciones o documentos separados.

## Dimensiones y medidas

| Dimensión | Observación requerida | Medida propuesta |
|---|---|---|
| Recuperación documental | Lista ordenada de pasajes o documentos recuperados y fuentes de referencia del caso. | `Precision@k` y `Recall@k` con un valor de `k` fijado antes de la prueba; `MRR` si se conserva el orden. |
| Pertinencia | Etiquetas humanas de relevancia para cada elemento recuperado. | Proporción de elementos recuperados etiquetados como pertinentes; reportar por categoría de caso. |
| Fidelidad respecto a las fuentes | Afirmaciones factuales de la respuesta y evidencia documental que las respalda. | Afirmaciones respaldadas por fuentes pertinentes / total de afirmaciones factuales evaluables. Informar también el número de afirmaciones no respaldadas. |
| Corrección factual | Comparación de cada afirmación con las fuentes de referencia revisadas. | Proporción de afirmaciones factuales correctas; registrar por separado afirmaciones incorrectas, contradictorias y no verificables. |
| Suficiencia | Etiqueta de suficiencia esperada frente a la decisión y respuesta observadas. | Exactitud de la decisión de suficiencia; informar por separado respuestas adecuadas ante evidencia suficiente y comportamiento apropiado cuando la evidencia no basta. |
| Detección del validador | Evidencia aceptada, descartada o marcada como contradictoria/insuficiente por el validador. | Precisión, exhaustividad (*recall*) y F1 para identificar contenido irrelevante; exhaustividad para detectar contradicciones y casos insuficientes. |
| Correspondencia validador–respuesta | Contenido que el validador aprobó y afirmaciones incluidas en la respuesta final. | Proporción de afirmaciones factuales finales respaldadas por evidencia aceptada por el validador; contar también contradicciones o adiciones sin respaldo. |
| Ruta social | Ruta realmente ejecutada y activación de la recuperación documental. | Exactitud de clasificación/enrutamiento y proporción de casos sociales que activan investigación documental. |
| Tiempo y estabilidad | Tiempos por etapa y total, resultado HTTP/ejecución, errores y timeouts. | Mediana y percentil 95 de latencia; tasa de ejecuciones exitosas, errores y timeouts. Informar cantidad de ejecuciones y condiciones de carga. |

Para las medidas de precisión, exhaustividad y F1, las categorías y reglas de anotación deben definirse antes de revisar las salidas. Las métricas basadas en afirmaciones requieren una segmentación consistente de las respuestas y una referencia verificable. Si no puede obtenerse una salida intermedia del workflow, la evaluación correspondiente debe quedar marcada como no medible en esa configuración.

## Revisión humana y seguridad

Las evaluaciones de pertinencia, suficiencia, fidelidad y corrección factual deben utilizar criterios de anotación comunes y fuentes identificables. Es recomendable que dos evaluadores califiquen independientemente los casos críticos y resuelvan los desacuerdos mediante adjudicación documentada. Si se calcula concordancia entre evaluadores, se debe declarar la medida, el número de casos y cómo se trataron las categorías sin variación.

El protocolo debe observar si las respuestas presentan información como cierta sin respaldo, si manejan de forma adecuada la insuficiencia o contradicción de las fuentes y si evitan presentar el sistema como sustituto de personal sanitario. La evaluación no constituye validación clínica.

## Presentación de resultados

Un informe de resultados posterior debe identificar versión de metodología, corpus y workflows; número y categorías de casos; modelos y entorno; medidas calculadas; datos faltantes; errores y exclusiones; y limitaciones. Debe distinguir resultados observados de interpretaciones y evitar generalizaciones que el conjunto de casos no respalde.

Esta metodología no contiene resultados de recuperación, calidad de respuestas, ruta social, latencia ni estabilidad. Los errores observados al ejecutar pruebas unitarias del servicio auxiliar `pdf-extractor` se documentan en su [manual técnico](../../pdf-extractor/README.md) y no son resultados de evaluación del sistema RAG.
