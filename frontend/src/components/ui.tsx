import type { ButtonHTMLAttributes, ReactNode } from 'react'
import { cn } from '../lib/util'

export function Insignia({ children, clase, punto }: { children: ReactNode; clase?: string; punto?: string }) {
  return (
    <span className={cn('inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-[11px] font-medium ring-1 ring-inset whitespace-nowrap', clase ?? 'bg-slate-100 text-slate-700 ring-slate-500/20')}>
      {punto && <span className={cn('size-1.5 rounded-full', punto)} />}
      {children}
    </span>
  )
}

type Variante = 'primario' | 'secundario' | 'fantasma' | 'peligro' | 'exito' | 'aviso'
const VARIANTES: Record<Variante, string> = {
  primario: 'bg-indigo-600 text-white shadow-sm shadow-indigo-600/20 hover:bg-indigo-500 focus-visible:outline-indigo-600',
  secundario: 'bg-white text-slate-700 ring-1 ring-inset ring-slate-200 hover:bg-slate-50',
  fantasma: 'text-slate-600 hover:bg-slate-100',
  peligro: 'bg-rose-600 text-white hover:bg-rose-500 shadow-sm shadow-rose-600/20',
  exito: 'bg-emerald-600 text-white hover:bg-emerald-500 shadow-sm shadow-emerald-600/20',
  aviso: 'bg-amber-500 text-white hover:bg-amber-400 shadow-sm shadow-amber-500/20',
}

export function Boton({ variante = 'primario', className, children, tam = 'md', ...p }:
  ButtonHTMLAttributes<HTMLButtonElement> & { variante?: Variante; tam?: 'sm' | 'md' }) {
  return (
    <button
      {...p}
      className={cn(
        'inline-flex items-center justify-center gap-1.5 rounded-lg font-medium transition focus-visible:outline-2 focus-visible:outline-offset-2 disabled:opacity-50 disabled:pointer-events-none cursor-pointer',
        tam === 'sm' ? 'px-2.5 py-1.5 text-xs' : 'px-3.5 py-2 text-sm',
        VARIANTES[variante], className,
      )}
    >
      {children}
    </button>
  )
}

export function Tarjeta({ children, className }: { children: ReactNode; className?: string }) {
  return <div className={cn('rounded-2xl border border-slate-200/80 bg-white shadow-[0_1px_2px_rgba(15,23,42,0.04)]', className)}>{children}</div>
}

export function Metrica({ etiqueta, valor, sub, icono, tono = 'slate' }:
  { etiqueta: string; valor: ReactNode; sub?: ReactNode; icono?: ReactNode; tono?: string }) {
  const tonos: Record<string, string> = {
    slate: 'bg-slate-100 text-slate-600', indigo: 'bg-indigo-50 text-indigo-600', emerald: 'bg-emerald-50 text-emerald-600',
    amber: 'bg-amber-50 text-amber-600', rose: 'bg-rose-50 text-rose-600', violet: 'bg-violet-50 text-violet-600', teal: 'bg-teal-50 text-teal-600',
  }
  return (
    <Tarjeta className="p-4">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-xs font-medium text-slate-500">{etiqueta}</p>
          <p className="mt-1 text-2xl font-semibold tracking-tight text-slate-900 tabular-nums">{valor}</p>
          {sub && <p className="mt-0.5 text-xs text-slate-500">{sub}</p>}
        </div>
        {icono && <div className={cn('grid size-9 place-items-center rounded-xl', tonos[tono])}>{icono}</div>}
      </div>
    </Tarjeta>
  )
}

export function Vacio({ icono, titulo, texto, children }: { icono: ReactNode; titulo: string; texto?: string; children?: ReactNode }) {
  return (
    <div className="flex flex-col items-center justify-center gap-2 px-6 py-12 text-center">
      <div className="grid size-12 place-items-center rounded-2xl bg-slate-100 text-slate-400">{icono}</div>
      <p className="text-sm font-semibold text-slate-700">{titulo}</p>
      {texto && <p className="max-w-sm text-xs text-slate-500">{texto}</p>}
      {children}
    </div>
  )
}

export function Pestanas<T extends string>({ valor, opciones, onCambio, oscuro }:
  { valor: T; opciones: { id: T; etiqueta: ReactNode }[]; onCambio: (v: T) => void; oscuro?: boolean }) {
  return (
    <div className={cn('inline-flex rounded-lg p-0.5', oscuro ? 'bg-ink-800 ring-1 ring-white/5' : 'bg-slate-100')}>
      {opciones.map((o) => (
        <button
          key={o.id}
          onClick={() => onCambio(o.id)}
          className={cn(
            'rounded-md px-2.5 py-1 text-xs font-medium transition cursor-pointer',
            valor === o.id
              ? oscuro ? 'bg-ink-600 text-white shadow' : 'bg-white text-slate-900 shadow-sm'
              : oscuro ? 'text-slate-400 hover:text-slate-200' : 'text-slate-500 hover:text-slate-800',
          )}
        >
          {o.etiqueta}
        </button>
      ))}
    </div>
  )
}

export function BarraProgreso({ valor, max, clase = 'bg-indigo-500', alto = 'h-1.5' }:
  { valor: number; max: number; clase?: string; alto?: string }) {
  const pct = Math.max(0, Math.min(100, (valor / Math.max(1, max)) * 100))
  return (
    <div className={cn('w-full overflow-hidden rounded-full bg-slate-100', alto)}>
      <div className={cn('h-full rounded-full transition-all duration-700', clase)} style={{ width: `${pct}%` }} />
    </div>
  )
}

/** Markdown mínimo y seguro: **negrita**, *cursiva*, `código` y saltos de línea. */
export function Texto({ children }: { children: string }) {
  const partes = children.split(/(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`|\n)/g)
  return (
    <>
      {partes.map((p, i) => {
        if (p === '\n') return <br key={i} />
        if (p.startsWith('**') && p.endsWith('**')) return <strong key={i} className="font-semibold text-slate-900">{p.slice(2, -2)}</strong>
        if (p.startsWith('*') && p.endsWith('*') && p.length > 2) return <em key={i}>{p.slice(1, -1)}</em>
        if (p.startsWith('`') && p.endsWith('`')) return <code key={i} className="rounded bg-slate-100 px-1 font-mono text-[0.85em]">{p.slice(1, -1)}</code>
        return <span key={i}>{p}</span>
      })}
    </>
  )
}

export function Cargando({ className }: { className?: string }) {
  return <div className={cn('shimmer rounded-lg', className)} />
}
