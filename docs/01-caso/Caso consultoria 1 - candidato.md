
<!-- Estilo para resalta informacion importante -->
<style>
  mark {
    background-color: #fef08a;
    color: #000;
    padding: 0 4px;
    border-radius: 2px;
  }
</style>

# Prueba técnica 1

## Caso de Negocio: Gestión de Costos Operativos en un Proyecto de Construcción

Una <mark>empresa del sector constructorse encuentra en la fase de planificación</mark>  de un proyecto con una ventana de ejecución definida. Durante este período, la empresa deberá <mark>gestionar el suministro continuo de dos tipos de equipos críticos para las operaciones en campo</mark>. Históricamente, <mark>el costo de adquisición de estos equipos ha mostrado comportamientos variables que la empresa no ha logrado anticipar con precisión, lo que ha generado desviaciones presupuestales recurrentes</mark>.

La gerencia sospecha que <mark>los precios de los equipos guardan alguna relación con la dinámica de ciertos insumos del mercado de materias primas, pero no cuenta con un modelo formal que respalde esta hipótesis ni con claridad sobre cuáles insumos son realmente determinantes para cada tipo de equipo</mark>. Se ha contratado a un consultor para que, a partir del análisis de la información histórica disponible, <mark>proponga una metodología que permita estimar el costo de los equipos de forma sistemática y sostenible en el tiempo, y que adicionalmente sirva como insumo para la planeación financiera del proyecto en los meses venideros</mark>.

El consultor tendrá acceso a un conjunto de datos históricos que incluye series de precios de mercado de distintas materias primas y los precios de adquisición registrados para cada tipo de equipo. No toda la información disponible es necesariamente relevante, y parte del valor del análisis estará en <mark>identificar qué variables explican el comportamiento observado y cuáles constituyen ruido</mark>. Con base en los hallazgos, el consultor deberá también <mark>proyectar el comportamiento esperado de los costos hacia el futuro, con el horizonte temporal que considere adecuado y justificado según la naturaleza de los datos</mark>.

### Beneficios Esperados:

- Contar con un mecanismo reproducible para anticipar costos de equipos antes del inicio de cada fase del proyecto.
- Reducir las desviaciones presupuestales asociadas a la volatilidad en los precios de insumos.
- Establecer una base analítica que permita evaluar y comparar proveedores de forma objetiva.

### Entregables:

- <mark>Código funcional</mark>
- **Proyección de costos:** Una vez identificada la relación entre las materias primas y los precios de los equipos, el consultor deberá <mark>proyectar el costo esperado de cada equipo para los meses requeridos por el proyecto</mark>. La proyección debe <mark>contemplar la incertidumbre inherente a las estimaciones e incluir, cuando sea pertinente, rangos o intervalos de confianza</mark>. El candidato deberá <mark>justificar el horizonte de predicción elegido y la metodología de pronóstico utilizada</mark>.
- **Presentación de resultados en un Agente de IA:** El candidato deberá <mark>exponer los hallazgos de su análisis a través de un agente conversacional o interactivo basado en inteligencia artificial</mark>. Este agente debe <mark>permitir al evaluador realizar preguntas sobre los resultados obtenidos</mark> y, adicionalmente, <mark>combinar el pronóstico generado por el modelo con conocimiento externo de mercado (tendencias de precios, noticias del sector, contexto económico, entre otros) para enriquecer y complementar el análisis final</mark>. Como parte de este entregable, se espera que el candidato <mark>explique la diferencia entre un sistema de *inteligencia artificial convencional* (modelo que predice, clasifica o genera a partir de datos) y un *agente de IA* (sistema autónomo que percibe su entorno, toma decisiones y ejecuta acciones para alcanzar un objetivo), destacando conceptos como autonomía, uso de herramientas, memoria y capacidad de acción</mark>.
- **Arquitectura propuesta en la nube:** El candidato deberá <mark>diseñar y documentar una arquitectura cloud en AWS, Azure o GCP que soporte la solución completa: ingesta y almacenamiento de datos, procesamiento analítico, ejecución del modelo y exposición de resultados</mark>. El diagrama puede presentarse en cualquier herramienta de diagramación (draw.io, Lucidchart, etc.).
- **Informe con los siguientes títulos:**
  - Explicación del caso
  - Supuestos
  - Formas para resolver el caso y la opción tomada en esta prueba
  - Resultados del análisis de los datos y los modelos
  - Proyección de costos y horizonte de predicción
  - Futuros ajustes o mejoras
  - Apreciaciones y comentarios del caso (opcional)

### Notas adicionales:

- En la prueba se evaluará lo siguiente con su respectivo peso:
  - Esfuerzo: 30%
  - Investigación: 20%
  - Entendimiento del problema o análisis: 20%
  - Creatividad: 10%
  - Conocimiento técnico: 10% (técnicas y modelos utilizados o propuestos, resultados del modelo)
  - Comunicación de resultados: 10%
- Hay ítems opcionales que pueden aportar a la evaluación final
  - Proactividad: 10%
  - 5% adicional al puntaje final por calidad en el código entregado
  - 5% adicional por realizar la prueba en Azure, AWS o GCP
  - 5% adicional por presentación
- Para pasar la prueba no es obligatorio terminar todo. Varios de los ítems a evaluar no son tangibles.
- Se recomienda presentar el código en un repositorio, usando markdown entre otros.
