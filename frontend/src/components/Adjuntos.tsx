import { BookOpenText, CalendarRange, CheckCircle2, Clock3, GraduationCap, Hourglass, Layers, ListChecks, Lock, Send, Sparkles } from 'lucide-react'
import { useState } from 'react'
import type { Adjunto } from '../lib/tipos'
import { ESTADO, cn, colorCurso } from '../lib/util'
import { ListaReglas, ResumenDictamen } from './Dictamen'
import { Horario } from './Horario'
import { Boton, Insignia, Pestanas } from './ui'

function Marco({ icono, titulo, extra, children, tenue }:
  { icono: React.ReactNode; titulo: React.ReactNode; extra?: React.ReactNode; children: React.ReactNode; tenue?: boolean }) {
  return (
    <div className={cn('animate-fade-up overflow-hidden rounded-xl border bg-white', tenue ? 'border-slate-200/70 opacity-60' : 'border-slate-200')}>
      <div className="flex items-center gap-2 border-b border-slate-100 bg-slate-50/60 px-3 py-2">
        <span className="text-slate-400">{icono}</span>
        <p className="flex-1 truncate text-xs font-semibold text-slate-700">{titulo}</p>
        {extra}
      </div>
      <div className="p-3">{children}</div>
    </div>
  )
}

function TarjetaDictamen({ a, onEnviar, estadoActual }:
  { a: Extract<Adjunto, { tipo: 'dictamen' }>; onEnviar?: (id: string) => Promise<void>; estadoActual?: string }) {
  const [vista, setVista] = useState<'reglas' | 'horario'>(a.dictamen.veredicto === 'NO_APTO' ? 'reglas' : 'horario')
  const [enviando, setEnviando] = useState(false)
  const conflictos = a.dictamen.resultados.find((r) => r.regla === 'R06' && r.estado === 'no_cumple')?.cursos ?? []
  const estado = estadoActual ?? a.estado
  const puedeEnviar = a.vigente && estado === 'BORRADOR' && a.dictamen.veredicto !== 'NO_APTO' && onEnviar
  return (
    <Marco
      tenue={!a.vigente}
      icono={<ListChecks className="size-3.5" />}
      titulo={<>Dictamen del Especialista · <span className="font-mono">{a.propuesta_id}</span>{!a.vigente && ' (reemplazado)'}</>}
      extra={<Pestanas valor={vista} onCambio={setVista} opciones={[{ id: 'horario', etiqueta: 'Horario' }, { id: 'reglas', etiqueta: 'Reglas' }]} />}
    >
      <ResumenDictamen d={a.dictamen} />
      <div className="mt-3">
        {vista === 'reglas' ? <ListaReglas d={a.dictamen} /> : (
          a.secciones.length ? <Horario secciones={a.secciones} conflictos={conflictos} /> :
            <p className="text-xs text-slate-500">La propuesta no tiene secciones válidas para mostrar.</p>
        )}
      </div>
      {a.secciones.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-1.5">
          {a.secciones.map((s) => (
            <span key={s.id} className="inline-flex items-center gap-1.5 rounded-md bg-slate-50 px-2 py-1 text-[11px] ring-1 ring-slate-200/70">
              <span className="size-2 rounded-full" style={{ background: colorCurso(s.curso) }} />
              <span className="font-mono font-medium text-slate-700">{s.id}</span>
              <span className="text-slate-500">{s.nombre}</span>
              <span className="text-slate-400">· {s.creditos} cr</span>
            </span>
          ))}
        </div>
      )}
      {a.vigente && (
        <div className="mt-3 flex items-center justify-between gap-3 rounded-lg bg-gradient-to-r from-indigo-50 to-violet-50 px-3 py-2.5 ring-1 ring-indigo-100">
          <div className="flex items-center gap-2 text-[11px] text-indigo-900">
            <Lock className="size-3.5 shrink-0 text-indigo-500" />
            {estado === 'BORRADOR'
              ? 'Borrador: la matrícula solo se confirma con la aprobación de Coordinación.'
              : <>Estado: <Insignia clase={ESTADO[estado as keyof typeof ESTADO]?.clase}>{ESTADO[estado as keyof typeof ESTADO]?.etiqueta ?? estado}</Insignia></>}
          </div>
          {puedeEnviar && (
            <Boton tam="sm" className="shrink-0 whitespace-nowrap" disabled={enviando} onClick={async () => { setEnviando(true); try { await onEnviar(a.propuesta_id) } finally { setEnviando(false) } }}>
              <Send className="size-3.5" /> Enviar a Coordinación
            </Boton>
          )}
        </div>
      )}
    </Marco>
  )
}

function TarjetaCombinaciones({ a }: { a: Extract<Adjunto, { tipo: 'combinaciones' }> }) {
  const [i, setI] = useState(0)
  const c = a.combinaciones[i]
  if (!c) return null
  return (
    <Marco icono={<Layers className="size-3.5" />}
      titulo={`Optimizador de horario · ${a.total_encontradas} combinación(es) sin cruces${a.completa ? '' : ' (parcial)'}`}
      extra={a.combinaciones.length > 1 && (
        <Pestanas valor={String(i)} onCambio={(v) => setI(Number(v))}
          opciones={a.combinaciones.map((_, k) => ({ id: String(k), etiqueta: `#${k + 1}` }))} />
      )}>
      <div className="mb-2 flex flex-wrap gap-3 text-[11px] text-slate-500">
        <span><b className="text-slate-700">{c.creditos}</b> créditos</span>
        <span><b className="text-slate-700">{c.dias_con_clase.length}</b> días</span>
        <span><b className="text-slate-700">{c.horas_muertas}</b> h muertas</span>
        <span>puntaje <b className="text-slate-700">{c.puntaje}</b></span>
        {a.turno !== 'indiferente' && <span>turno: <b className="text-slate-700">{a.turno}</b></span>}
      </div>
      <Horario secciones={c.detalle} compacto />
      {a.diagnostico?.descartar_sugerido?.length > 0 && (
        <p className="mt-2 text-[11px] text-amber-700">Sin horario viable para: {a.diagnostico.descartar_sugerido.join(', ')}</p>
      )}
    </Marco>
  )
}

function TarjetaHabilitados({ a }: { a: Extract<Adjunto, { tipo: 'habilitados' }> }) {
  const [todos, setTodos] = useState(false)
  const filas = todos ? a.cursos : a.cursos.slice(0, 6)
  const etiqueta = { obligatoria: 'bg-rose-50 text-rose-700 ring-rose-600/20', plan: 'bg-indigo-50 text-indigo-700 ring-indigo-600/20', adelanto: 'bg-slate-100 text-slate-600 ring-slate-500/20' }
  return (
    <Marco icono={<GraduationCap className="size-3.5" />} titulo={`Cursos pendientes ofertados · límite ${a.limite_creditos} créditos`}
      extra={a.cursos.length > 6 && <button className="text-[11px] font-medium text-indigo-600 cursor-pointer" onClick={() => setTodos(!todos)}>{todos ? 'Ver menos' : `Ver ${a.cursos.length}`}</button>}>
      <ul className="divide-y divide-slate-100">
        {filas.map((c) => (
          <li key={c.codigo} className="flex items-center gap-2 py-1.5 text-xs">
            {c.habilitado ? <CheckCircle2 className="size-3.5 text-emerald-500" /> : <Lock className="size-3.5 text-slate-300" />}
            <span className="w-12 font-mono text-[11px] text-slate-500">{c.codigo}</span>
            <span className={cn('flex-1 truncate', c.habilitado ? 'text-slate-700' : 'text-slate-400')} title={c.motivo}>{c.nombre}</span>
            <Insignia clase={etiqueta[c.prioridad]}>{c.prioridad}</Insignia>
            <span className="w-10 text-right tabular-nums text-slate-500">{c.creditos} cr</span>
          </li>
        ))}
      </ul>
    </Marco>
  )
}

export function Adjuntos({ adjuntos, onEnviar, estados }:
  { adjuntos: Adjunto[]; onEnviar?: (id: string) => Promise<void>; estados?: Record<string, string> }) {
  // Se muestra primero lo más relevante: dictamen vigente, solicitud, estado, reglamento.
  const orden = ['dictamen', 'solicitud', 'estado', 'reglamento', 'combinaciones', 'habilitados']
  const lista = [...adjuntos].sort((x, y) => orden.indexOf(x.tipo) - orden.indexOf(y.tipo))
  const [extra, setExtra] = useState(false)
  const principales = lista.filter((a) => a.tipo !== 'combinaciones' && a.tipo !== 'habilitados' && !(a.tipo === 'dictamen' && !a.vigente))
  const secundarios = lista.filter((a) => !principales.includes(a))
  return (
    <div className="mt-2 space-y-2">
      {principales.map((a, i) => <Uno key={i} a={a} onEnviar={onEnviar} estados={estados} />)}
      {secundarios.length > 0 && (
        <>
          <button onClick={() => setExtra(!extra)} className="flex items-center gap-1.5 text-[11px] font-medium text-slate-500 hover:text-indigo-600 cursor-pointer">
            <Sparkles className="size-3" /> {extra ? 'Ocultar' : 'Ver'} trabajo intermedio del especialista ({secundarios.length})
          </button>
          {extra && secundarios.map((a, i) => <Uno key={`s${i}`} a={a} onEnviar={onEnviar} estados={estados} />)}
        </>
      )}
    </div>
  )
}

function Uno({ a, onEnviar, estados }: { a: Adjunto; onEnviar?: (id: string) => Promise<void>; estados?: Record<string, string> }) {
  switch (a.tipo) {
    case 'dictamen':
      return <TarjetaDictamen a={a} onEnviar={onEnviar} estadoActual={estados?.[a.propuesta_id]} />
    case 'combinaciones':
      return <TarjetaCombinaciones a={a} />
    case 'habilitados':
      return <TarjetaHabilitados a={a} />
    case 'reglamento':
      return (
        <Marco icono={<BookOpenText className="size-3.5" />} titulo="Reglamento citado">
          <div className="space-y-2">
            {a.articulos.slice(0, 2).map((art) => (
              <blockquote key={art.articulo} className="border-l-2 border-indigo-300 pl-3 text-xs text-slate-600">
                <p className="font-semibold text-slate-800">{art.articulo} — {art.titulo}</p>
                <p className="mt-0.5 leading-relaxed">{art.texto}</p>
              </blockquote>
            ))}
          </div>
        </Marco>
      )
    case 'solicitud': {
      const estado = (estados?.[a.id] ?? a.estado) as keyof typeof ESTADO
      return (
        <Marco icono={<Hourglass className="size-3.5" />} titulo={<>Solicitud <span className="font-mono">{a.id}</span></>}
          extra={<Insignia clase={ESTADO[estado].clase}>{ESTADO[estado].etiqueta}</Insignia>}>
          <PasosPuerta estado={estado} />
        </Marco>
      )
    }
    case 'estado':
      return (
        <Marco icono={<CalendarRange className="size-3.5" />} titulo="Estado de matrícula">
          <ul className="space-y-1 text-xs">
            {a.ultimas.length === 0 && <li className="text-slate-500">Sin solicitudes registradas.</li>}
            {a.ultimas.map((s: any) => (
              <li key={s.id} className="flex items-center gap-2">
                <span className="font-mono text-[11px] text-slate-500">{s.id}</span>
                <Insignia clase={ESTADO[s.estado as keyof typeof ESTADO].clase}>{ESTADO[s.estado as keyof typeof ESTADO].etiqueta}</Insignia>
                <span className="text-slate-500">{s.creditos} cr</span>
                {s.constancia && <span className="font-mono text-[11px] text-emerald-600">{s.constancia}</span>}
              </li>
            ))}
          </ul>
        </Marco>
      )
  }
}

export function PasosPuerta({ estado }: { estado: string }) {
  const pasos = [
    { id: 'val', etiqueta: 'Validada', icono: ListChecks },
    { id: 'env', etiqueta: 'Enviada', icono: Send },
    { id: 'coo', etiqueta: 'Revisión', icono: Clock3 },
    { id: 'ok', etiqueta: 'Confirmada', icono: CheckCircle2 },
  ]
  const nivel = { BORRADOR: 1, PENDIENTE_COORDINACION: 2, OBSERVADA: 3, RECHAZADA: 3, APROBADA: 4, ANULADA: 0 }[estado] ?? 0
  return (
    <ol className="grid grid-cols-4 gap-1">
      {pasos.map((p, i) => {
        const hecho = i < nivel
        const actual = i === nivel && estado === 'PENDIENTE_COORDINACION'
        const fallo = i === 3 && (estado === 'RECHAZADA' || estado === 'OBSERVADA')
        const Icono = p.icono
        return (
          <li key={p.id} className="flex flex-col items-center gap-1 text-center">
            <div className={cn('grid size-7 place-items-center rounded-full ring-2 transition',
              fallo ? 'bg-rose-50 text-rose-500 ring-rose-200' : hecho ? 'bg-emerald-500 text-white ring-emerald-200' : actual ? 'bg-violet-50 text-violet-600 ring-violet-300 animate-pulse-soft' : 'bg-slate-50 text-slate-300 ring-slate-100')}>
              <Icono className="size-3.5" />
            </div>
            <span className={cn('text-[10px] leading-tight', hecho || actual ? 'text-slate-700' : 'text-slate-400')}>{fallo ? (estado === 'RECHAZADA' ? 'Rechazada' : 'Observada') : p.etiqueta}</span>
          </li>
        )
      })}
    </ol>
  )
}
