import { AlertTriangle, CheckCircle2, ChevronDown, CircleSlash, ShieldAlert, XCircle } from 'lucide-react'
import { useState } from 'react'
import type { Dictamen, ResultadoRegla } from '../lib/tipos'
import { VEREDICTO, cn } from '../lib/util'
import { BarraProgreso, Insignia } from './ui'

const ICONO_REGLA = {
  cumple: { icono: CheckCircle2, clase: 'text-emerald-500' },
  no_cumple: { icono: XCircle, clase: 'text-rose-500' },
  advertencia: { icono: AlertTriangle, clase: 'text-amber-500' },
  requiere_excepcion: { icono: ShieldAlert, clase: 'text-violet-500' },
} as const

export function FilaRegla({ r, abierta }: { r: ResultadoRegla; abierta?: boolean }) {
  const [ver, setVer] = useState(abierta ?? r.estado !== 'cumple')
  const { icono: Icono, clase } = ICONO_REGLA[r.estado]
  return (
    <li className="group">
      <button onClick={() => setVer(!ver)} className="flex w-full items-center gap-2 py-1.5 text-left cursor-pointer">
        <Icono className={cn('size-4 shrink-0', clase)} />
        <span className="font-mono text-[10px] text-slate-400">{r.regla}</span>
        <span className={cn('flex-1 truncate text-xs', r.estado === 'cumple' ? 'text-slate-600' : 'font-medium text-slate-800')}>{r.nombre}</span>
        <span className="text-[10px] text-slate-400">{r.articulo}</span>
        <ChevronDown className={cn('size-3.5 text-slate-300 transition', ver && 'rotate-180')} />
      </button>
      {ver && <p className="mb-1.5 ml-6 rounded-lg bg-slate-50 px-2.5 py-1.5 text-[11px] leading-relaxed text-slate-600">{r.detalle}</p>}
    </li>
  )
}

export function ResumenDictamen({ d, compacto }: { d: Dictamen; compacto?: boolean }) {
  const v = VEREDICTO[d.veredicto]
  const cumplidas = d.resultados.filter((r) => r.estado === 'cumple').length
  const Icono = d.veredicto === 'APTO' ? CheckCircle2 : d.veredicto === 'NO_APTO' ? CircleSlash : AlertTriangle
  const color = d.veredicto === 'APTO' ? 'text-emerald-600 bg-emerald-50' : d.veredicto === 'NO_APTO' ? 'text-rose-600 bg-rose-50' : 'text-amber-600 bg-amber-50'
  const excede = d.creditos_totales > d.limite_creditos
  return (
    <div className={cn('flex items-center gap-3', compacto && 'gap-2')}>
      <div className={cn('grid size-10 shrink-0 place-items-center rounded-xl', color)}><Icono className="size-5" /></div>
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <Insignia clase={v.clase} punto={v.punto}>{v.etiqueta}</Insignia>
          <span className="text-[11px] text-slate-500">{cumplidas}/{d.resultados.length} reglas cumplidas · {d.horas_semanales} h/sem</span>
        </div>
        <div className="mt-1.5 flex items-center gap-2">
          <BarraProgreso valor={d.creditos_totales} max={d.limite_creditos} clase={excede ? 'bg-violet-500' : 'bg-indigo-500'} />
          <span className="shrink-0 text-[11px] font-medium tabular-nums text-slate-600">{d.creditos_totales}/{d.limite_creditos} cr.</span>
        </div>
      </div>
    </div>
  )
}

export function ListaReglas({ d }: { d: Dictamen }) {
  return (
    <ul className="divide-y divide-slate-100">
      {d.resultados.map((r) => <FilaRegla key={r.regla} r={r} />)}
    </ul>
  )
}
