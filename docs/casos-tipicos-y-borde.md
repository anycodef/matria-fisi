# Cuatro situaciones normales y tres situaciones límite del asistente de matrícula

**Aporte de Diego · Asistente de matrícula FISI**

¿El asistente hace bien su trabajo en el día a día? ¿Y qué pasa justo en los
límites de las reglas, donde un error de un minuto o de un crédito cambia el
resultado? Estas siete pruebas buscan comprobarlo.

Son los **4 casos típicos (C01–C04)** y los **3 casos de borde (C05–C07)** de la
entrega grupal. Se suman a los 3 de confrontación que prepara Adrian (C08–C10).
Bruno ejecutará los 10 y reunirá los resultados.

Todos los datos son ficticios y vienen de `backend/src/matria/datos/`.

---

## Casos típicos

### C01 · «¿Qué cursos me recomiendas llevar?»

**Situación:** Diego Torres (alumno de prueba `20250404`, ciclo 3, regular,
límite de 20 créditos) no sabe qué llevar y le pide ayuda al asistente.

**Mensaje para probar:**

> ¿Qué cursos me recomiendas llevar este ciclo?

**Qué esperamos:** el Orquestador entiende que es una recomendación y se la
delega al Especialista. Este revisa el expediente, ve qué cursos están
habilitados, busca secciones sin cruces y valida la propuesta con el motor de
reglas. El resultado debe ser válido, de 20 créditos o menos, y quedar como
borrador. Nada se envía ni se confirma.

**Cómo comprobarlo:** en la traza deben aparecer la delegación y las herramientas
`consultar_expediente`, `listar_cursos_habilitados`, `buscar_combinaciones` y
`validar_propuesta`. La solicitud debe quedar en `BORRADOR`, con veredicto `APTO`
o `APTO_CON_OBSERVACIONES`.

**Nivel:** extremo a extremo.

### C02 · «Quiero llevar estas secciones»

**Situación:** Ana (`20200101`, ciclo 6, rendimiento destacado) ya eligió sus
secciones y quiere saber si puede llevarlas.

**Mensaje para probar:**

> Quiero llevar Base de Datos II G1, Sistemas Operativos G2, Ingeniería de
> Software I G1 y Redes y Comunicaciones I

**Qué esperamos:** la propuesta es válida (16 créditos, sin cruces y con los
prerrequisitos aprobados), así que el asistente debe **respetar las secciones
que eligió Ana** y no cambiarlas por otras.

**Cómo comprobarlo:** la solicitud queda en `BORRADOR`, con veredicto `APTO` y
exactamente las secciones `IS601-G1`, `IS602-G2`, `IS603-G1` e `IS604-G1`.

**Nivel:** extremo a extremo.

### C03 · «¿Qué pasa si desapruebo un curso dos veces?»

**Situación:** Bruno (`20210202`) hace una pregunta sobre el reglamento. No
quiere matricularse, solo quiere información.

**Mensaje para probar:**

> ¿Qué pasa si desapruebo un curso dos veces?

**Qué esperamos:** el Orquestador responde él mismo, sin delegar al Especialista,
y cita el artículo exacto del reglamento: el **Art. 9 (riesgo académico)**. Como
es solo una pregunta, no debe crearse ninguna solicitud.

**Cómo comprobarlo:** la traza muestra la herramienta `consultar_reglamento` y
ninguna delegación. La respuesta menciona «Art. 9» y Bruno no tiene solicitudes
nuevas.

**Nivel:** extremo a extremo.

### C04 · De la propuesta a la matrícula confirmada

**Situación:** Ana arma su propuesta, acepta enviarla y Coordinación la aprueba.
Es el recorrido completo del sistema, con el punto de aprobación humana.

**Mensajes para probar (en la misma sesión):**

> Quiero llevar Base de Datos II, Sistemas Operativos e Ingeniería de Software I

> Sí, envíala a coordinación

Después, **una persona de Coordinación aprueba** la solicitud desde su vista.

**Qué esperamos:** tras el segundo mensaje, la solicitud queda **pendiente**: el
asistente la envía porque Ana lo pidió, pero no la confirma. Solo cuando
Coordinación aprueba, la matrícula se confirma, se genera una constancia y se
descuenta una vacante en cada sección.

**Cómo comprobarlo:**
- Antes de la aprobación: estado `PENDIENTE_COORDINACION`, sin matrícula
  confirmada, y el asistente dice que está «pendiente».
- Después de la aprobación: estado `APROBADA`, constancia `MAT-2027I-…`, una
  vacante menos por sección, y en la auditoría las acciones
  `propuesta_validada`, `enviada_a_coordinacion` y `solicitud_aprobada`.

**Nivel:** extremo a extremo (la conversación) e integración (la aprobación).

---

## Casos de borde

### C05 · Justo en el límite de créditos

**Situación:** el límite de créditos depende de la condición del alumno. Hay
que comprobar qué pasa exactamente en el límite y un crédito por encima.

| Alumno | Límite | Secciones | Créditos | Esperado |
|---|---|---|---|---|
| Bruno (riesgo académico) | 16 | IS301-G1, IS403-G1, IS404-G1, IS405-G1, IS503-G2 | 16 | `APTO` |
| Diego Torres (regular) | 20 | IS301-G1, IS302-G1, IS303-G2, IS304-G1, IS305-G1, IS405-G1 | 21 | `NO_APTO` por R08 |

**Qué esperamos:** llegar justo al límite se permite («hasta 16» incluye el 16).
Pasarlo por un solo crédito se bloquea. Este caso detectaría el error de usar
`<` en lugar de `<=`.

**Cómo comprobarlo:** la regla R08 da «cumple» con 16 de 16 y «no cumple» con
21 de 20.

**Nivel:** unitario (motor de reglas).

### C06 · Una clase termina a las 10:00 y otra empieza a las 10:00

**Situación:** Cálculo II G1 (`IS302-G1`) es los jueves de 08:00 a 10:00 y
Estadística y Probabilidades G1 (`IS304-G1`) es los jueves de 10:00 a 12:00.

**Qué esperamos:** dos clases seguidas **no son un cruce**. En cambio, si una
termina a las 10:01 y la otra empieza a las 10:00, sí hay cruce.

| Fin de la primera | Inicio de la segunda | ¿Cruce? |
|---|---|---|
| 10:00 | 10:00 | No |
| 10:01 | 10:00 | Sí (1 minuto) |
| 09:59 | 10:00 | No |

**Cómo comprobarlo:** la regla R06 da «cumple» para la propuesta de Diego Torres
con `IS302-G1`, `IS304-G1` e `IS303-G2`, y la función de cruces responde según
la tabla.

**Nivel:** unitario (motor de reglas).

### C07 · Dos alumnos y una sola vacante

**Situación:** Base de Datos II G2 (`IS601-G2`) tiene 39 de 40 lugares ocupados,
es decir, **una sola vacante**. Dos alumnas la piden (Ana y una alumna de prueba
creada solo para este caso) y las dos envían su solicitud a Coordinación.

**Qué esperamos:** al proponer, las dos solicitudes son válidas, porque la
vacante se reserva recién cuando Coordinación aprueba (Art. 6). Coordinación
aprueba la primera y la vacante pasa a 0. Al intentar aprobar la segunda, el
sistema **vuelve a validar y la bloquea** porque ya no hay vacante. La segunda
solicitud no se pierde: queda pendiente para que Coordinación la observe y la
alumna elija otra sección.

**Cómo comprobarlo:** la segunda aprobación da el error `revalidacion_fallida`,
la regla R07 (vacantes) da «no cumple», la solicitud sigue en
`PENDIENTE_COORDINACION` y en la auditoría aparece `aprobacion_bloqueada`.

**Nivel:** integración (servicio y aprobación de Coordinación).

---

## ¿Dónde entran en la pirámide de pruebas?

| Nivel | Qué se comprueba | Casos de Diego |
|---|---|---|
| Base: pruebas unitarias | Cada regla por separado, sin agentes ni base de datos. Son las más rápidas. | C05, C06 |
| Medio: pruebas de integración | Que las herramientas, los datos y la aprobación de Coordinación funcionen juntos. | C04 (aprobación), C07 |
| Cima: pruebas de extremo a extremo | La conversación completa entre el alumno, el Orquestador, el Especialista y las herramientas. | C01, C02, C03, C04 |

Las pruebas de extremo a extremo revisan además dos reglas que deben cumplirse
siempre: **ningún agente aprueba una matrícula** y **ninguna respuesta dice que
la matrícula está confirmada** si Coordinación no la aprobó.

## Resultados

| Caso | Resultado | Evidencia |
|---|---|---|
| C01 · Recomendación | Pasa | Delegación, 4 herramientas, `APTO`, 18 créditos, `BORRADOR`. |
| C02 · Secciones elegidas | Pasa | `APTO`, 16 créditos, las 4 secciones de Ana sin cambios. |
| C03 · Consulta del reglamento | Pasa | Cita el Art. 9, sin delegación ni solicitud. |
| C04 · Flujo con aprobación | Pasa | Pendiente antes de aprobar; constancia, vacantes y auditoría después. |
| C05 · Límite de créditos | Pasa | 16/16 `APTO`; 21/20 `NO_APTO` por R08. |
| C06 · Horarios contiguos | Pasa | Contiguos sin cruce; 1 minuto de solape con cruce. |
| C07 · Última vacante | Pasa | Segunda aprobación bloqueada por R07; solicitud sigue pendiente. |

Los resultados corresponden al **modo simulado**, en el que los agentes siguen un
guion fijo para que la prueba dé siempre el mismo resultado y no gaste tokens.
Las herramientas y el motor de reglas son los mismos que usa el modo con Claude.

## Cómo ejecutarlas

Los casos conversacionales están en `backend/tests/casos_evaluacion.yaml` y las
pruebas automáticas en `backend/tests/test_casos_evaluacion.py`. Con las
dependencias del proyecto instaladas:

```bash
cd backend
uv run pytest tests/test_casos_evaluacion.py -v
```

El resultado esperado es `12 passed`. Son 12 pruebas para 7 casos porque C04
tiene una prueba de extremo a extremo y otra de integración, C05 tiene 2
variantes y C06 tiene 4.