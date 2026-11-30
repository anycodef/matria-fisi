import { BarChart3, CheckCircle2, ChevronRight, Coins, FlaskConical, History, Loader2, Play, Timer, Wrench, XCircle } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Inspector } from '../components/inspector/Inspector'
import { BarraProgreso, Boton, Insignia, Metrica, Pestanas, Tarjeta, Vacio } from '../components/ui'
import { api } from '../lib/api'
import { useGlobal } from '../lib/contexto'
import type { EventoTraza, Run } from '../lib/tipos'
import { ESTADO, VEREDICTO, cn, fechaHora, ms } from '../lib/util'

function Ejecuciones({ inicial }: { inicial?: string }) {
  const { estudiantes, version } = useGlobal()
  const [lista, setLista] = useState<Run[]>([])
  const [run, setRun] = useState<Run | null>(null)
  const [visibles, setVisibles] = useState<EventoTraza[] | null>(null)
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null)

  useEffect(() => { api.runs().then((r) => { setLista(r); const id = inicial || r[0]?.id; if (id) abrir(id) }) }, [version])
  useEffect(() => () => { if (timer.current) clearTimeout(timer.current) }, [])

  async function abrir(id: string) {
    if (timer.current) clearTimeout(timer.current)
    setVisibles(null)
    setRun(await api.run(id))
  }

  function reproducir() {
    if (!run) return
    if (timer.current) clearTimeout(timer.current)
    const evs = run.eventos
    let i = 0
    setVisibles([])
    const paso = () => {
      i += 1
      setVisibles(evs.slice(0, i))
      if (i < evs.length) {
        const delta = evs[i].t_ms - evs[i - 1].t_ms
        timer.current = setTimeout(paso, Math.min(650, Math.max(160, delta)))
      } else timer.current = null
    }
    timer.current = setTimeout(paso, 200)
  }

  const nombre = (c: string) => estudiantes.find((e) => e.codigo === c)?.nombre ?? c
  const reproduciendo = visibles !== null && run !== null && visibles.length < run.eventos.length

  return (
    <div className="flex min-h-0 flex-1">
      <div className="scroll-fino w-[340px] shrink-0 overflow-y-auto border-r border-slate-200/80 bg-white">
        {lista.length === 0 && <Vacio icono={<History className="size-5" />} titulo="Sin ejecuciones" texto="Conversa con el asistente para generar trazas." />}
        {lista.map((r) => (
          <button key={r.id} onClick={() => abrir(r.id)}
            className={cn('w-full border-b border-slate-100 px-4 py-3 text-left transition cursor-pointer', run?.id === r.id ? 'bg-indigo-50/70' : 'hover:bg-slate-50')}>
            <div className="flex items-center gap-2">
              <span className="font-mono text-[10.5px] text-slate-400">{r.id}</span>
              <Insignia clase={r.modo === 'claude' ? 'bg-indigo-50 text-indigo-700 ring-indigo-600/20' : undefined}>{r.modo}</Insignia>
              <span className="ml-auto text-[10px] text-slate-400">{fechaHora(r.creada)}</span>
            </div>
            <p className="mt-1 line-clamp-2 text-[12.5px] text-slate-700">“{r.mensaje}”</p>
            <p className="mt-1 text-[10.5px] text-slate-500">{nombre(r.estudiante)} · {ms(r.metricas?.duracion_ms)} · {r.metricas?.llamadas_herramientas} herramientas · {r.metricas?.delegaciones} delegación(es)</p>
          </button>
        ))}
      </div>
      <div className="flex min-w-0 flex-1 flex-col">
        {run ? (
          <>
            <div className="flex items-center gap-3 border-b border-slate-200/80 bg-white px-5 py-3">
              <div className="min-w-0 flex-1">
                <p className="truncate text-[13px] font-semibold text-slate-800">“{run.mensaje}”</p>
                <p className="line-clamp-1 text-[11px] text-slate-500">{run.final?.texto.replaceAll('**', '')}</p>
              </div>
              <Boton tam="sm" onClick={reproducir} disabled={reproduciendo}>
                {reproduciendo ? <Loader2 className="size-3.5 animate-spin" /> : <Play className="size-3.5" />} Reproducir ejecución
              </Boton>
            </div>
            <Inspector className="min-h-0 flex-1" titulo="Traza de la ejecución" eventos={visibles ?? run.eventos}
              metricas={reproduciendo ? null : run.metricas} enCurso={reproduciendo} modo={run.modo} />
          </>
        ) : <Vacio icono={<History className="size-5" />} titulo="Selecciona una ejecución" />}
      </div>
    </div>
  )
}

function Metricas() {
  const { version } = useGlobal()
  const [m, setM] = useState<any>(null)
  useEffect(() => { api.metricas().then(setM) }, [version])
  if (!m) return <div className="p-6"><div className="shimmer h-40 rounded-2xl" /></div>
  const reglas = Object.entries(m.reglas_incumplidas as Record<string, number>)
  const maxR = Math.max(1, ...reglas.map(([, n]) => n))
  const totalSol = Object.values(m.solicitudes as Record<string, number>).reduce((a, b) => a + b, 0)
  return (
    <div className="scroll-fino flex-1 overflow-y-auto p-6">
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Metrica etiqueta="Ejecuciones de agentes" valor={m.ejecuciones} icono={<History className="size-4" />} tono="indigo" />
        <Metrica etiqueta="Duración promedio" valor={ms(m.promedios.duracion_ms)} icono={<Timer className="size-4" />} tono="teal" />
        <Metrica etiqueta="Herramientas por turno" valor={m.promedios.herramientas} sub={`${m.promedios.llamadas_llm} llamadas LLM/turno`} icono={<Wrench className="size-4" />} tono="amber" />
        <Metrica etiqueta="Costo acumulado (LLM)" valor={`$${m.costo_total_usd.toFixed(4)}`} icono={<Coins className="size-4" />} tono="emerald" />
      </div>
      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        <Tarjeta className="p-5">
          <p className="text-sm font-semibold text-slate-800">Reglas que más se incumplen</p>
          <p className="text-[11px] text-slate-500">Sobre todas las propuestas evaluadas por el motor de reglas</p>
          <div className="mt-4 space-y-2.5">
            {reglas.length === 0 && <p className="text-xs text-slate-400">Aún no hay propuestas evaluadas.</p>}
            {reglas.map(([r, n]) => (
              <div key={r} className="flex items-center gap-3">
                <span className="w-9 font-mono text-[11px] text-slate-500">{r}</span>
                <div className="flex-1"><BarraProgreso valor={n} max={maxR} clase="bg-gradient-to-r from-rose-400 to-amber-400" alto="h-2.5" /></div>
                <span className="w-6 text-right text-xs tabular-nums text-slate-600">{n}</span>
              </div>
            ))}
          </div>
        </Tarjeta>
        <Tarjeta className="p-5">
          <p className="text-sm font-semibold text-slate-800">Embudo de solicitudes</p>
          <p className="text-[11px] text-slate-500">Estado y veredicto de cada propuesta</p>
          <div className="mt-4 space-y-2.5">
            {Object.entries(m.solicitudes as Record<string, number>).map(([e, n]) => (
              <div key={e} className="flex items-center gap-3">
                <span className="w-40"><Insignia clase={ESTADO[e as keyof typeof ESTADO]?.clase}>{ESTADO[e as keyof typeof ESTADO]?.etiqueta ?? e}</Insignia></span>
                <div className="flex-1"><BarraProgreso valor={n} max={totalSol} alto="h-2.5" /></div>
                <span className="w-6 text-right text-xs tabular-nums text-slate-600">{n}</span>
              </div>
            ))}
          </div>
          <div className="mt-5 flex flex-wrap gap-2 border-t border-slate-100 pt-4">
            {Object.entries(m.veredictos as Record<string, number>).map(([v, n]) => (
              <Insignia key={v} clase={VEREDICTO[v as keyof typeof VEREDICTO].clase} punto={VEREDICTO[v as keyof typeof VEREDICTO].punto}>
                {VEREDICTO[v as keyof typeof VEREDICTO].etiqueta}: {n}
              </Insignia>
            ))}
          </div>
        </Tarjeta>
      </div>
    </div>
  )
}

function Evaluaciones() {
  const { modo, salud } = useGlobal()
  const [esc, setEsc] = useState<any[]>([])
  const [res, setRes] = useState<any>(null)
  const [corriendo, setCorriendo] = useState(false)
  const [abierto, setAbierto] = useState<string | null>(null)
  useEffect(() => { api.escenarios().then(setEsc) }, [])

  async function correr() {
    setCorriendo(true)
    try { setRes(await api.ejecutarEvals(modo)) } finally { setCorriendo(false) }
  }
  const porId = new Map<string, any>((res?.resultados ?? []).map((r: any) => [r.id, r]))

  return (
    <div className="scroll-fino flex-1 overflow-y-auto p-6">
      <Tarjeta className="flex flex-wrap items-center gap-4 p-5">
        <div className="grid size-11 place-items-center rounded-2xl bg-violet-50 text-violet-600"><FlaskConical className="size-5" /></div>
        <div className="min-w-0 flex-1">
          <p className="text-sm font-semibold text-slate-800">Suite de evaluación de comportamiento</p>
          <p className="text-[11.5px] text-slate-500">{esc.length} escenarios conversacionales en una base aislada. Verifican intención, delegación, herramientas, dictamen, reglas y la puerta de Coordinación.</p>
        </div>
        {res && (
          <div className="text-right">
            <p className={cn('text-2xl font-semibold tabular-nums', res.aprobados === res.total ? 'text-emerald-600' : 'text-amber-600')}>{res.aprobados}/{res.total}</p>
            <p className="text-[10.5px] text-slate-500">{ms(res.duracion_ms)} · {res.modo}{res.costo_usd ? ` · $${res.costo_usd}` : ''}</p>
          </div>
        )}
        <Boton onClick={correr} disabled={corriendo}>
          {corriendo ? <Loader2 className="size-4 animate-spin" /> : <Play className="size-4" />} Ejecutar en modo {modo === 'claude' ? `Claude (${salud?.modelo})` : 'simulado'}
        </Boton>
      </Tarjeta>
      <div className="mt-4 space-y-2">
        {esc.map((e) => {
          const r = porId.get(e.id)
          const ok = r?.ok
          return (
            <Tarjeta key={e.id} className="overflow-hidden">
              <button onClick={() => setAbierto(abierto === e.id ? null : e.id)} className="flex w-full items-center gap-3 px-4 py-3 text-left cursor-pointer">
                {r ? (ok ? <CheckCircle2 className="size-5 text-emerald-500" /> : <XCircle className="size-5 text-rose-500" />)
                  : corriendo ? <Loader2 className="size-5 animate-spin text-slate-300" /> : <span className="size-5 rounded-full border-2 border-dashed border-slate-200" />}
                <span className="font-mono text-[11px] text-slate-400">{e.id}</span>
                <span className="flex-1 text-[13px] font-medium text-slate-700">{e.titulo}</span>
                {r && <span className="text-[11px] text-slate-400">{r.checks.filter((c: any) => c.ok).length}/{r.checks.length} checks · {ms(r.duracion_ms)}</span>}
                <ChevronRight className={cn('size-4 text-slate-300 transition', abierto === e.id && 'rotate-90')} />
              </button>
              {abierto === e.id && (
                <div className="space-y-3 border-t border-slate-100 bg-slate-50/50 px-4 py-3">
                  <div className="space-y-1">
                    {e.turnos.map((t: string, i: number) => (
                      <p key={i} className="text-xs text-slate-600"><span className="mr-1.5 rounded bg-indigo-100 px-1 font-mono text-[10px] text-indigo-700">turno {i + 1}</span>{t}</p>
                    ))}
                  </div>
                  {r && (
                    <>
                      <p className="rounded-lg bg-white px-3 py-2 text-xs text-slate-600 ring-1 ring-slate-200">{r.respuesta.replaceAll('**', '')}</p>
                      <ul className="grid gap-1 md:grid-cols-2">
                        {r.checks.map((c: any, i: number) => (
                          <li key={i} className="flex items-start gap-1.5 text-[11.5px]">
                            {c.ok ? <CheckCircle2 className="mt-0.5 size-3.5 shrink-0 text-emerald-500" /> : <XCircle className="mt-0.5 size-3.5 shrink-0 text-rose-500" />}
                            <span className="text-slate-700">{c.nombre}{c.detalle && <span className="text-slate-400"> — {c.detalle}</span>}</span>
                          </li>
                        ))}
                      </ul>
                      {r.error && <p className="text-xs text-rose-600">{r.error}</p>}
                    </>
                  )}
                </div>
              )}
            </Tarjeta>
          )
        })}
      </div>
    </div>
  )
}

export default function Observabilidad({ inicial }: { inicial?: string }) {
  const [tab, setTab] = useState<'ejecuciones' | 'metricas' | 'evals'>('ejecuciones')
  return (
    <div className="flex h-full flex-col">
      <header className="flex items-center gap-4 border-b border-slate-200/80 bg-white px-6 py-4">
        <div>
          <h1 className="text-[15px] font-semibold text-slate-900">Observabilidad del sistema agéntico</h1>
          <p className="text-[11.5px] text-slate-500">Cada decisión de los agentes es trazable, reproducible y evaluable.</p>
        </div>
        <div className="ml-auto">
          <Pestanas valor={tab} onCambio={setTab} opciones={[
            { id: 'ejecuciones', etiqueta: <span className="flex items-center gap-1"><History className="size-3.5" /> Ejecuciones</span> },
            { id: 'metricas', etiqueta: <span className="flex items-center gap-1"><BarChart3 className="size-3.5" /> Métricas</span> },
            { id: 'evals', etiqueta: <span className="flex items-center gap-1"><FlaskConical className="size-3.5" /> Evaluaciones</span> }]} />
        </div>
      </header>
      {tab === 'ejecuciones' && <Ejecuciones inicial={inicial} />}
      {tab === 'metricas' && <Metricas />}
      {tab === 'evals' && <Evaluaciones />}
    </div>
  )
}
