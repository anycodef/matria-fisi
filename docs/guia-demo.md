# Guía de demostración (≈ 10 minutos)

Guion para presentar MatrIA FISI mostrando a la vez **la experiencia del estudiante** y
**el funcionamiento interno de los agentes**. Funciona igual en modo simulado y con Claude.

Antes de empezar: `make api` y `make web`, abre `http://localhost:5173` y pulsa
**Reiniciar datos de demostración** en la barra lateral.

```mermaid
journey
    title Recorrido de la demo
    section Estudiante
      Pide cursos con cruce: 5: Ana
      Recibe dictamen y horario: 5: Ana
      Envía con consentimiento: 4: Ana
    section Coordinación
      Revisa dictamen y traza: 5: Coordinador
      Aprueba con revalidación: 5: Coordinador
    section Casos límite
      Prerrequisito faltante: 3: Bruno
      Excepción de créditos: 4: Diego
    section Observabilidad
      Reproduce una ejecución: 5: Equipo
      Corre la suite de evals: 5: Equipo
```

## 1. El flujo feliz con un cruce (Ana, ciclo 6) — 3 min

1. En **Asistente**, con *Ana Lucía Quispe* seleccionada, pulsa la sugerencia
   «Quiero llevar Base de Datos II G1, Sistemas Operativos G1, Ingeniería de Software I y Redes 1».
2. Señala el **inspector** mientras corre:
   - el Orquestador detecta la intención y llama a `resolver_cursos()`;
   - la **delegación** abre un tramo anidado donde trabaja el Especialista;
   - `verificar_cruces()` encuentra el choque del martes (IS601-G1 vs IS602-G1);
   - `buscar_combinaciones()` propone IS602-G2 y `validar_propuesta()` evalúa R01–R10.
3. En la respuesta, muestra la tarjeta del **dictamen**: pestaña *Horario* (grilla semanal)
   y pestaña *Reglas* (cada regla con su artículo y evidencia).
4. Destaca el aviso: *«la matrícula solo se confirma con la aprobación de Coordinación»*.
5. Pulsa **Enviar a Coordinación** (o escribe «Sí, envíala»). El paso a paso del perfil
   cambia a *Pendiente*.

## 2. La puerta humana (Coordinación) — 2 min

1. Ve a **Coordinación**. La solicitud aparece en *Pendientes*.
2. Muestra el dictamen, la tabla de vacantes y **Traza del agente** (la ejecución que
   originó la solicitud).
3. Pulsa **Aprobar matrícula**. Explica que en ese momento se **revalidan** vacantes,
   cruces y créditos con los datos actuales y se reservan las vacantes.
4. Vuelve a **Asistente**: aparece la notificación con la constancia `MAT-2027I-…`.

## 3. Casos límite — 3 min

- **Bruno (riesgo académico):** «Quiero llevar Estructura de Datos y Algorítmica III».
  El dictamen es NO_APTO por R04 (falta Algorítmica II) y R10 (en riesgo debe llevar el
  curso desaprobado). Luego «¿Qué cursos me recomiendas?»: la propuesta incluye IS301.
- **Diego (excepción):** pide los 6 cursos de su ciclo (21 créditos, límite 20). El
  especialista retira uno y sugiere la excepción. Escribe «Solicito una excepción de
  créditos porque trabajo los fines de semana y necesito adelantar»: el dictamen queda
  *Apto con observaciones* (R08 requiere excepción). Envíala y, en Coordinación, intenta
  aprobar sin marcar la casilla de excepción: el sistema lo impide.
- **Consentimiento:** tras una propuesta, escribe «¿Qué pasa si la envío?». No se envía:
  una pregunta no es consentimiento.

## 4. Observabilidad y evaluación — 2 min

1. **Observabilidad → Ejecuciones**: elige una ejecución y pulsa **Reproducir ejecución**
   para ver el grafo animado paso a paso.
2. **Métricas**: reglas más incumplidas y embudo de solicitudes.
3. **Evaluaciones**: ejecuta la suite (11 escenarios). Cada uno verifica delegación,
   herramientas, dictamen y las invariantes de la puerta de Coordinación.
4. Cierra en **Arquitectura**: las herramientas y prompts que se muestran son las
   definiciones reales que sirve la API, y `herramientas_con_poder_de_aprobar = []`.

## Mensajes clave

- Los agentes **entienden y explican**; el **motor de reglas decide**; **Coordinación aprueba**.
- Todo es **observable**: cada paso, herramienta, regla y token queda en la traza.
- Las garantías viven **en el código y en las pruebas**, no solo en el prompt.
