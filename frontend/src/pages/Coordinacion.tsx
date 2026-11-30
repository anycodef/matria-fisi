import { CheckCheck, CircleAlert, ClipboardList, Eye, FileClock, Inbox, MessageSquareWarning, ShieldAlert, ShieldCheck, ThumbsDown, ThumbsUp, X } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { ListaReglas, ResumenDictamen } from '../components/Dictamen'
import { Horario } from '../components/Horario'
import { Inspector } from '../components/inspector/Inspector'
import { Boton, Insignia, Metrica, Pestanas, Tarjeta, Vacio } from '../components/ui'
import { api, ErrorApi } from '../lib/api'
import { useGlobal } from '../lib/contexto'
import type { Run, Solicitud } from '../lib/tipos'
import { CONDICION, ESTADO, VEREDICTO, cn, fechaHora, iniciales } from '../lib/util'

type Filtro = 'PENDIENTE_COORDINACION' | 'APROBADA' | 'OBSERVADA' | 'RECHAZADA' | 'todas'

function Detalle({ id, onDecidido }: { id: string; onDecidido: () => void }) {
  const [s, setS] = useState<Solicitud | null>(null)
  const [comentario, setComentario] = useState('')
  const [excepcion, setExcepcion] = useState(false)
  const [error, setError] = useState<{ msg: string; datos?: any } | null>(null)
  const [enviando, setEnviando] = useState(false)
  const [traza, setTraza] = useState<Run | null>(null)
  const [vista, setVista] = useState<'reglas' | 'horario'>('horario')

  const cargar = useCallback(() => api.solicitud(id).then(setS), [id])
  useEffect(() => { setS(null); setError(null); setComentario(''); setExcepcion(false); cargar() }, [cargar])

  if (!s) return <div className="space-y-3 p-6">{[1, 2, 3].map((i) => <div key={i} className="shimmer h-28 rounded-2xl" />)}</div>
  const exp = s.expediente!
  const pide = s.dictamen.resultados.some((r) => r.estado === 'requiere_excepcion')
  const pendiente = s.estado === 'PENDIENTE_COORDINACION'

  async function decidir(decision: 'aprobar' | 'observar' | 'rechazar') {
    setEnviando(true)
    setError(null)
    try {
      await api.decidir(id, { decision, comentario, aprobar_excepcion: excepcion, coordinador: 'Coordinación Académica' })
      await cargar()
      onDecidido()
    } catch (e) {
      setError({ msg: e instanceof ErrorApi ? e.message : String(e), datos: e instanceof ErrorApi ? e.datos : undefined })
      await cargar()
    } finally {
      setEnviando(false)
    }
  }

  return (
    <div className="scroll-fino h-full overflow-y-auto">
      <div className="space-y-4 p-6">
        <div className="flex items-start gap-4">
          <div className="grid size-12 place-items-center rounded-2xl bg-gradient-to-br from-indigo-500 to-teal-500 text-base font-bold text-white">{iniciales(s.estudiante_nombre)}</div>
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-lg font-semibold text-slate-900">{s.estudiante_nombre}</h2>
              <Insignia clase={CONDICION[exp.condicion].clase}>{CONDICION[exp.condicion].etiqueta}</Insignia>
              <Insignia clase={ESTADO[s.estado].clase}>{ESTADO[s.estado].etiqueta}</Insignia>
            </div>
            <p className="text-xs text-slate-500">{s.estudiante} · ciclo {exp.ciclo_relativo} · {exp.creditos_aprobados} créditos aprobados · promedio {exp.promedio_ponderado.toFixed(2)} · <span className="font-mono">{s.id}</span> · {fechaHora(s.actualizada)}</p>
          </div>
          {s.run_id && (
            <Boton variante="secundario" tam="sm" onClick={async () => setTraza(await api.run(s.run_id!))}><Eye className="size-3.5" /> Traza del agente</Boton>
          )}
        </div>

        {s.mensaje_estudiante && (
          <div className="rounded-xl bg-sky-50 px-4 py-2.5 text-xs text-sky-900 ring-1 ring-sky-100"><b>Mensaje del estudiante:</b> {s.mensaje_estudiante}</div>
        )}
        {pide && (
          <div className="flex items-start gap-2 rounded-xl bg-violet-50 px-4 py-3 text-xs text-violet-900 ring-1 ring-violet-100">
            <ShieldAlert className="mt-0.5 size-4 shrink-0 text-violet-500" />
            <div><b>Solicita excepción al límite de créditos</b> ({s.dictamen.creditos_totales} de {s.dictamen.limite_creditos}). Justificación: «{s.dictamen.excepcion?.justificacion}»</div>
          </div>
        )}

        <Tarjeta className="p-4">
          <div className="mb-3 flex items-center justify-between">
            <p className="text-xs font-semibold text-slate-700">Dictamen del Especialista (motor de reglas)</p>
            <Pestanas valor={vista} onCambio={setVista} opciones={[{ id: 'horario', etiqueta: 'Horario' }, { id: 'reglas', etiqueta: 'Reglas R01–R10' }]} />
          </div>
          <ResumenDictamen d={s.dictamen} />
          <div className="mt-3">
            {vista === 'reglas' ? <ListaReglas d={s.dictamen} /> : <Horario secciones={s.secciones_detalle ?? []} />}
          </div>
          <div className="mt-3 overflow-hidden rounded-xl border border-slate-100">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-[10.5px] uppercase tracking-wide text-slate-500">
                <tr><th className="px-3 py-1.5">Sección</th><th>Curso</th><th>Docente</th><th className="text-right">Cr.</th><th className="pr-3 text-right">Vacantes</th></tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {s.secciones_detalle?.map((x) => (
                  <tr key={x.id}>
                    <td className="px-3 py-1.5 font-mono text-[11px] text-slate-600">{x.id}</td>
                    <td className="text-slate-700">{x.nombre}</td>
                    <td className="text-slate-500">{x.docente}</td>
                    <td className="text-right tabular-nums">{x.creditos}</td>
                    <td className={cn('pr-3 text-right tabular-nums', x.vacantes <= 2 ? 'font-semibold text-rose-600' : 'text-slate-600')}>{x.vacantes}/{x.capacidad}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Tarjeta>

        {s.revalidacion && (
          <Tarjeta className={cn('p-4', s.revalidacion.veredicto === 'NO_APTO' && 'border-rose-200')}>
            <p className="mb-2 text-xs font-semibold text-slate-700">Revalidación final al decidir (datos actuales)</p>
            <ResumenDictamen d={s.revalidacion} compacto />
            {s.revalidacion.veredicto === 'NO_APTO' && <div className="mt-2"><ListaReglas d={s.revalidacion} /></div>}
          </Tarjeta>
        )}

        {pendiente ? (
          <Tarjeta className="p-4">
            <p className="flex items-center gap-1.5 text-xs font-semibold text-slate-700"><ShieldCheck className="size-4 text-rose-500" /> Decisión de Coordinación</p>
            <p className="mt-1 text-[11px] text-slate-500">Al aprobar, el sistema revalida vacantes, cruces y créditos con los datos actuales y reserva las vacantes. Esta es la única vía para confirmar una matrícula.</p>
            <textarea value={comentario} onChange={(e) => setComentario(e.target.value)} rows={2}
              placeholder="Comentario para el estudiante (obligatorio para observar o rechazar)"
              className="mt-3 w-full resize-none rounded-xl border border-slate-200 px-3 py-2 text-xs focus:border-indigo-300 focus:outline-none focus:ring-4 focus:ring-indigo-50" />
            {pide && (
              <label className="mt-2 flex cursor-pointer items-center gap-2 text-xs text-violet-800">
                <input type="checkbox" checked={excepcion} onChange={(e) => setExcepcion(e.target.checked)} className="size-4 accent-violet-600" />
                Apruebo expresamente la excepción de créditos (Art. 11)
              </label>
            )}
            {error && (
              <div className="mt-3 flex items-start gap-2 rounded-xl bg-rose-50 px-3 py-2 text-xs text-rose-800 ring-1 ring-rose-100">
                <CircleAlert className="mt-0.5 size-4 shrink-0" /> {error.msg}
              </div>
            )}
            <div className="mt-3 flex flex-wrap justify-end gap-2">
              <Boton variante="secundario" disabled={enviando} onClick={() => decidir('rechazar')}><ThumbsDown className="size-4" /> Rechazar</Boton>
              <Boton variante="aviso" disabled={enviando} onClick={() => decidir('observar')}><MessageSquareWarning className="size-4" /> Observar</Boton>
              <Boton variante="exito" disabled={enviando} onClick={() => decidir('aprobar')}><ThumbsUp className="size-4" /> Aprobar matrícula</Boton>
            </div>
          </Tarjeta>
        ) : s.decision && (
          <Tarjeta className="p-4">
            <p className="text-xs font-semibold text-slate-700">Decisión registrada</p>
            <p className="mt-1 text-xs text-slate-600">{s.decision.coordinador} · <b>{s.decision.decision}</b>{s.decision.comentario && ` · «${s.decision.comentario}»`}</p>
            {s.constancia && <p className="mt-2 inline-block rounded-lg bg-emerald-50 px-2 py-1 font-mono text-xs text-emerald-700">Constancia {s.constancia}</p>}
          </Tarjeta>
        )}

        <Tarjeta className="p-4">
          <p className="mb-2 text-xs font-semibold text-slate-700">Auditoría</p>
          <ol className="relative space-y-2 border-l border-slate-200 pl-4">
            {s.auditoria?.map((a) => (
              <li key={a.id} className="text-xs">
                <span className="absolute -left-[5px] mt-1 size-2.5 rounded-full bg-white ring-2 ring-indigo-300" />
                <span className="font-medium text-slate-700">{a.accion.replaceAll('_', ' ')}</span>
                <span className="text-slate-400"> · {a.actor} · {fechaHora(a.ts)}</span>
              </li>
            ))}
          </ol>
        </Tarjeta>
      </div>

      {traza && (
        <div className="fixed inset-0 z-40 flex justify-end bg-slate-900/40 backdrop-blur-sm" onClick={() => setTraza(null)}>
          <div className="relative h-full w-[min(620px,95vw)]" onClick={(e) => e.stopPropagation()}>
            <button onClick={() => setTraza(null)} className="absolute right-3 top-2.5 z-10 grid size-7 cursor-pointer place-items-center rounded-lg text-slate-400 hover:bg-white/10 hover:text-white"><X className="size-4" /></button>
            <Inspector className="h-full" titulo="Traza que originó la solicitud" eventos={traza.eventos} metricas={traza.metricas} enCurso={false} modo={traza.modo} />
          </div>
        </div>
      )}
    </div>
  )
}

export default function Coordinacion({ inicial }: { inicial?: string }) {
  const { version } = useGlobal()
  const [lista, setLista] = useState<Solicitud[]>([])
  const [filtro, setFiltro] = useState<Filtro>('PENDIENTE_COORDINACION')
  const [sel, setSel] = useState<string | null>(inicial || null)

  const cargar = useCallback(() => api.solicitudes().then(setLista).catch(() => undefined), [])
  useEffect(() => { cargar() }, [cargar, version])
  useEffect(() => {
    const id = setInterval(() => { if (!document.hidden) cargar() }, 4000)
    return () => clearInterval(id)
  }, [cargar])

  const cuenta = (e: string) => lista.filter((s) => s.estado === e).length
  const visibles = lista.filter((s) => filtro === 'todas' || s.estado === filtro)
  const excepciones = lista.filter((s) => s.estado === 'PENDIENTE_COORDINACION' && s.dictamen.resultados.some((r) => r.estado === 'requiere_excepcion')).length
  useEffect(() => { if (!sel && visibles[0]) setSel(visibles[0].id) }, [visibles, sel])

  return (
    <div className="flex h-full flex-col">
      <header className="border-b border-slate-200/80 bg-white px-6 py-4">
        <h1 className="text-[15px] font-semibold text-slate-900">Coordinación Académica</h1>
        <p className="text-[11.5px] text-slate-500">Puerta humana obligatoria: ninguna matrícula se confirma sin esta aprobación.</p>
        <div className="mt-4 grid grid-cols-2 gap-3 md:grid-cols-5">
          <Metrica etiqueta="Pendientes" valor={cuenta('PENDIENTE_COORDINACION')} icono={<FileClock className="size-4" />} tono="violet" />
          <Metrica etiqueta="Con excepción" valor={excepciones} icono={<ShieldAlert className="size-4" />} tono="amber" />
          <Metrica etiqueta="Aprobadas" valor={cuenta('APROBADA')} icono={<CheckCheck className="size-4" />} tono="emerald" />
          <Metrica etiqueta="Observadas" valor={cuenta('OBSERVADA')} icono={<MessageSquareWarning className="size-4" />} tono="amber" />
          <Metrica etiqueta="Rechazadas" valor={cuenta('RECHAZADA')} icono={<ThumbsDown className="size-4" />} tono="rose" />
        </div>
      </header>
      <div className="flex min-h-0 flex-1">
        <div className="flex w-[360px] shrink-0 flex-col border-r border-slate-200/80 bg-white">
          <div className="border-b border-slate-100 px-4 py-3">
            <Pestanas valor={filtro} onCambio={(f) => { setFiltro(f); setSel(null) }} opciones={[
              { id: 'PENDIENTE_COORDINACION', etiqueta: `Pendientes (${cuenta('PENDIENTE_COORDINACION')})` },
              { id: 'APROBADA', etiqueta: 'Aprobadas' }, { id: 'OBSERVADA', etiqueta: 'Observadas' }, { id: 'todas', etiqueta: 'Todas' }]} />
          </div>
          <div className="scroll-fino min-h-0 flex-1 overflow-y-auto">
            {visibles.length === 0 ? (
              <Vacio icono={<Inbox className="size-5" />} titulo="Sin solicitudes en esta bandeja"
                texto="Cuando un estudiante envíe su propuesta validada aparecerá aquí para tu revisión." />
            ) : visibles.map((s) => {
              const v = VEREDICTO[s.dictamen.veredicto]
              const exc = s.dictamen.resultados.some((r) => r.estado === 'requiere_excepcion')
              return (
                <button key={s.id} onClick={() => setSel(s.id)}
                  className={cn('flex w-full items-start gap-3 border-b border-slate-100 px-4 py-3 text-left transition cursor-pointer', sel === s.id ? 'bg-indigo-50/70' : 'hover:bg-slate-50')}>
                  <div className="grid size-9 shrink-0 place-items-center rounded-xl bg-slate-100 text-xs font-bold text-slate-600">{iniciales(s.estudiante_nombre)}</div>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2">
                      <p className="truncate text-[13px] font-semibold text-slate-800">{s.estudiante_nombre}</p>
                      <span className="ml-auto shrink-0 text-[10px] text-slate-400">{fechaHora(s.actualizada)}</span>
                    </div>
                    <p className="font-mono text-[10.5px] text-slate-400">{s.id}</p>
                    <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
                      <Insignia clase={v.clase} punto={v.punto}>{v.etiqueta}</Insignia>
                      <span className="text-[11px] text-slate-500">{s.dictamen.creditos_totales} cr · {s.secciones.length} secc.</span>
                      {exc && <Insignia clase="bg-violet-50 text-violet-700 ring-violet-600/20">excepción</Insignia>}
                      {filtro === 'todas' && <Insignia clase={ESTADO[s.estado].clase}>{ESTADO[s.estado].etiqueta}</Insignia>}
                    </div>
                  </div>
                </button>
              )
            })}
          </div>
        </div>
        <div className="min-w-0 flex-1 bg-slate-50/50">
          {sel ? <Detalle id={sel} onDecidido={cargar} /> : (
            <Vacio icono={<ClipboardList className="size-5" />} titulo="Selecciona una solicitud" texto="Revisa el dictamen, el horario y la traza del agente antes de decidir." />
          )}
        </div>
      </div>
    </div>
  )
}
