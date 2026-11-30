# Arquitectura de MatrIA FISI

Este documento describe cómo está construido el sistema: los dos agentes, el núcleo
determinista que toma las decisiones, la puerta de aprobación de Coordinación y la
observabilidad que permite ver cada paso.

- [1. Vista de componentes](#1-vista-de-componentes)
- [2. Recorrido de una matrícula](#2-recorrido-de-una-matrícula)
- [3. Ciclo de vida de una solicitud](#3-ciclo-de-vida-de-una-solicitud)
- [4. Bucle agéntico y delegación](#4-bucle-agéntico-y-delegación)
- [5. Motor de reglas](#5-motor-de-reglas)
- [6. Modelo de datos](#6-modelo-de-datos)
- [7. Trazas y observabilidad](#7-trazas-y-observabilidad)
- [8. Garantías del sistema](#8-garantías-del-sistema)
- [9. Decisiones de diseño](#9-decisiones-de-diseño)

---

## 1. Vista de componentes

```mermaid
flowchart LR
    E([Estudiante]) -->|lenguaje natural| UI["Front React<br/>chat · tarjetas · inspector"]
    UI -->|"POST /api/chat/stream (SSE)"| API[API FastAPI]
    API -.->|eventos de traza en vivo| UI

    subgraph AG["Sistema multiagente"]
        direction TB
        O["Orquestador<br/><i>entiende · resuelve · delega · redacta</i><br/>esfuerzo bajo"]
        S["Especialista académico<br/><i>planifica · valida · autocorrige</i><br/>esfuerzo medio"]
        O -- "consultar_especialista(encargo)" --> S
        S -- "informe + propuesta_id" --> O
    end
    API --> O

    subgraph CORE["Núcleo determinista (fuente de verdad)"]
        direction TB
        R["Motor de reglas<br/>R01–R10"]
        OPT["Optimizador<br/>de horarios"]
        EXP["Expediente<br/>académico"]
        REG["Reglamento<br/>(recuperación)"]
    end
    O -- "resolver_cursos · consultar_reglamento<br/>estado_matricula · enviar_a_coordinacion" --> CORE
    S -- "consultar_expediente · verificar_*<br/>buscar_combinaciones · validar_propuesta" --> CORE

    CORE --> DB[("SQLite<br/>solicitudes · auditoría · trazas")]
    C([Coordinación Académica]) -->|"POST /api/solicitudes/{id}/decision<br/>revalidación + reserva de vacantes"| DB

    classDef agente fill:#eef2ff,stroke:#6366f1,color:#1e1b4b
    classDef esp fill:#f0fdfa,stroke:#14b8a6,color:#134e4a
    classDef core fill:#fffbeb,stroke:#f59e0b,color:#78350f
    classDef humano fill:#fff1f2,stroke:#f43f5e,color:#881337
    class O agente
    class S esp
    class R,OPT,EXP,REG core
    class C humano
```

| Capa | Ubicación | Responsabilidad |
|---|---|---|
| Front | `frontend/src` | Chat del estudiante, tarjetas de dictamen y horario, inspector en vivo, bandeja de Coordinación, observabilidad y evaluaciones. |
| API | `backend/src/matria/api.py` | HTTP + SSE. Separa las superficies de estudiante, Coordinación y observabilidad. |
| Agentes | `backend/src/matria/agentes/` | `claude.py` (runtime con Claude), `simulado.py` (runtime determinista), `herramientas.py`, `prompts.py`, `traza.py`, `motor.py` (fachada). |
| Dominio | `backend/src/matria/dominio/` | Catálogo, expediente, motor de reglas, optimizador y reglamento. Sin dependencias de LLM. |
| Servicios | `backend/src/matria/servicios.py` | Casos de uso y **puerta de Coordinación** (`decidir` es el único punto que confirma). |
| Persistencia | `backend/src/matria/persistencia.py` | SQLite: solicitudes, auditoría append-only, trazas de ejecución. |

## 2. Recorrido de una matrícula

```mermaid
sequenceDiagram
    autonumber
    actor E as Estudiante
    participant O as Orquestador
    participant S as Especialista
    participant T as Herramientas (núcleo)
    participant DB as SQLite
    actor C as Coordinación

    E->>O: "Quiero BD II G1, SO G1, IS I y Redes 1"
    O->>T: resolver_cursos(["bd 2", "SO", ...])
    T-->>O: IS601, IS602, IS603, IS604
    O->>S: consultar_especialista(encargo, cursos, secciones, turno)
    activate S
    S->>T: consultar_expediente()
    S->>T: verificar_prerrequisitos(cursos)
    S->>T: verificar_cruces([IS601-G1, IS602-G1])
    T-->>S: cruce martes 16:00-17:00
    S->>T: buscar_combinaciones(cursos, turno)
    T-->>S: IS601-G1, IS602-G2, IS603-G1, IS604-G1
    S->>T: validar_propuesta(secciones)
    T->>DB: guarda BORRADOR + dictamen (R01–R10)
    T-->>S: APTO · SOL-2027I-0001
    S-->>O: informe (veredicto, cambios, observaciones)
    deactivate S
    O-->>E: "Tu propuesta es válida... ¿la envío a Coordinación?"

    E->>O: "Sí, envíala"
    Note over O,T: consentimiento verificado en código
    O->>T: enviar_a_coordinacion(SOL-2027I-0001)
    T->>DB: revalida → PENDIENTE_COORDINACION
    O-->>E: "Pendiente de aprobación. Aún no está confirmada."

    C->>DB: decidir(aprobar)
    Note over C,DB: revalidación final con datos actuales<br/>+ reserva de vacantes + constancia
    DB-->>E: notificación: matrícula confirmada (MAT-2027I-00001)
```

## 3. Ciclo de vida de una solicitud

```mermaid
stateDiagram-v2
    [*] --> BORRADOR: validar_propuesta (motor de reglas)
    BORRADOR --> ANULADA: nueva propuesta del especialista
    BORRADOR --> PENDIENTE_COORDINACION: consentimiento explícito + revalidación
    PENDIENTE_COORDINACION --> ANULADA: reemplazada por otro envío
    PENDIENTE_COORDINACION --> APROBADA: Coordinación aprueba (revalidación OK)
    PENDIENTE_COORDINACION --> OBSERVADA: Coordinación observa (con comentario)
    PENDIENTE_COORDINACION --> RECHAZADA: Coordinación rechaza (con comentario)
    APROBADA --> [*]: constancia MAT-2027I-xxxxx
    OBSERVADA --> [*]
    RECHAZADA --> [*]
```

Solo `ServicioMatricula.decidir()` produce el estado `APROBADA`, y solo la API de
Coordinación lo invoca. Ninguna herramienta de agente lo referencia (hay un test que
lo verifica: `tests/test_agentes.py::test_ninguna_herramienta_de_agente_puede_aprobar`).

## 4. Bucle agéntico y delegación

Con Claude se usa un bucle manual sobre la Messages API (no el *tool runner*): cada
paso debe emitirse a la traza en vivo y la delegación es un **sub-agente anidado**
con su propia conversación, sus propias herramientas y su propio nivel de esfuerzo.

```mermaid
flowchart TD
    U[Mensaje del estudiante] --> L1{{"Orquestador<br/>messages.create (adaptive thinking)"}}
    L1 -->|stop_reason = end_turn| R[Respuesta al estudiante]
    L1 -->|tool_use| T{¿Qué herramienta?}
    T -->|consultar_especialista| D["Delegación<br/>(nueva conversación)"]
    T -->|otra| H1[Ejecutar herramienta determinista] --> L1
    D --> L2{{"Especialista<br/>messages.create"}}
    L2 -->|tool_use| H2[Ejecutar herramienta determinista] --> L2
    L2 -->|end_turn| INF["Informe + propuesta_id<br/>(veredicto leído de la BD)"]
    INF -->|tool_result| L1
    L1 -->|refusal| X[Respuesta segura + aviso en traza]
```

Detalles relevantes de la integración con Claude (`agentes/claude.py`):

- Modelo configurable (`MATRIA_MODELO`, por defecto `claude-opus-5-5`).
- `thinking: {type: "adaptive", display: "summarized"}`: los resúmenes de razonamiento se
  muestran en el inspector como eventos `razonamiento`.
- `output_config.effort`: `low` para el Orquestador (enrutar y redactar) y `medium` para
  el Especialista (planificar y validar). Configurable por variable de entorno.
- Herramientas con `strict: true` y `additionalProperties: false`.
- *Fallbacks* del lado del servidor (`fallbacks: "default"`) ante rechazos de seguridad;
  los bloques `fallback` se registran en la traza. Se desactiva con `MATRIA_FALLBACKS=0`.
- Manejo de `refusal`, `pause_turn`, límite de iteraciones y errores tipados del SDK
  (sin credenciales o sin red, el turno continúa en modo simulado con un aviso visible).

El **runtime simulado** (`agentes/simulado.py`) reproduce el mismo flujo con
clasificación por patrones y un plan fijo, usando **exactamente las mismas
herramientas** y emitiendo la misma traza. Sirve para usar el sistema sin
credenciales y como línea base de las evaluaciones.

## 5. Motor de reglas

```mermaid
flowchart LR
    P[Propuesta de secciones] --> R01[R01 Oferta vigente] --> R02[R02 Una sección por curso] --> R03[R03 Curso no aprobado]
    R03 --> R04[R04 Prerrequisitos] --> R05[R05 Créditos acumulados] --> R06[R06 Sin cruces]
    R06 --> R07[R07 Vacantes] --> R08[R08 Límite de créditos] --> R09[R09 Mínimo de créditos] --> R10[R10 Desaprobados prioritarios]
    R10 --> V{Veredicto}
    V -->|algún bloqueante| NA[NO_APTO]
    V -->|advertencias o excepción| AO[APTO_CON_OBSERVACIONES]
    V -->|todo cumple| AP[APTO]
```

| Regla | Severidad | Artículo | Detalle |
|---|---|---|---|
| R01 Oferta vigente | bloqueante | Art. 2 | Las secciones existen en la oferta del periodo. |
| R02 Una sección por curso | bloqueante | Art. 2 | No se repite un curso en dos secciones. |
| R03 Curso no aprobado | bloqueante | Art. 12 | No se matricula un curso ya aprobado. |
| R04 Prerrequisitos | bloqueante | Art. 3 | Todos aprobados con nota ≥ 11; sin prerrequisitos en paralelo. |
| R05 Créditos acumulados | bloqueante | Art. 4 | Prácticas (150), Tesis I (160), Ética (140). |
| R06 Sin cruces | bloqueante | Art. 5 | Ningún bloque de teoría, práctica o laboratorio se superpone. |
| R07 Vacantes | bloqueante | Art. 6 | Se verifica al proponer, al enviar y **al aprobar**. |
| R08 Límite de créditos | bloqueante / excepción | Art. 7 y 11 | Regular 20, destacado 26, riesgo 16. Excepción hasta 24 con aprobación expresa. |
| R09 Mínimo de créditos | observación | Art. 8 | 12, o menos si al estudiante le faltan menos para egresar. |
| R10 Desaprobados prioritarios | bloqueante en riesgo / observación | Art. 9 y 10 | En riesgo académico es obligatorio incluir los cursos desaprobados. |

Los parámetros viven en `backend/src/matria/datos/reglamento.yaml` y el texto
citable en `reglamento.md`. **Son valores ilustrativos**, no la normativa oficial.

## 6. Modelo de datos

```mermaid
erDiagram
    ESTUDIANTE ||--o{ REGISTRO_NOTA : "historial"
    CURSO ||--o{ REGISTRO_NOTA : ""
    CURSO ||--o{ SECCION : "se ofrece en"
    CURSO }o--o{ CURSO : "prerrequisito de"
    SECCION ||--|{ BLOQUE : "horario"
    ESTUDIANTE ||--o{ SOLICITUD : "propone"
    SOLICITUD ||--|| DICTAMEN : "validada por"
    DICTAMEN ||--|{ RESULTADO_REGLA : "R01..R10"
    SOLICITUD ||--o| DECISION : "Coordinación"
    SOLICITUD ||--o{ AUDITORIA : "transiciones"
    RUN ||--o{ EVENTO : "traza"
    SOLICITUD }o--o| RUN : "originada en"

    CURSO {
        string codigo PK
        int ciclo
        int creditos
        int creditos_requeridos
    }
    SECCION {
        string id PK
        string docente
        int capacidad
        int matriculados
    }
    BLOQUE {
        string dia
        string inicio
        string fin
        string tipo
    }
    SOLICITUD {
        string id PK
        string estado
        string constancia
    }
    DICTAMEN {
        string veredicto
        int creditos_totales
        int limite_creditos
    }
    DECISION {
        string decision
        string comentario
        bool aprobar_excepcion
    }
    EVENTO {
        int id
        string agente
        string tipo
        int t_ms
        int nivel
    }
```

El expediente (créditos, promedio ponderado, condición, límite) **no se almacena**: se
calcula siempre a partir del historial, para que ningún agente pueda partir de un dato
desactualizado o inventado.

## 7. Trazas y observabilidad

Cada ejecución (`Traza` en `agentes/traza.py`) emite eventos tipados que viajan al front
por SSE y se persisten para reproducirlos después:

| Tipo | Emisor | Significado |
|---|---|---|
| `inicio`, `fin` | sistema | Marca de la ejecución, modo y métricas finales. |
| `mensaje_usuario`, `respuesta` | estudiante / orquestador | Entrada y salida del turno. |
| `intencion`, `razonamiento` | agentes | Intención detectada y resúmenes de razonamiento. |
| `llamada_llm` | agentes | Modelo, `stop_reason`, tokens, caché y latencia de cada llamada. |
| `herramienta`, `resultado`, `error` | agentes / herramientas | Entrada, salida resumida y duración de cada herramienta. |
| `delegacion`, `retorno` | orquestador / especialista | Apertura y cierre del sub-agente (los eventos internos quedan anidados con `nivel = 1`). |
| `regla`, `dictamen` | herramientas / especialista | Resultado de cada regla y veredicto. |
| `puerta` | coordinación | La solicitud entró a la cola humana. |
| `aviso` | sistema | Fallbacks, consentimiento no verificado, modo de respaldo. |

Sobre esas trazas se construyen: el inspector en vivo, la reproducción de ejecuciones,
las métricas (reglas más incumplidas, embudo de solicitudes, costo) y la suite de
evaluación.

## 8. Garantías del sistema

| Garantía | Dónde se impone | Cómo se prueba |
|---|---|---|
| El dictamen proviene del motor de reglas | `validar_propuesta` registra la propuesta con `reglas.validar` | `test_reglas.py`, escenarios E02–E11 |
| Ningún agente puede aprobar | `decidir` solo se expone en la API de Coordinación | `test_ninguna_herramienta_de_agente_puede_aprobar`, invariante en todos los escenarios |
| Consentimiento explícito para enviar | botón en la UI o `consentimiento_explicito()` sobre el último mensaje | `test_consentimiento`, escenario E04 |
| Identidad desde la sesión | `Contexto.estudiante`; las herramientas no reciben el código del LLM | revisión de esquemas en `test_herramientas_tienen_esquema_estricto` |
| Revalidación al enviar y al aprobar | `enviar_a_coordinacion` y `decidir` | `test_revalidacion_final_detecta_vacantes_agotadas` |
| Excepciones solo con aprobación expresa | `decidir` exige `aprobar_excepcion` | `test_excepcion_debe_aprobarse_expresamente` |
| Auditoría de cada transición | `Repositorio.auditar` | `test_flujo_completo_con_aprobacion` |

## 9. Decisiones de diseño

- **Los agentes razonan, el código decide.** El valor del LLM está en entender lenguaje
  natural, planificar y explicar. Las decisiones con consecuencias académicas se toman
  con reglas deterministas, versionables y probadas.
- **Dos agentes con contextos separados.** El Orquestador mantiene la conversación; el
  Especialista recibe un encargo autocontenido y trabaja en una conversación limpia, lo
  que reduce el ruido y permite usar un esfuerzo distinto para cada rol.
- **Humano en el bucle como invariante, no como sugerencia.** La aprobación de
  Coordinación es un estado del dominio que solo un endpoint puede producir.
- **Misma traza para Claude y para el simulador.** Permite comparar ambos modos con la
  misma suite de evaluación y usar el sistema sin credenciales.
- **Self-hosted loop en lugar de un agente gestionado.** El objetivo pedagógico es ver
  cada paso; un bucle propio da control total sobre la traza y la delegación anidada.
