import { Activity, Coins, Cpu, Gauge, Scale, Timer, Wrench } from 'lucide-react'
import { useEffect, useState } from 'react'
import type { EventoTraza, Metricas } from '../../lib/tipos'
import { cn, ms } from '../../lib/util'
import { Pestanas } from '../ui'
import { FlujoAgentes } from './FlujoAgentes'
import { Traza } from './Traza'

function useCronometro(activo: boolean) {
  const [t, setT] = useState(0)
  useEffect(() => {
    if (!activo) return
    const t0 = performance.now()
    setT(0)
    const id = setInterval(() => setT(performance.now() - t0), 100)
    return () => clearInterval(id)
  }, [activo])
  return Math.round(t)
}

export function Inspector({ eventos, metricas, enCurso, modo, className, titulo = 'Inspector de agentes' }:
  { eventos: EventoTraza[]; metricas?: Metricas | null; enCurso: boolean; modo?: string; className?: string; titulo?: string }) {
  const [vista, setVista] = useState<'ambos' | 'flujo' | 'traza'>('ambos')
  const crono = useCronometro(enCurso)
  const herramientas = eventos.filter((e) => e.tipo === 'herramienta').length
  const reglas = eventos.filter((e) => e.tipo === 'regla').length
  const llm = eventos.filter((e) => e.tipo === 'llamada_llm').length
  const tokens = metricas ? metricas.tokens_entrada + metricas.tokens_salida : eventos
    .filter((e) => e.tipo === 'llamada_llm').reduce((s, e) => s + (e.datos?.tokens_entrada ?? 0) + (e.datos?.tokens_salida ?? 0), 0)

  const kpis = [
    { icono: Timer, etiqueta: 'Duración', valor: enCurso ? ms(crono) : ms(metricas?.duracion_ms ?? eventos.at(-1)?.t_ms ?? 0) },
    { icono: Cpu, etiqueta: 'LLM', valor: modo === 'claude' ? llm : '—' },
    { icono: Wrench, etiqueta: 'Herram.', valor: herramientas },
    { icono: Scale, etiqueta: 'Reglas', valor: reglas },
    { icono: Gauge, etiqueta: 'Tokens', valor: modo === 'claude' ? tokens.toLocaleString('es-PE') : '—' },
    { icono: Coins, etiqueta: 'Costo', valor: modo === 'claude' && metricas ? `$${metricas.costo_usd.toFixed(4)}` : '—' },
  ]

  return (
    <section className={cn('flex min-h-0 flex-col overflow-hidden bg-ink-900 text-slate-200', className)}>
      <header className="flex items-center gap-2 border-b border-white/5 px-4 py-3">
        <Activity className="size-4 text-indigo-300" />
        <h2 className="text-sm font-semibold text-white">{titulo}</h2>
        {enCurso ? (
          <span className="inline-flex items-center gap-1.5 rounded-full bg-rose-500/15 px-2 py-0.5 text-[10px] font-semibold text-rose-300 ring-1 ring-rose-400/20">
            <span className="size-1.5 animate-pulse rounded-full bg-rose-400" /> EN VIVO
          </span>
        ) : eventos.length > 0 && <span className="rounded-full bg-white/5 px-2 py-0.5 font-mono text-[10px] text-slate-400">{eventos[0]?.run_id}</span>}
        <div className="ml-auto">
          <Pestanas oscuro valor={vista} onCambio={setVista} opciones={[
            { id: 'ambos', etiqueta: 'Todo' }, { id: 'flujo', etiqueta: 'Flujo' }, { id: 'traza', etiqueta: 'Traza' }]} />
        </div>
      </header>
      <div className="grid grid-cols-6 border-b border-white/5 bg-ink-850/60">
        {kpis.map((k) => (
          <div key={k.etiqueta} className="border-r border-white/5 px-2 py-2 last:border-r-0">
            <p className="flex items-center gap-1 text-[9.5px] uppercase tracking-wide text-slate-500"><k.icono className="size-3" />{k.etiqueta}</p>
            <p className="mt-0.5 font-mono text-[12px] font-medium text-slate-100 tabular-nums">{k.valor}</p>
          </div>
        ))}
      </div>
      {eventos.length === 0 ? (
        <div className="flex min-h-0 flex-1 flex-col items-center justify-center gap-3 px-8 text-center">
          <div className="w-full max-w-sm opacity-70"><FlujoAgentes eventos={[]} enCurso={false} modo={modo} /></div>
          <p className="text-xs text-slate-400">Envía un mensaje y observa cómo el <b className="text-indigo-300">Orquestador</b> entiende la consulta,
            delega en el <b className="text-teal-300">Especialista</b>, este usa las <b className="text-amber-300">herramientas deterministas</b> y
            toda matrícula espera a <b className="text-rose-300">Coordinación</b>.</p>
        </div>
      ) : (
        <>
          {vista !== 'traza' && (
            <div className={cn('shrink-0 border-b border-white/5 px-3 py-3', vista === 'flujo' && 'flex flex-1 items-center')}>
              <div className={cn('mx-auto w-full', vista === 'ambos' && 'max-w-[420px]')}>
                <FlujoAgentes eventos={eventos} enCurso={enCurso} modo={modo} />
              </div>
            </div>
          )}
          {vista !== 'flujo' && (
            <div className="scroll-oscuro min-h-0 flex-1 overflow-y-auto px-2 py-2">
              <Traza eventos={eventos} enCurso={enCurso} />
            </div>
          )}
        </>
      )}
    </section>
  )
}
