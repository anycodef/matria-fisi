import { Bot, Cpu, GraduationCap, ShieldCheck, UserRound, Wrench } from 'lucide-react'
import { useEffect, useMemo, useRef, useState } from 'react'
import type { EventoTraza } from '../../lib/tipos'
import { cn } from '../../lib/util'

type Nodo = 'est' | 'orq' | 'esp' | 'her' | 'coo'

const W = 700
const H = 470
const NODOS: Record<Nodo, { x: number; y: number; titulo: string; sub: string; color: string; icono: any }> = {
  est: { x: 90, y: 120, titulo: 'Estudiante', sub: 'Chat', color: '#38bdf8', icono: UserRound },
  orq: { x: 290, y: 120, titulo: 'Orquestador', sub: 'Entiende y delega', color: '#818cf8', icono: Bot },
  esp: { x: 560, y: 120, titulo: 'Especialista', sub: 'Valida y dictamina', color: '#2dd4bf', icono: GraduationCap },
  her: { x: 560, y: 360, titulo: 'Herramientas', sub: 'Motor de reglas · BD', color: '#fbbf24', icono: Wrench },
  coo: { x: 290, y: 360, titulo: 'Coordinación', sub: 'Humano en el bucle', color: '#fb7185', icono: ShieldCheck },
}

const ARISTAS: [Nodo, Nodo][] = [['est', 'orq'], ['orq', 'esp'], ['esp', 'her'], ['orq', 'her'], ['orq', 'coo']]

const camino = (a: Nodo, b: Nodo) => {
  const p = NODOS[a]
  const q = NODOS[b]
  if (p.y === q.y || p.x === q.x) return `M${p.x},${p.y} L${q.x},${q.y}`
  const cx = (p.x + q.x) / 2 + 40
  const cy = (p.y + q.y) / 2 - 30
  return `M${p.x},${p.y} Q${cx},${cy} ${q.x},${q.y}`
}

const nodoDe = (agente: string): Nodo | null =>
  ({ estudiante: 'est', orquestador: 'orq', especialista: 'esp', herramienta: 'her', coordinacion: 'coo' } as Record<string, Nodo>)[agente] ?? null

/** Traduce un evento de traza a un tránsito entre nodos del grafo. */
function transito(e: EventoTraza, porId: Map<number, EventoTraza>): [Nodo, Nodo] | null {
  switch (e.tipo) {
    case 'mensaje_usuario': return ['est', 'orq']
    case 'delegacion': return ['orq', 'esp']
    case 'retorno': return ['esp', 'orq']
    case 'respuesta': return ['orq', 'est']
    case 'puerta': return ['orq', 'coo']
    case 'herramienta': return [nodoDe(e.agente) ?? 'orq', 'her']
    case 'dictamen': return ['her', 'esp']
    case 'resultado':
    case 'error': {
      const origen = e.padre_evento ? porId.get(e.padre_evento) : undefined
      const destino = origen ? nodoDe(origen.agente) : null
      return destino && destino !== 'her' ? ['her', destino] : null
    }
    default: return null
  }
}

interface Pulso { id: number; d: string; color: string; inverso: boolean }

export function FlujoAgentes({ eventos, enCurso, modo }: { eventos: EventoTraza[]; enCurso: boolean; modo?: string }) {
  const [pulsos, setPulsos] = useState<Pulso[]>([])
  const vistos = useRef(0)
  const porId = useMemo(() => new Map(eventos.map((e) => [e.id, e])), [eventos])

  useEffect(() => {
    if (eventos.length < vistos.current) vistos.current = 0
    const nuevos = eventos.slice(vistos.current)
    vistos.current = eventos.length
    const ps: Pulso[] = []
    for (const e of nuevos) {
      const t = transito(e, porId)
      if (!t) continue
      const [a, b] = t
      const directa = ARISTAS.some(([x, y]) => x === a && y === b)
      ps.push({ id: e.id, d: directa ? camino(a, b) : camino(b, a), color: NODOS[a].color, inverso: !directa })
    }
    if (!ps.length) return
    setPulsos((p) => [...p, ...ps].slice(-14))
    const ids = new Set(ps.map((p) => p.id))
    const timer = setTimeout(() => setPulsos((p) => p.filter((x) => !ids.has(x.id))), 1100)
    return () => clearTimeout(timer)
  }, [eventos, porId])

  const ultimo = [...eventos].reverse().find((e) => nodoDe(e.agente))
  const activo = enCurso && ultimo ? nodoDe(ultimo.agente) : null
  const conteo = (n: Nodo) => eventos.filter((e) => nodoDe(e.agente) === n).length
  const llm = (agente: string) => eventos.filter((e) => e.tipo === 'llamada_llm' && e.agente === agente).length
  const puertaActiva = eventos.some((e) => e.tipo === 'puerta')
  const aristaUsada = (a: Nodo, b: Nodo) => eventos.some((e) => {
    const t = transito(e, porId)
    return t && ((t[0] === a && t[1] === b) || (t[0] === b && t[1] === a))
  })

  return (
    <div className="relative mx-auto w-full" style={{ aspectRatio: `${W} / ${H}` }}>
      <svg viewBox={`0 0 ${W} ${H}`} className="absolute inset-0 size-full">
        <defs>
          <filter id="brillo" x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur stdDeviation="4" result="b" />
            <feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge>
          </filter>
          <pattern id="puntos" width="20" height="20" patternUnits="userSpaceOnUse">
            <circle cx="1" cy="1" r="1" fill="rgba(148,163,184,0.12)" />
          </pattern>
        </defs>
        <rect width={W} height={H} fill="url(#puntos)" />
        {/* Zona de confianza determinista */}
        <rect x={440} y={260} width={240} height={190} rx={18} fill="rgba(251,191,36,0.04)" stroke="rgba(251,191,36,0.25)" strokeDasharray="4 6" />
        <text x={560} y={442} textAnchor="middle" fontSize="11" fill="rgba(251,191,36,0.65)" fontFamily="JetBrains Mono Variable">código determinista</text>
        {/* Zona humana */}
        <rect x={170} y={260} width={240} height={190} rx={18} fill="rgba(251,113,133,0.04)" stroke="rgba(251,113,133,0.25)" strokeDasharray="4 6" />
        <text x={290} y={442} textAnchor="middle" fontSize="11" fill="rgba(251,113,133,0.65)" fontFamily="JetBrains Mono Variable">aprobación humana obligatoria</text>
        {ARISTAS.map(([a, b]) => {
          const usada = aristaUsada(a, b)
          return (
            <path key={`${a}${b}`} d={camino(a, b)} fill="none"
              stroke={usada ? 'rgba(148,163,184,0.45)' : 'rgba(148,163,184,0.14)'}
              strokeWidth={usada ? 2 : 1.5} strokeDasharray={b === 'coo' ? '6 6' : undefined} />
          )
        })}
        {pulsos.map((p) => (
          <g key={p.id} filter="url(#brillo)">
            <circle r={6} fill={p.color}>
              <animateMotion dur="0.9s" path={p.d} keyPoints={p.inverso ? '1;0' : '0;1'} keyTimes="0;1" calcMode="linear" fill="freeze" />
            </circle>
          </g>
        ))}
      </svg>
      {(Object.keys(NODOS) as Nodo[]).map((n) => {
        const nodo = NODOS[n]
        const Icono = nodo.icono
        const on = activo === n || (n === 'coo' && puertaActiva)
        const c = conteo(n)
        const llamadas = n === 'orq' ? llm('orquestador') : n === 'esp' ? llm('especialista') : 0
        return (
          <div key={n} className="absolute -translate-x-1/2 -translate-y-1/2" style={{ left: `${(nodo.x / W) * 100}%`, top: `${(nodo.y / H) * 100}%`, width: '25%' }}>
            <div className={cn('relative rounded-2xl border bg-ink-850/95 px-2.5 py-2 text-center backdrop-blur transition-all duration-300',
              on ? 'scale-105 border-transparent' : 'border-white/8')}
              style={on ? { boxShadow: `0 0 0 1.5px ${nodo.color}, 0 0 28px ${nodo.color}55` } : undefined}>
              <div className="mx-auto mb-1 grid size-8 place-items-center rounded-xl" style={{ background: `${nodo.color}1f`, color: nodo.color }}>
                <Icono className="size-4" />
              </div>
              <p className="text-[11px] font-semibold text-slate-100">{nodo.titulo}</p>
              <p className="truncate text-[9px] text-slate-400">{nodo.sub}</p>
              {c > 0 && (
                <span className="absolute -right-1.5 -top-1.5 min-w-5 rounded-full px-1 py-0.5 text-[9px] font-bold text-ink-950 tabular-nums" style={{ background: nodo.color }}>{c}</span>
              )}
              {(n === 'orq' || n === 'esp') && (
                <span className="absolute -left-1.5 -top-1.5 inline-flex items-center gap-0.5 rounded-full bg-ink-700 px-1.5 py-0.5 text-[9px] text-slate-300 ring-1 ring-white/10" title={modo === 'claude' ? 'Llamadas a Claude' : 'Modo simulado (sin LLM)'}>
                  <Cpu className="size-2.5" /> {modo === 'claude' ? llamadas : 'sim'}
                </span>
              )}
            </div>
          </div>
        )
      })}
    </div>
  )
}
