import { ArrowUp, BellRing, ChevronDown, Eye, Loader2, PanelRightClose, PanelRightOpen, RefreshCw, Sparkles, TriangleAlert } from 'lucide-react'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useGlobal } from '../lib/contexto'
import { Adjuntos, PasosPuerta } from '../components/Adjuntos'
import { Inspector } from '../components/inspector/Inspector'
import { BarraProgreso, Boton, Insignia, Tarjeta, Texto } from '../components/ui'
import { api, chatEnVivo, ErrorApi } from '../lib/api'
import type { Adjunto, Auditoria, EstudianteDetalle, EventoTraza, Metricas, Modo } from '../lib/tipos'
import { AGENTES, CONDICION, ESTADO, cn, iniciales, ms, uid } from '../lib/util'

interface Mensaje {
  id: string
  rol: 'usuario' | 'asistente' | 'aviso'
  texto: string
  adjuntos?: Adjunto[]
  run_id?: string
  eventos?: EventoTraza[]
  metricas?: Metricas
  modo?: Modo
  error?: boolean
  tono?: 'exito' | 'aviso' | 'peligro'
}

const SUGERENCIAS: Record<string, string[]> = {
  '20200101': [
    'Quiero llevar Base de Datos II G1, Sistemas Operativos G1, Ingeniería de Software I y Redes 1',
    'Quiero Inteligencia Artificial G1 y Desarrollo Web',
  ],
  '20210202': ['Quiero llevar Estructura de Datos y Algorítmica III', '¿Qué pasa si desaprobé un curso dos veces?'],
  '20190303': ['Quiero llevar Prácticas Pre-profesionales', 'Arma mi horario en la tarde'],
  '20250404': [
    'Quiero llevar Algorítmica II, Cálculo II, Física II, Estadística, Organización y Administración y Contabilidad y Finanzas',
    'Solicito una excepción de créditos porque trabajo los fines de semana y necesito adelantar',
  ],
  '20180505': ['¿Qué cursos me faltan para egresar? Arma mi matrícula'],
}
const COMUNES = ['¿Qué cursos me recomiendas?', '¿Cuántos créditos como máximo puedo llevar?', '¿Cuál es el estado de mi solicitud?']

function Perfil({ d }: { d: EstudianteDetalle | null }) {
  if (!d) return <div className="space-y-3 p-4">{[1, 2, 3].map((i) => <div key={i} className="shimmer h-24 rounded-2xl" />)}</div>
  const cond = CONDICION[d.condicion]
  const sol = d.estado.confirmada ?? d.estado.pendiente ?? d.estado.borrador
  const desap = Object.entries(d.desaprobados_pendientes)
  return (
    <div className="space-y-3 p-4">
      <Tarjeta className="overflow-hidden">
        <div className="fondo-malla h-14 bg-gradient-to-r from-indigo-500/10 via-violet-500/10 to-teal-500/10" />
        <div className="-mt-7 px-4 pb-4">
          <div className="grid size-14 place-items-center rounded-2xl bg-gradient-to-br from-indigo-500 to-teal-500 text-lg font-bold text-white shadow-lg shadow-indigo-500/25 ring-4 ring-white">
            {iniciales(d.nombre)}
          </div>
          <p className="mt-2 text-sm font-semibold text-slate-900">{d.nombre}</p>
          <p className="text-[11px] text-slate-500">{d.codigo} · {d.escuela}</p>
          <div className="mt-2 flex flex-wrap gap-1.5">
            <Insignia clase={cond.clase}>{cond.etiqueta}</Insignia>
            <Insignia>Ciclo {d.ciclo_relativo}</Insignia>
          </div>
          <p className="mt-2 text-[11px] leading-snug text-slate-500">{d.perfil}</p>
        </div>
      </Tarjeta>

      <Tarjeta className="p-4">
        <div className="flex items-baseline justify-between">
          <p className="text-[11px] font-medium text-slate-500">Avance del plan</p>
          <p className="text-[11px] tabular-nums text-slate-500"><b className="text-slate-800">{d.creditos_aprobados}</b>/{d.creditos_plan} cr.</p>
        </div>
        <div className="mt-2"><BarraProgreso valor={d.creditos_aprobados} max={d.creditos_plan} clase="bg-gradient-to-r from-indigo-500 to-teal-500" alto="h-2" /></div>
        <dl className="mt-3 grid grid-cols-3 gap-2 text-center">
          {[['Promedio', d.promedio_ponderado.toFixed(2)], ['Límite', `${d.limite_creditos} cr`], ['Mínimo', `${d.minimo_creditos} cr`]].map(([k, v]) => (
            <div key={k} className="rounded-xl bg-slate-50 py-2">
              <dt className="text-[10px] text-slate-500">{k}</dt>
              <dd className="text-sm font-semibold tabular-nums text-slate-800">{v}</dd>
            </div>
          ))}
        </dl>
        {desap.length > 0 && (
          <div className="mt-3 rounded-xl bg-rose-50 px-3 py-2 text-[11px] text-rose-700 ring-1 ring-rose-100">
            <p className="flex items-center gap-1 font-semibold"><TriangleAlert className="size-3.5" /> Cursos desaprobados</p>
            {desap.map(([c, n]) => <p key={c} className="mt-0.5">{c} · desaprobado {n} {n === 1 ? 'vez' : 'veces'}</p>)}
          </div>
        )}
      </Tarjeta>

      <Tarjeta className="p-4">
        <div className="mb-3 flex items-center justify-between">
          <div>
            <p className="text-[11px] font-medium text-slate-500">Mi matrícula</p>
            {sol && <p className="font-mono text-[10.5px] text-slate-400">{sol.id}</p>}
          </div>
          {sol && <Insignia clase={ESTADO[sol.estado].clase}>{ESTADO[sol.estado].etiqueta}</Insignia>}
        </div>
        {sol ? <PasosPuerta estado={sol.estado} /> : <p className="text-[11px] text-slate-500">Aún no tienes una propuesta. Pídele al asistente que arme tu matrícula.</p>}
        {sol?.constancia && <p className="mt-3 rounded-lg bg-emerald-50 px-2 py-1.5 text-center font-mono text-[11px] text-emerald-700">Constancia {sol.constancia}</p>}
      </Tarjeta>
    </div>
  )
}

function Burbuja({ m, onTraza, seleccionado, onEnviar, estados }:
  { m: Mensaje; onTraza: () => void; seleccionado: boolean; onEnviar: (id: string) => Promise<void>; estados: Record<string, string> }) {
  if (m.rol === 'usuario') {
    return (
      <div className="flex justify-end animate-fade-up">
        <div className="max-w-[78%] rounded-2xl rounded-br-md bg-gradient-to-br from-indigo-600 to-indigo-500 px-4 py-2.5 text-[13.5px] leading-relaxed text-white shadow-sm shadow-indigo-500/20">{m.texto}</div>
      </div>
    )
  }
  if (m.rol === 'aviso') {
    const tonos = { exito: 'bg-emerald-50 text-emerald-800 ring-emerald-200', aviso: 'bg-amber-50 text-amber-800 ring-amber-200', peligro: 'bg-rose-50 text-rose-800 ring-rose-200' }
    return (
      <div className="flex justify-center animate-fade-up">
        <div className={cn('flex max-w-[85%] items-start gap-2 rounded-xl px-3.5 py-2.5 text-xs ring-1', tonos[m.tono ?? 'aviso'])}>
          <BellRing className="mt-0.5 size-3.5 shrink-0" /><span><Texto>{m.texto}</Texto></span>
        </div>
      </div>
    )
  }
  const herramientas = m.eventos?.filter((e) => e.tipo === 'herramienta').length ?? 0
  return (
    <div className="flex gap-3 animate-fade-up">
      <div className="grid size-8 shrink-0 place-items-center rounded-xl bg-gradient-to-br from-indigo-500 to-teal-500 text-white shadow-sm"><Sparkles className="size-4" /></div>
      <div className="min-w-0 max-w-[88%] flex-1">
        <p className="mb-1 text-[11px] font-medium text-slate-500">MatrIA <span className="text-slate-400">· Orquestador</span></p>
        <div className={cn('rounded-2xl rounded-tl-md border bg-white px-4 py-3 text-[13.5px] leading-relaxed text-slate-700 shadow-[0_1px_2px_rgba(15,23,42,0.04)]', m.error ? 'border-rose-200' : 'border-slate-200')}>
          <Texto>{m.texto}</Texto>
        </div>
        {m.adjuntos && m.adjuntos.length > 0 && <Adjuntos adjuntos={m.adjuntos} onEnviar={onEnviar} estados={estados} />}
        {m.run_id && (
          <button onClick={onTraza} className={cn('mt-1.5 inline-flex items-center gap-1.5 rounded-md px-1.5 py-0.5 text-[10.5px] transition cursor-pointer',
            seleccionado ? 'bg-indigo-50 text-indigo-600' : 'text-slate-400 hover:text-indigo-600')}>
            <Eye className="size-3" /> {seleccionado ? 'Traza en el inspector' : 'Ver traza'} · <span className="font-mono">{m.run_id}</span> · {ms(m.metricas?.duracion_ms)} · {herramientas} herramientas
            {m.modo === 'claude' && ` · ${m.metricas?.llamadas_llm} llamadas LLM`}
          </button>
        )}
      </div>
    </div>
  )
}

function Pensando({ eventos }: { eventos: EventoTraza[] }) {
  const ultimo = [...eventos].reverse().find((e) => !['regla', 'fin'].includes(e.tipo))
  const ag = ultimo ? AGENTES[ultimo.agente] : AGENTES.orquestador
  const pasos = eventos.filter((e) => ['intencion', 'delegacion', 'herramienta', 'dictamen', 'retorno'].includes(e.tipo)).slice(-5)
  return (
    <div className="flex gap-3 animate-fade-up">
      <div className="grid size-8 shrink-0 place-items-center rounded-xl bg-gradient-to-br from-indigo-500 to-teal-500 text-white"><Loader2 className="size-4 animate-spin" /></div>
      <div className="rounded-2xl rounded-tl-md border border-slate-200 bg-white px-4 py-3 shadow-sm">
        <p className="text-[12.5px] text-slate-600">
          <span className="font-semibold" style={{ color: ag.color === '#818cf8' ? '#4f46e5' : ag.color === '#2dd4bf' ? '#0d9488' : '#b45309' }}>{ag.nombre}</span>{' '}
          {ultimo?.tipo === 'herramienta' ? <>ejecuta <code className="font-mono text-[11.5px]">{ultimo.titulo}()</code></> : ultimo?.titulo?.toLowerCase() ?? 'analizando tu consulta'}…
        </p>
        {pasos.length > 0 && (
          <div className="mt-2 flex flex-wrap gap-1">
            {pasos.map((p) => (
              <span key={p.id} className="rounded-md bg-slate-50 px-1.5 py-0.5 font-mono text-[10px] text-slate-500 ring-1 ring-slate-200/70">{p.tipo === 'herramienta' ? p.titulo : p.tipo}</span>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

export default function Asistente() {
  const { estudiante, setEstudiante, estudiantes, modo, salud } = useGlobal()
  const [sesion, setSesion] = useState(() => `${estudiante}-${uid()}`)
  const [detalle, setDetalle] = useState<EstudianteDetalle | null>(null)
  const [mensajes, setMensajes] = useState<Mensaje[]>([])
  const [texto, setTexto] = useState('')
  const [enCurso, setEnCurso] = useState(false)
  const [vivos, setVivos] = useState<EventoTraza[]>([])
  const [sel, setSel] = useState<string | null>(null)
  const [estados, setEstados] = useState<Record<string, string>>({})
  const [inspector, setInspector] = useState(true)
  const vistas = useRef<Set<number> | null>(null)
  const fin = useRef<HTMLDivElement>(null)

  const cargar = useCallback(async () => {
    const [d, sols, notif] = await Promise.all([
      api.estudiante(estudiante), api.solicitudesEstudiante(estudiante), api.notificaciones(estudiante),
    ])
    setDetalle(d)
    setEstados(Object.fromEntries(sols.map((s) => [s.id, s.estado])))
    avisar(notif)
  }, [estudiante])

  function avisar(notif: Auditoria[]) {
    if (vistas.current === null) { vistas.current = new Set(notif.map((n) => n.id)); return }
    const nuevas = notif.filter((n) => !vistas.current!.has(n.id)).reverse()
    for (const n of nuevas) {
      vistas.current.add(n.id)
      const acc = n.accion.replace('solicitud_', '')
      const com = n.detalle?.comentario ? ` Comentario: «${n.detalle.comentario}».` : ''
      const texto = acc === 'aprobada'
        ? `**Coordinación aprobó tu solicitud ${n.solicitud}.** Tu matrícula está confirmada · constancia **${n.detalle?.constancia}**.${com}`
        : acc === 'observada' ? `**Coordinación observó tu solicitud ${n.solicitud}.**${com} Pídeme ajustar la propuesta.`
          : `**Coordinación rechazó tu solicitud ${n.solicitud}.**${com}`
      setMensajes((m) => [...m, { id: uid(), rol: 'aviso', texto, tono: acc === 'aprobada' ? 'exito' : acc === 'observada' ? 'aviso' : 'peligro' }])
    }
  }

  useEffect(() => { cargar().catch(() => undefined) }, [cargar])
  useEffect(() => {
    const id = setInterval(() => { if (!document.hidden) cargar().catch(() => undefined) }, 4000)
    return () => clearInterval(id)
  }, [cargar])
  useEffect(() => { fin.current?.scrollIntoView({ behavior: 'smooth', block: 'end' }) }, [mensajes.length, vivos.length, enCurso])

  async function enviar(msg: string) {
    const limpio = msg.trim()
    if (!limpio || enCurso) return
    setTexto('')
    setMensajes((m) => [...m, { id: uid(), rol: 'usuario', texto: limpio }])
    setEnCurso(true)
    setVivos([])
    setSel(null)
    const acumulados: EventoTraza[] = []
    try {
      const final = await chatEnVivo({ sesion, estudiante, mensaje: limpio, modo }, (e) => {
        acumulados.push(e)
        setVivos([...acumulados])
      })
      setMensajes((m) => [...m, {
        id: uid(), rol: 'asistente', texto: final.texto, adjuntos: final.adjuntos, run_id: final.run_id,
        eventos: [...acumulados], metricas: final.metricas, modo: final.modo,
      }])
      setSel(final.run_id)
    } catch (e) {
      setMensajes((m) => [...m, { id: uid(), rol: 'asistente', error: true, texto: `No pude completar la consulta: ${(e as Error).message}`, eventos: [...acumulados] }])
    } finally {
      setEnCurso(false)
      cargar().catch(() => undefined)
    }
  }

  async function enviarCoordinacion(id: string) {
    try {
      await api.enviar(id, estudiante, 'Enviado desde el botón de la tarjeta de dictamen.')
      setMensajes((m) => [...m, { id: uid(), rol: 'aviso', tono: 'exito', texto: `Enviaste la solicitud **${id}** a Coordinación Académica. Queda **pendiente de aprobación**.` }])
    } catch (e) {
      const msg = e instanceof ErrorApi ? e.message : String(e)
      setMensajes((m) => [...m, { id: uid(), rol: 'aviso', tono: 'peligro', texto: msg }])
    }
    await cargar()
  }

  const elegido = useMemo(() => mensajes.find((m) => m.run_id === sel), [mensajes, sel])
  const eventosInspector = enCurso ? vivos : elegido?.eventos ?? []
  const sugerencias = [...(SUGERENCIAS[estudiante] ?? []), ...COMUNES]
  const borrador = detalle?.estado.borrador
  if (borrador && borrador.dictamen.veredicto !== 'NO_APTO') sugerencias.unshift('Sí, envíala a Coordinación')

  return (
    <div className="flex h-full">
      <div className="hidden w-[300px] shrink-0 flex-col border-r border-slate-200/80 bg-slate-50/50 xl:flex">
        <div className="border-b border-slate-200/80 bg-white px-4 py-3">
          <label className="text-[10.5px] font-semibold uppercase tracking-wide text-slate-400">Estudiante de demostración</label>
          <div className="relative mt-1">
            <select value={estudiante} onChange={(e) => setEstudiante(e.target.value)}
              className="w-full cursor-pointer appearance-none rounded-lg border border-slate-200 bg-white py-2 pl-3 pr-8 text-[13px] font-medium text-slate-800 focus:border-indigo-400 focus:outline-none focus:ring-2 focus:ring-indigo-100">
              {estudiantes.map((e) => <option key={e.codigo} value={e.codigo}>{e.nombre} · ciclo {e.ciclo}</option>)}
            </select>
            <ChevronDown className="pointer-events-none absolute right-2.5 top-2.5 size-4 text-slate-400" />
          </div>
        </div>
        <div className="scroll-fino min-h-0 flex-1 overflow-y-auto"><Perfil d={detalle} /></div>
      </div>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center gap-3 border-b border-slate-200/80 bg-white/80 px-5 py-3 backdrop-blur">
          <div className="min-w-0">
            <h1 className="text-[15px] font-semibold text-slate-900">Asistente de matrícula {salud?.periodo}</h1>
            <p className="truncate text-[11.5px] text-slate-500">El Orquestador entiende · el Especialista valida · Coordinación aprueba</p>
          </div>
          <div className="ml-auto flex items-center gap-2">
            <Insignia clase={modo === 'claude' ? 'bg-indigo-50 text-indigo-700 ring-indigo-600/20' : 'bg-slate-100 text-slate-600 ring-slate-500/20'} punto={modo === 'claude' ? 'bg-indigo-500' : 'bg-slate-400'}>
              {modo === 'claude' ? `Claude · ${salud?.modelo}` : 'Modo simulado'}
            </Insignia>
            <Boton variante="fantasma" tam="sm" className="whitespace-nowrap" onClick={async () => { await api.reiniciarSesion(sesion); setSesion(`${estudiante}-${uid()}`); setMensajes([]); setSel(null) }}>
              <RefreshCw className="size-3.5" /> Nueva conversación
            </Boton>
            <Boton variante="secundario" tam="sm" className="hidden whitespace-nowrap lg:inline-flex" onClick={() => setInspector(!inspector)}>
              {inspector ? <PanelRightClose className="size-3.5" /> : <PanelRightOpen className="size-3.5" />} Inspector
            </Boton>
          </div>
        </header>

        <div className="scroll-fino min-h-0 flex-1 overflow-y-auto">
          <div className="mx-auto max-w-3xl space-y-5 px-5 py-6">
            {mensajes.length === 0 && (
              <div className="py-6 text-center">
                <div className="mx-auto mb-4 grid size-14 place-items-center rounded-2xl bg-gradient-to-br from-indigo-500 to-teal-500 text-white shadow-lg shadow-indigo-500/25"><Sparkles className="size-6" /></div>
                <h2 className="text-xl font-semibold tracking-tight text-slate-900">Hola{detalle ? `, ${detalle.nombre.split(' ')[0]}` : ''}. ¿Qué quieres llevar este ciclo?</h2>
                <p className="mx-auto mt-1.5 max-w-md text-[13px] text-slate-500">Puedo recomendarte cursos, armar un horario sin cruces, validar prerrequisitos y créditos, y enviar tu solicitud a Coordinación Académica.</p>
              </div>
            )}
            {mensajes.map((m) => (
              <Burbuja key={m.id} m={m} seleccionado={sel === m.run_id && !enCurso} onTraza={() => { setSel(m.run_id!); setInspector(true) }}
                onEnviar={enviarCoordinacion} estados={estados} />
            ))}
            {enCurso && <Pensando eventos={vivos} />}
            <div ref={fin} />
          </div>
        </div>

        <div className="border-t border-slate-200/80 bg-white px-5 pb-4 pt-3">
          <div className="mx-auto max-w-3xl">
            <div className="scroll-fino mb-2.5 flex gap-1.5 overflow-x-auto pb-1">
              {sugerencias.map((s) => (
                <button key={s} disabled={enCurso} onClick={() => enviar(s)}
                  className="shrink-0 cursor-pointer rounded-full border border-slate-200 bg-white px-3 py-1 text-[11.5px] text-slate-600 transition hover:border-indigo-300 hover:bg-indigo-50 hover:text-indigo-700 disabled:opacity-50"
                  title={s}>{s.length > 64 ? `${s.slice(0, 62)}…` : s}</button>
              ))}
            </div>
            <form onSubmit={(e) => { e.preventDefault(); enviar(texto) }}
              className="flex items-end gap-2 rounded-2xl border border-slate-200 bg-white p-2 shadow-sm transition focus-within:border-indigo-300 focus-within:ring-4 focus-within:ring-indigo-50">
              <textarea value={texto} onChange={(e) => setTexto(e.target.value)} rows={1}
                onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); enviar(texto) } }}
                placeholder="Ej.: Quiero llevar Base de Datos II y Sistemas Operativos en la tarde"
                className="max-h-32 min-h-[38px] flex-1 resize-none bg-transparent px-2 py-2 text-[13.5px] text-slate-800 placeholder:text-slate-400 focus:outline-none" />
              <button type="submit" disabled={!texto.trim() || enCurso}
                className="grid size-9 shrink-0 cursor-pointer place-items-center rounded-xl bg-indigo-600 text-white shadow-sm transition hover:bg-indigo-500 disabled:bg-slate-200 disabled:text-slate-400">
                {enCurso ? <Loader2 className="size-4 animate-spin" /> : <ArrowUp className="size-4" />}
              </button>
            </form>
            <p className="mt-1.5 text-center text-[10.5px] text-slate-400">MatrIA nunca confirma una matrícula: solo la Coordinación Académica puede aprobarla.</p>
          </div>
        </div>
      </div>

      {inspector && (
        <Inspector className="hidden w-[min(500px,40vw)] shrink-0 border-l border-ink-700 lg:flex"
          eventos={eventosInspector} metricas={enCurso ? null : elegido?.metricas} enCurso={enCurso} modo={enCurso ? modo : elegido?.modo ?? modo} />
      )}
    </div>
  )
}
