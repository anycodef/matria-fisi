import { Bot, Braces, ChevronDown, Fingerprint, GraduationCap, KeyRound, Lock, RefreshCcw, ScrollText, ShieldCheck, Wrench } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Insignia, Tarjeta } from '../components/ui'
import { api } from '../lib/api'
import { useGlobal } from '../lib/contexto'
import { cn } from '../lib/util'

function Caja({ x, y, w, h, titulo, sub, color, lineas = [], icono }:
  { x: number; y: number; w: number; h: number; titulo: string; sub?: string; color: string; lineas?: string[]; icono?: string }) {
  return (
    <g>
      <rect x={x} y={y} width={w} height={h} rx={14} fill="white" stroke={color} strokeOpacity={0.45} strokeWidth={1.5} />
      <rect x={x} y={y} width={w} height={4} rx={2} fill={color} opacity={0.9} />
      <text x={x + 14} y={y + 26} fontSize="13.5" fontWeight="650" fill="#0f172a">{icono ? `${icono}  ` : ''}{titulo}</text>
      {sub && <text x={x + 14} y={y + 43} fontSize="10.5" fill={color} fontFamily="JetBrains Mono Variable">{sub}</text>}
      {lineas.map((l, i) => <text key={i} x={x + 14} y={y + (sub ? 63 : 47) + i * 16} fontSize="11" fill="#475569">{l}</text>)}
    </g>
  )
}

function Flecha({ d, color = '#94a3b8', etiqueta, ex, ey, guiones }:
  { d: string; color?: string; etiqueta?: string; ex?: number; ey?: number; guiones?: boolean }) {
  const id = `m${color.replace('#', '')}`
  return (
    <g>
      <defs>
        <marker id={id} viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
          <path d="M0,0 L10,5 L0,10 z" fill={color} />
        </marker>
      </defs>
      <path d={d} fill="none" stroke={color} strokeWidth={1.6} markerEnd={`url(#${id})`} strokeDasharray={guiones ? '5 5' : undefined} />
      {etiqueta && (
        <text x={ex} y={ey} fontSize="10" fill={color} textAnchor="middle" fontFamily="JetBrains Mono Variable" style={{ paintOrder: 'stroke', stroke: '#f8fafc', strokeWidth: 4 }}>{etiqueta}</text>
      )}
    </g>
  )
}

function Diagrama({ modelo }: { modelo?: string }) {
  const llm = modelo ?? 'claude'
  return (
    <svg viewBox="0 0 1000 540" className="w-full" role="img" aria-label="Arquitectura de MatrIA FISI">
      <rect x={590} y={24} width={392} height={318} rx={20} fill="#fffbeb" stroke="#fbbf24" strokeOpacity={0.5} strokeDasharray="6 6" />
      <text x={608} y={46} fontSize="11" fontWeight="600" fill="#b45309" fontFamily="JetBrains Mono Variable">NÚCLEO DETERMINISTA · fuente de verdad</text>

      <Caja x={16} y={205} w={118} h={84} titulo="Estudiante" sub="chat" color="#0ea5e9" lineas={['lenguaje natural']} />
      <Caja x={168} y={190} w={140} h={114} titulo="Front + API" sub="React · FastAPI" color="#64748b" lineas={['chat · SSE', 'inspector en vivo']} />
      <Caja x={346} y={40} w={206} h={136} titulo="Orquestador" sub="LLM · esfuerzo bajo" color="#6366f1"
        lineas={['entiende la intención', 'resuelve cursos mencionados', 'delega y redacta la respuesta', `modelo: ${llm}`]} />
      <Caja x={346} y={256} w={206} h={136} titulo="Especialista académico" sub="LLM · esfuerzo medio" color="#14b8a6"
        lineas={['planifica la propuesta', 'valida con herramientas', 'autocorrige (≤ 3 intentos)', `modelo: ${llm}`]} />

      <Caja x={608} y={62} w={170} h={118} titulo="Motor de reglas" sub="R01–R10" color="#f59e0b" lineas={['prerrequisitos · créditos', 'cruces · vacantes', 'riesgo · excepciones']} />
      <Caja x={794} y={62} w={170} h={118} titulo="Optimizador" sub="backtracking" color="#f59e0b" lineas={['combinaciones sin cruces', 'turno · horas muertas', 'diagnóstico de choques']} />
      <Caja x={608} y={198} w={170} h={128} titulo="Expediente" sub="calculado" color="#f59e0b" lineas={['créditos · promedio', 'condición académica', 'límite y mínimo']} />
      <Caja x={794} y={198} w={170} h={128} titulo="Reglamento" sub="recuperación léxica" color="#f59e0b" lineas={['artículos citables', 'respuestas con fuente']} />

      <Caja x={608} y={384} w={170} h={112} titulo="Persistencia" sub="SQLite" color="#64748b" lineas={['solicitudes · estados', 'auditoría · trazas']} />
      <Caja x={794} y={384} w={170} h={112} titulo="Coordinación" sub="humano en el bucle" color="#f43f5e" lineas={['única vía de APROBADA', 'revalida al decidir']} />

      <Flecha d="M134,247 L164,247" color="#0ea5e9" />
      <Flecha d="M308,220 C330,190 330,130 342,118" color="#6366f1" etiqueta="turno" ex={322} ey={160} />
      <Flecha d="M430,176 L430,252" color="#14b8a6" etiqueta="delegación" ex={470} ey={218} />
      <Flecha d="M468,256 L468,180" color="#14b8a6" guiones />
      <Flecha d="M552,108 L604,118" color="#6366f1" etiqueta="tools" ex={578} ey={100} />
      <Flecha d="M552,320 C580,320 585,280 604,270" color="#14b8a6" etiqueta="tools" ex={575} ey={336} />
      <Flecha d="M692,326 L692,380" color="#94a3b8" etiqueta="BORRADOR" ex={734} ey={360} />
      <Flecha d="M794,440 L782,440" color="#f43f5e" />
      <Flecha d="M238,304 L238,520 L879,520 L879,500" color="#f43f5e" guiones etiqueta="enviar con consentimiento explícito → PENDIENTE_COORDINACION" ex={470} ey={514} />
      <Flecha d="M879,380 L879,346" color="#f43f5e" etiqueta="revalidación" ex={924} ey={366} />
    </svg>
  )
}

const GARANTIAS = [
  { icono: ScrollText, titulo: 'El dictamen lo emite el motor de reglas', texto: 'Los agentes razonan y explican, pero el veredicto APTO / NO_APTO sale siempre de validar_propuesta. Un LLM puede redactar mal, nunca decidir mal.' },
  { icono: KeyRound, titulo: 'Ninguna herramienta puede aprobar', texto: 'La confirmación solo existe en POST /api/solicitudes/{id}/decision (rol Coordinación). Hay un test que lo garantiza.' },
  { icono: Fingerprint, titulo: 'Identidad desde la sesión', texto: 'El código del estudiante nunca viaja en los argumentos del LLM: las herramientas lo toman del contexto, así un agente no puede actuar por otro.' },
  { icono: Lock, titulo: 'Consentimiento verificado', texto: 'Enviar a Coordinación exige confirmación explícita del estudiante: botón en la interfaz o verificación determinista de su último mensaje.' },
  { icono: RefreshCcw, titulo: 'Revalidación al aprobar', texto: 'Al decidir, Coordinación revalida vacantes, cruces y créditos con datos actuales: una sección que se llenó en la espera bloquea la aprobación.' },
  { icono: Braces, titulo: 'Herramientas estrictas y trazadas', texto: 'Esquemas JSON con strict: true; cada llamada, regla y delegación queda en la traza y en la auditoría para reproducirla.' },
]

const PASOS = [
  ['Estudiante', 'Escribe en lenguaje natural: «quiero BD II G1 y SO en la tarde».'],
  ['Orquestador', 'Detecta la intención, resuelve cursos y secciones, y delega con un encargo autocontenido.'],
  ['Especialista', 'Lee el expediente, verifica prerrequisitos y créditos, busca combinaciones sin cruces.'],
  ['Motor de reglas', 'Evalúa R01–R10 y registra la propuesta como BORRADOR con su dictamen.'],
  ['Especialista', 'Si es corregible (cruce, sección llena, desaprobado omitido) ajusta y revalida.'],
  ['Orquestador', 'Traduce el dictamen para el estudiante y ofrece enviarlo a Coordinación.'],
  ['Estudiante', 'Confirma explícitamente → la solicitud pasa a PENDIENTE_COORDINACION.'],
  ['Coordinación', 'Revisa dictamen, horario y traza; aprueba (con revalidación), observa o rechaza.'],
]

function AgenteCard({ a }: { a: any }) {
  const [prompt, setPrompt] = useState(false)
  const esOrq = a.id === 'orquestador'
  return (
    <Tarjeta className="overflow-hidden">
      <div className={cn('flex items-center gap-3 px-5 py-4', esOrq ? 'bg-indigo-50/60' : 'bg-teal-50/60')}>
        <div className={cn('grid size-10 place-items-center rounded-xl text-white', esOrq ? 'bg-indigo-500' : 'bg-teal-500')}>
          {esOrq ? <Bot className="size-5" /> : <GraduationCap className="size-5" />}
        </div>
        <div className="flex-1">
          <p className="text-sm font-semibold text-slate-900">{a.nombre}</p>
          <p className="text-[11.5px] text-slate-600">{a.rol}</p>
        </div>
        <Insignia>esfuerzo {a.esfuerzo}</Insignia>
      </div>
      <ul className="divide-y divide-slate-100 px-5">
        {a.herramientas.map((h: any) => (
          <li key={h.nombre} className="py-2.5">
            <p className="flex items-center gap-1.5 font-mono text-[12px] font-medium text-slate-800"><Wrench className="size-3 text-amber-500" />{h.nombre}({h.parametros.join(', ')})</p>
            <p className="mt-0.5 text-[11.5px] leading-snug text-slate-500">{h.descripcion}</p>
          </li>
        ))}
      </ul>
      <button onClick={() => setPrompt(!prompt)} className="flex w-full items-center gap-1.5 border-t border-slate-100 px-5 py-2.5 text-[11.5px] font-medium text-slate-500 hover:text-indigo-600 cursor-pointer">
        <ChevronDown className={cn('size-3.5 transition', prompt && 'rotate-180')} /> Prompt de sistema
      </button>
      {prompt && <pre className="scroll-fino max-h-80 overflow-auto whitespace-pre-wrap bg-ink-900 px-5 py-4 font-mono text-[11px] leading-relaxed text-slate-300">{a.prompt}</pre>}
    </Tarjeta>
  )
}

export default function Arquitectura() {
  const { salud } = useGlobal()
  const [arq, setArq] = useState<any>(null)
  useEffect(() => { api.arquitectura().then(setArq) }, [])

  return (
    <div className="scroll-fino h-full overflow-y-auto">
      <div className="mx-auto max-w-6xl space-y-8 px-6 py-8">
        <section>
          <Insignia clase="bg-indigo-50 text-indigo-700 ring-indigo-600/20">Sistema multiagente · humano en el bucle</Insignia>
          <h1 className="mt-3 text-3xl font-semibold tracking-tight text-slate-900">Dos agentes que razonan, un núcleo que decide y <span className="texto-gradiente">una persona que aprueba</span>.</h1>
          <p className="mt-2 max-w-3xl text-[14px] leading-relaxed text-slate-600">
            El <b className="text-indigo-600">Orquestador</b> entiende la consulta del estudiante y coordina; el <b className="text-teal-600">Especialista académico</b> valida
            requisitos, cruces de horario y créditos usando herramientas deterministas; y ninguna matrícula se confirma sin la aprobación
            de la <b className="text-rose-600">Coordinación Académica</b>.
          </p>
        </section>

        <Tarjeta className="fondo-malla p-4"><Diagrama modelo={salud?.modelo} /></Tarjeta>

        <section>
          <h2 className="text-lg font-semibold text-slate-900">Garantías que viven en el código, no en el prompt</h2>
          <div className="mt-3 grid gap-3 md:grid-cols-2 lg:grid-cols-3">
            {GARANTIAS.map((g) => (
              <Tarjeta key={g.titulo} className="p-4">
                <div className="mb-2 grid size-9 place-items-center rounded-xl bg-rose-50 text-rose-500"><g.icono className="size-4" /></div>
                <p className="text-[13px] font-semibold text-slate-800">{g.titulo}</p>
                <p className="mt-1 text-[12px] leading-relaxed text-slate-500">{g.texto}</p>
              </Tarjeta>
            ))}
          </div>
        </section>

        <section>
          <h2 className="text-lg font-semibold text-slate-900">Recorrido de una matrícula</h2>
          <ol className="mt-3 grid gap-2 md:grid-cols-2">
            {PASOS.map(([quien, que], i) => (
              <li key={i} className="flex gap-3 rounded-xl border border-slate-200/80 bg-white p-3">
                <span className="grid size-7 shrink-0 place-items-center rounded-lg bg-slate-900 font-mono text-[11px] font-bold text-white">{i + 1}</span>
                <p className="text-[12.5px] leading-relaxed text-slate-600"><b className="text-slate-800">{quien}.</b> {que}</p>
              </li>
            ))}
          </ol>
        </section>

        {arq && (
          <>
            <section>
              <h2 className="text-lg font-semibold text-slate-900">Agentes y herramientas <span className="text-sm font-normal text-slate-400">(definiciones reales servidas por la API)</span></h2>
              <div className="mt-3 grid gap-4 lg:grid-cols-2">{arq.agentes.map((a: any) => <AgenteCard key={a.id} a={a} />)}</div>
            </section>
            <section className="grid gap-4 lg:grid-cols-[1fr_380px]">
              <Tarjeta className="p-5">
                <h2 className="text-sm font-semibold text-slate-900">Reglas del motor</h2>
                <ul className="mt-3 grid gap-x-6 gap-y-1.5 sm:grid-cols-2">
                  {arq.reglas.map((r: any) => (
                    <li key={r.id} className="flex items-center gap-2 text-[12.5px]">
                      <span className="rounded bg-amber-50 px-1.5 font-mono text-[10.5px] text-amber-700 ring-1 ring-amber-200">{r.id}</span>
                      <span className="flex-1 text-slate-700">{r.nombre}</span>
                      <span className="text-[10.5px] text-slate-400">{r.articulo}</span>
                    </li>
                  ))}
                </ul>
              </Tarjeta>
              <Tarjeta className="border-rose-200 bg-rose-50/40 p-5">
                <p className="flex items-center gap-1.5 text-sm font-semibold text-rose-800"><ShieldCheck className="size-4" /> Puerta de Coordinación</p>
                <p className="mt-2 text-[12.5px] leading-relaxed text-rose-900/80">{arq.puerta.descripcion}</p>
                <p className="mt-3 font-mono text-[11px] text-rose-700">herramientas_con_poder_de_aprobar = [{arq.puerta.herramientas_con_poder_de_aprobar.join(', ')}]</p>
              </Tarjeta>
            </section>
          </>
        )}
      </div>
    </div>
  )
}
