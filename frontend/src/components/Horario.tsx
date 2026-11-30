import type { SeccionDetalle } from '../lib/tipos'
import { DIAS, DIA_LARGO, cn, colorCurso } from '../lib/util'

const aMin = (t: string) => {
  const [h, m] = t.split(':').map(Number)
  return h * 60 + m
}

/** Grilla semanal (lunes-sábado). Marca en rojo los bloques que se superponen. */
export function Horario({ secciones, compacto = false, conflictos = [] }:
  { secciones: SeccionDetalle[]; compacto?: boolean; conflictos?: string[] }) {
  const bloques = secciones.flatMap((s) => s.bloques.map((b) => ({ ...b, s })))
  if (!bloques.length) return null
  const inicio = Math.min(8 * 60, ...bloques.map((b) => aMin(b.inicio)))
  const fin = Math.max(18 * 60, ...bloques.map((b) => aMin(b.fin)))
  const horas = Array.from({ length: (fin - inicio) / 60 }, (_, i) => inicio / 60 + i)
  const alto = compacto ? 11 : 16
  const dias = DIAS.filter((d) => d !== 'SA' || bloques.some((b) => b.dia === 'SA'))

  const solapa = (a: typeof bloques[number]) =>
    bloques.some((b) => b !== a && b.dia === a.dia && b.s.id !== a.s.id &&
      Math.min(aMin(a.fin), aMin(b.fin)) - Math.max(aMin(a.inicio), aMin(b.inicio)) > 0)

  return (
    <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
      <div className="grid" style={{ gridTemplateColumns: `34px repeat(${dias.length}, minmax(0, 1fr))` }}>
        <div className="border-b border-slate-100 bg-slate-50/70" />
        {dias.map((d) => (
          <div key={d} className="border-b border-l border-slate-100 bg-slate-50/70 py-1 text-center text-[10px] font-semibold uppercase tracking-wide text-slate-500">
            {compacto ? d : DIA_LARGO[d].slice(0, 3)}
          </div>
        ))}
        <div className="relative">
          {horas.map((h) => (
            <div key={h} style={{ height: alto * 2 }} className="pr-1 text-right text-[9px] leading-none text-slate-400 tabular-nums">
              <span className="relative -top-1">{String(h).padStart(2, '0')}</span>
            </div>
          ))}
        </div>
        {dias.map((d) => (
          <div key={d} className="relative border-l border-slate-100" style={{ height: horas.length * alto * 2 }}>
            {horas.map((h, i) => (
              <div key={h} className={cn('absolute inset-x-0 border-t', i % 2 ? 'border-slate-100' : 'border-slate-100/60')} style={{ top: i * alto * 2 }} />
            ))}
            {bloques.filter((b) => b.dia === d).map((b, i) => {
              const top = ((aMin(b.inicio) - inicio) / 30) * alto
              const h = ((aMin(b.fin) - aMin(b.inicio)) / 30) * alto
              const choque = solapa(b) || conflictos.includes(b.s.id)
              const color = colorCurso(b.s.curso)
              return (
                <div
                  key={i}
                  title={`${b.s.id} · ${b.s.nombre}\n${b.inicio}-${b.fin} · ${b.tipo} · ${b.aula}\n${b.s.docente}`}
                  className={cn('absolute inset-x-0.5 overflow-hidden rounded-md px-1 py-0.5 text-[9px] leading-tight shadow-sm', choque && 'ring-2 ring-rose-500 animate-pulse-soft')}
                  style={{ top, height: h - 2, background: choque ? '#fff1f2' : `${color}14`, borderLeft: `3px solid ${choque ? '#e11d48' : color}` }}
                >
                  <p className="truncate font-semibold" style={{ color: choque ? '#be123c' : color }}>{b.s.id}</p>
                  {!compacto && h > 26 && <p className="truncate text-slate-500">{b.s.nombre}</p>}
                  {!compacto && h > 40 && <p className="truncate text-slate-400">{b.tipo} · {b.aula}</p>}
                </div>
              )
            })}
          </div>
        ))}
      </div>
    </div>
  )
}
