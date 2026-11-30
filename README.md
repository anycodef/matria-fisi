<div align="center">

<img src="frontend/public/favicon.svg" width="64" alt="MatrIA" />

# MatrIA FISI

**Asistente de matrícula multiagente para la Facultad de Ingeniería de Sistemas e Informática**

Un **Orquestador** entiende la consulta del estudiante, un **Especialista académico** valida
prerrequisitos, cruces de horario y créditos, y **ninguna matrícula se confirma sin la
aprobación de la Coordinación Académica**.

[![CI](https://github.com/anycodef/matria-fisi/actions/workflows/ci.yml/badge.svg)](https://github.com/anycodef/matria-fisi/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12+-3776ab?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-SSE-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61dafb?logo=react&logoColor=black)
![Claude](https://img.shields.io/badge/LLM-Claude-d97757)

</div>

![Vista del estudiante con el inspector de agentes](docs/img/asistente.png)

> Proyecto académico **no oficial**. El plan de estudios, la oferta, los docentes, los
> estudiantes y el reglamento son **ficticios e ilustrativos**.

---

## El núcleo

```mermaid
flowchart LR
    E([Estudiante]) -->|consulta en lenguaje natural| O[Orquestador]
    O -->|encargo| S[Especialista académico]
    S -->|prerrequisitos · cruces · créditos| R[(Motor de reglas)]
    S -->|dictamen| O
    O -->|propuesta validada + consentimiento| C{{Coordinación Académica}}
    C -->|aprueba| M([Matrícula confirmada])
    C -->|observa / rechaza| E
```

1. **Orquestador.** Entiende la intención (recomendar, validar, armar horario, pedir
   excepción, enviar, consultar estado o reglamento), resuelve los cursos mencionados
   ("bd 2", "redes 1", "IA") y delega toda validación.
2. **Especialista académico.** Lee el expediente, verifica prerrequisitos y créditos,
   busca combinaciones de secciones sin cruces y cierra siempre con el motor de reglas.
   Si el dictamen es corregible (cruce, sección llena, curso desaprobado omitido, exceso
   de créditos), ajusta la propuesta y la revalida.
3. **Coordinación Académica.** Revisa el dictamen, el horario y la traza del agente, y
   decide. Es la **única** vía para que una matrícula pase a `APROBADA`.

## Lo que se potenció alrededor del núcleo

| | Capacidad | Por qué importa |
|---|---|---|
| ⚖️ | **Motor de reglas determinista (R01–R10)** con artículos citables | Los agentes razonan y explican, pero el veredicto nunca lo inventa un LLM. |
| 🗓️ | **Optimizador de horarios** (backtracking con poda) | Propone combinaciones sin cruces, con vacantes, por turno y con menos horas muertas. |
| 🔁 | **Autocorrección del especialista** | Libera secciones llenas o en cruce, incorpora cursos desaprobados obligatorios y ajusta créditos. |
| 🛡️ | **Puerta de Coordinación en código** | Consentimiento explícito del estudiante, revalidación al enviar y al aprobar, excepciones solo con aprobación expresa. |
| 📜 | **Consultas al reglamento con cita** | Respuestas normativas con el artículo exacto. |
| 🔭 | **Inspector de agentes en vivo** | Grafo animado y línea de tiempo: intención, delegación, herramientas, reglas, tokens, costo. |
| 🧾 | **Auditoría y reproducción** | Cada transición queda registrada; cada ejecución se puede reproducir paso a paso. |
| 🧪 | **Suite de evaluación de comportamiento** | 11 escenarios conversacionales verifican delegación, herramientas, dictamen y las invariantes. |
| 🔌 | **Dos motores intercambiables** | Claude (Messages API + tool use) o simulado determinista, con las mismas herramientas y la misma traza. |

## Capturas

| Inspector en vivo | Coordinación Académica |
|---|---|
| ![Inspector](docs/img/inspector-en-vivo.png) | ![Coordinación](docs/img/coordinacion.png) |
| **Matrícula confirmada y notificada** | **Reproducción de una ejecución** |
| ![Confirmada](docs/img/matricula-confirmada.png) | ![Observabilidad](docs/img/observabilidad.png) |
| **Suite de evaluación** | **Arquitectura** |
| ![Evaluaciones](docs/img/evaluaciones.png) | ![Arquitectura](docs/img/arquitectura.png) |

## Inicio rápido

Requisitos: [uv](https://docs.astral.sh/uv/) (Python 3.12+) y Node.js 20+.

```bash
git clone https://github.com/anycodef/matria-fisi.git
cd matria-fisi
make install          # dependencias de backend y frontend

make api              # terminal 1 → http://127.0.0.1:8000  (docs en /docs)
make web              # terminal 2 → http://localhost:5173
```

Sin credenciales el sistema funciona en **modo simulado**. Para usar Claude:

```bash
export ANTHROPIC_API_KEY=sk-ant-...      # o un perfil de `ant auth login`
make api
```

El selector **Motor de los agentes** del front permite alternar entre Claude y el modo
simulado en cada turno. Para servir todo desde un único proceso: `make build && make api`
(la API sirve el front compilado en `http://127.0.0.1:8000`).

Sin `make`:

```bash
cd backend && uv sync && uv run matria
cd frontend && npm install && npm run dev
```

## Escenarios de demostración

| Estudiante | Perfil | Pruébalo con |
|---|---|---|
| **Ana Lucía Quispe** (ciclo 6) | Rendimiento destacado, hasta 26 créditos | «Quiero llevar Base de Datos II G1, Sistemas Operativos G1, Ingeniería de Software I y Redes 1» → detecta el cruce del martes y propone IS602-G2 |
| **Bruno Mamani** (ciclo 4) | Riesgo académico: desaprobó Algorítmica II dos veces | «Quiero llevar Estructura de Datos y Algorítmica III» → NO_APTO por R04 y R10 |
| **Carla Huamán** (ciclo 8) | Regular, 121 créditos | «Quiero llevar Prácticas Pre-profesionales» → requiere 150 créditos (R05) |
| **Diego Torres** (ciclo 3) | Regular, límite 20 créditos | Pide 6 cursos (21 cr) y luego «Solicito una excepción de créditos porque trabajo…» → la decide Coordinación |
| **Elena Rojas** (ciclo 10) | Por egresar | «¿Qué cursos me faltan? Arma mi matrícula» → 7 créditos permitidos por egreso |

La guía paso a paso para presentar el proyecto está en [`docs/guia-demo.md`](docs/guia-demo.md).

## Pruebas y evaluación

```bash
make test             # ruff + pytest (reglas, optimizador, puerta, agentes, API, runtime Claude simulado)
make evals            # suite de escenarios en modo simulado
cd backend && uv run matria-evals claude   # misma suite contra Claude (consume tokens)
```

La suite también se ejecuta desde **Observabilidad → Evaluaciones** en el front. Cada
escenario corre en una base aislada y verifica, además de lo esperado, dos invariantes
globales: ningún agente confirma matrículas y ninguna respuesta afirma una matrícula
confirmada.

## Configuración

| Variable | Por defecto | Descripción |
|---|---|---|
| `MATRIA_MODO` | `auto` | `auto` (Claude si hay credenciales), `claude` o `simulado`. |
| `MATRIA_MODELO` | `claude-opus-5-5` | Modelo de ambos agentes. |
| `MATRIA_ESFUERZO_ORQUESTADOR` | `low` | Esfuerzo del Orquestador (`low`…`max`). |
| `MATRIA_ESFUERZO_ESPECIALISTA` | `medium` | Esfuerzo del Especialista. |
| `MATRIA_FALLBACKS` | `1` | *Fallbacks* del servidor ante rechazos del modelo (`0` para desactivar). |
| `MATRIA_DB` | `backend/var/matria.db` | Ruta de SQLite (`:memory:` para pruebas). |
| `MATRIA_SIM_PAUSA` | `0.25` | Pausa entre pasos del modo simulado, para que la traza se aprecie. |
| `MATRIA_CORS` | `http://localhost:5173,…` | Orígenes permitidos. |

## API

| Método | Ruta | Uso |
|---|---|---|
| `POST` | `/api/chat/stream` | Turno de conversación con traza en vivo (SSE). |
| `GET` | `/api/estudiantes/{codigo}` | Expediente calculado, historial y estado de matrícula. |
| `POST` | `/api/solicitudes/{id}/enviar` | Consentimiento explícito del estudiante. |
| `GET` | `/api/solicitudes?estado=` | Bandeja de Coordinación. |
| `POST` | `/api/solicitudes/{id}/decision` | **Puerta de Coordinación**: aprobar, observar o rechazar. |
| `GET` | `/api/runs/{id}` | Traza completa de una ejecución. |
| `GET` | `/api/arquitectura` | Definiciones reales de agentes, herramientas y reglas. |
| `GET` | `/api/metricas` · `/api/auditoria` | Observabilidad. |
| `POST` | `/api/evals/ejecutar` | Ejecuta la suite de evaluación. |

Documentación interactiva en `http://127.0.0.1:8000/docs`.

## Estructura

```
matria-fisi/
├── backend/
│   ├── src/matria/
│   │   ├── agentes/        # orquestador + especialista: runtime Claude, simulado, herramientas, traza
│   │   ├── dominio/        # catálogo, expediente, motor de reglas, optimizador, reglamento
│   │   ├── datos/          # plan, oferta 2027-I, estudiantes, reglamento, escenarios (ficticios)
│   │   ├── servicios.py    # casos de uso y puerta de Coordinación
│   │   ├── persistencia.py # SQLite: solicitudes, auditoría, trazas
│   │   ├── evals.py        # suite de evaluación de comportamiento
│   │   └── api.py          # FastAPI + SSE
│   ├── scripts/generar_datos.py
│   └── tests/
├── frontend/src/
│   ├── components/inspector/  # grafo de agentes en vivo + línea de tiempo
│   ├── components/            # horario, dictamen, tarjetas
│   └── pages/                 # Asistente, Coordinación, Observabilidad, Arquitectura
└── docs/                      # arquitectura (diagramas), guía de demo, capturas
```

## Documentación

- [`docs/arquitectura.md`](docs/arquitectura.md): componentes, secuencia, estados, bucle
  agéntico, motor de reglas, modelo de datos, trazas, garantías y decisiones de diseño.
- [`docs/guia-demo.md`](docs/guia-demo.md): guion para presentar el sistema en 10 minutos.
- [`docs/pruebas-confrontacion-adrian.md`](docs/pruebas-confrontacion-adrian.md): aporte
  de Adrian con tres casos adversariales, criterios de aceptación y controles de integración.

## Licencia

[MIT](LICENSE)
