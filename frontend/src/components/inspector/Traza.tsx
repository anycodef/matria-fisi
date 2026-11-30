import {
  AlertTriangle, ArrowRightLeft, Brain, CheckCircle2, ChevronRight, CornerDownLeft, Cpu, Flag, Gavel,
  MessageSquare, MessageSquareReply, Play, Scale, ShieldCheck, Target, Undo2, Wrench, XCircle, XOctagon,
} from 'lucide-react'
import { useEffect, useMemo, useRef, useState } from 'react'
import type { EventoTraza, TipoEvento } from '../../lib/tipos'
import { AGENTES, cn, ms } from '../../lib/util'

const ICONOS: Record<TipoEvento, any> = {
  inicio: Play, mensaje_usuario: MessageSquare, intencion: Target, razonamiento: Brain, llamada_llm: Cpu,
  herramienta: Wrench, resultado: CornerDownLeft, delegacion: ArrowRightLeft, retorno: Undo2, regla: Scale,
  dictamen: Gavel, puerta: ShieldCheck, respuesta: MessageSquareReply, aviso: AlertTriangle, error: XOctagon, fin: Flag,
}

type Item = { tipo: 'evento'; e: EventoTraza } | { tipo: 'reglas'; es: EventoTraza[] }

function agrupar(eventos: EventoTraza[]): Item[] {
  const items: Item[] = []
  for (const e of eventos) {
    const ult = items[items.length - 1]
    if (e.tipo === 'regla') {
      if (ult?.tipo === 'reglas') ult.es.push(e)
      else items.push({ tipo: 'reglas', es: [e] })
    } else items.push({ tipo: 'evento', e })
  }
  return items
}

function Json({ valor }: { valor: unknown }) {
  const texto = useMemo(() => JSON.stringify(valor, null, 2), [valor])
  return (
    <pre className="scroll-oscuro max-h-72 overflow-auto rounded-lg bg-ink-950 p-2.5 font-mono text-[10.5px] leading-relaxed text-slate-300 ring-1 ring-white/5">
      {texto}
    </pre>
  )
}

function FilaEvento({ e, sel, onSel }: { e: EventoTraza; sel: boolean; onSel: () => void }) {
  const ag = AGENTES[e.agente]
  const Icono = ICONOS[e.tipo] ?? ChevronRight
  const destacado = ['delegacion', 'retorno', 'dictamen', 'puerta', 'respuesta'].includes(e.tipo)
  const error = e.tipo === 'error'
  return (
    <div className="animate-fade-up">
      <button onClick={onSel} className={cn('group flex w-full items-start gap-2 rounded-lg px-2 py-1.5 text-left transition cursor-pointer',
        sel ? 'bg-white/6 ring-1 ring-white/10' : 'hover:bg-white/4')}>
        <span className={cn('mt-0.5 grid size-5 shrink-0 place-items-center rounded-md', ag.suave)} style={{ color: ag.color }}>
          <Icono className="size-3" />
        </span>
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-1.5">
            <span className={cn('text-[10px] font-semibold uppercase tracking-wide', ag.texto)}>{ag.nombre}</span>
            <span className={cn('truncate text-[11.5px]', destacado ? 'font-semibold text-white' : error ? 'text-rose-300' : 'text-slate-200',
              e.tipo === 'herramienta' && 'font-mono text-amber-200')}>
              {e.tipo === 'herramienta' ? `${e.titulo}()` : e.titulo}
            </span>
          </div>
          {e.detalle && (
            <p className={cn('mt-0.5 text-[11px] leading-snug text-slate-400', !sel && 'line-clamp-2', e.tipo === 'razonamiento' && 'italic')}>{e.detalle}</p>
          )}
        </div>
        <div className="flex shrink-0 flex-col items-end gap-0.5">
          <span className="font-mono text-[9.5px] text-slate-500 tabular-nums">+{ms(e.t_ms)}</span>
          {e.duracion_ms != null && <span className="rounded bg-white/5 px-1 font-mono text-[9px] text-slate-400">{ms(e.duracion_ms)}</span>}
        </div>
      </button>
      {sel && e.datos != null && <div className="mb-2 ml-9 mr-1 mt-1"><Json valor={e.datos} /></div>}
    </div>
  )
}

function GrupoReglas({ es }: { es: EventoTraza[] }) {
  const [abierto, setAbierto] = useState(false)
  const fallan = es.filter((e) => e.estado !== 'cumple').length
  return (
    <div className="animate-fade-up rounded-lg bg-amber-400/5 px-2 py-1.5 ring-1 ring-amber-300/10">
      <button className="flex w-full items-center gap-2 cursor-pointer" onClick={() => setAbierto(!abierto)}>
        <span className="grid size-5 place-items-center rounded-md bg-amber-500/15 text-amber-300"><Scale className="size-3" /></span>
        <span className="text-[10px] font-semibold uppercase tracking-wide text-amber-300">Motor de reglas</span>
        <span className="text-[11px] text-slate-300">{es.length} reglas · {fallan ? `${fallan} con incidencias` : 'todas cumplen'}</span>
        <ChevronRight className={cn('ml-auto size-3.5 text-slate-500 transition', abierto && 'rotate-90')} />
      </button>
      <div className="mt-1.5 flex flex-wrap gap-1 pl-7">
        {es.map((e) => {
          const ok = e.estado === 'cumple'
          const no = e.estado === 'no_cumple'
          return (
            <span key={e.id} title={`${e.titulo}\n${e.detalle}`}
              className={cn('inline-flex items-center gap-0.5 rounded px-1.5 py-0.5 font-mono text-[9.5px] ring-1',
                ok ? 'bg-emerald-400/10 text-emerald-300 ring-emerald-300/15' : no ? 'bg-rose-400/10 text-rose-300 ring-rose-300/20' : 'bg-violet-400/10 text-violet-300 ring-violet-300/20')}>
              {ok ? <CheckCircle2 className="size-2.5" /> : no ? <XCircle className="size-2.5" /> : <AlertTriangle className="size-2.5" />}
              {e.titulo.split(' · ')[0]}
            </span>
          )
        })}
      </div>
      {abierto && (
        <ul className="mt-2 space-y-1 pl-7">
          {es.map((e) => (
            <li key={e.id} className="text-[11px] leading-snug text-slate-400"><span className="text-slate-200">{e.titulo}</span> — {e.detalle}</li>
          ))}
        </ul>
      )}
    </div>
  )
}

export function Traza({ eventos, enCurso }: { eventos: EventoTraza[]; enCurso: boolean }) {
  const [sel, setSel] = useState<number | null>(null)
  const fin = useRef<HTMLDivElement>(null)
  const items = useMemo(() => agrupar(eventos), [eventos])
  useEffect(() => {
    if (enCurso) fin.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [eventos.length, enCurso])

  return (
    <div className="space-y-0.5">
      {items.map((it, i) => {
        const nivel = it.tipo === 'evento' ? it.e.nivel : it.es[0].nivel
        return (
          <div key={i} className="relative" style={{ paddingLeft: nivel * 14 }}>
            {nivel > 0 && <span className="absolute bottom-0 top-0 w-px bg-gradient-to-b from-teal-400/40 to-teal-400/10" style={{ left: nivel * 14 - 7 }} />}
            {it.tipo === 'evento'
              ? <FilaEvento e={it.e} sel={sel === it.e.id} onSel={() => setSel(sel === it.e.id ? null : it.e.id)} />
              : <GrupoReglas es={it.es} />}
          </div>
        )
      })}
      {enCurso && (
        <div className="flex items-center gap-2 px-2 py-2 text-[11px] text-slate-400">
          <span className="relative flex size-2"><span className="absolute inline-flex size-full animate-ping rounded-full bg-indigo-400 opacity-75" /><span className="relative inline-flex size-2 rounded-full bg-indigo-400" /></span>
          procesando…
        </div>
      )}
      <div ref={fin} />
    </div>
  )
}
