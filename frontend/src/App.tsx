import { Activity, Boxes, Cpu, MessageSquareText, RotateCcw, ShieldCheck, Sparkles } from 'lucide-react'
import { useEffect, useState } from 'react'
import { api } from './lib/api'
import { Ctx, type Global, type Pagina } from './lib/contexto'
import type { EstudianteResumen, Modo, Salud } from './lib/tipos'
import { cn } from './lib/util'
import Arquitectura from './pages/Arquitectura'
import Asistente from './pages/Asistente'
import Coordinacion from './pages/Coordinacion'
import Observabilidad from './pages/Observabilidad'

const NAV: { id: Pagina; etiqueta: string; sub: string; icono: any }[] = [
  { id: 'asistente', etiqueta: 'Asistente', sub: 'Vista del estudiante', icono: MessageSquareText },
  { id: 'coordinacion', etiqueta: 'Coordinación', sub: 'Aprobación humana', icono: ShieldCheck },
  { id: 'observabilidad', etiqueta: 'Observabilidad', sub: 'Trazas · métricas · evals', icono: Activity },
  { id: 'arquitectura', etiqueta: 'Arquitectura', sub: 'Cómo funciona', icono: Boxes },
]

const leerHash = (): [Pagina, string] => {
  const [p, extra] = window.location.hash.replace(/^#\/?/, '').split('/')
  return [(NAV.some((n) => n.id === p) ? p : 'asistente') as Pagina, extra ?? '']
}

export default function App() {
  const [[pagina, extra], setRuta] = useState<[Pagina, string]>(leerHash)
  const [salud, setSalud] = useState<Salud | null>(null)
  const [errorApi, setErrorApi] = useState(false)
  const [modo, setModo] = useState<Modo>('simulado')
  const [estudiantes, setEstudiantes] = useState<EstudianteResumen[]>([])
  const [estudiante, setEstudiante] = useState(() => localStorage.getItem('matria.estudiante') ?? '20200101')
  const [version, setVersion] = useState(0)

  useEffect(() => {
    const f = () => setRuta(leerHash())
    window.addEventListener('hashchange', f)
    return () => window.removeEventListener('hashchange', f)
  }, [])
  useEffect(() => {
    api.salud().then((s) => { setSalud(s); setModo(s.modo_defecto) }).catch(() => setErrorApi(true))
    api.estudiantes().then(setEstudiantes).catch(() => setErrorApi(true))
  }, [version])
  useEffect(() => localStorage.setItem('matria.estudiante', estudiante), [estudiante])

  const ir = (p: Pagina, e?: string) => { window.location.hash = `/${p}${e ? `/${e}` : ''}` }
  const valor: Global = {
    salud, modo, setModo, estudiantes, estudiante, setEstudiante, version,
    refrescar: () => setVersion((v) => v + 1), ir,
  }

  return (
    <Ctx.Provider value={valor}>
      <div className="flex h-full">
        <aside className="flex w-[232px] shrink-0 flex-col border-r border-slate-200/80 bg-white">
          <div className="flex items-center gap-2.5 px-5 pb-5 pt-5">
            <img src="/favicon.svg" alt="" className="size-9 rounded-xl shadow-sm shadow-indigo-500/20" />
            <div>
              <p className="text-[15px] font-bold leading-none tracking-tight text-slate-900">Matr<span className="texto-gradiente">IA</span></p>
              <p className="mt-1 text-[10.5px] font-medium uppercase tracking-[0.14em] text-slate-400">FISI · Matrícula</p>
            </div>
          </div>
          <nav className="flex flex-col gap-0.5 px-3">
            {NAV.map((n) => (
              <button key={n.id} onClick={() => ir(n.id)}
                className={cn('group flex items-center gap-3 rounded-xl px-3 py-2.5 text-left transition cursor-pointer',
                  pagina === n.id ? 'bg-indigo-50 text-indigo-700' : 'text-slate-600 hover:bg-slate-50')}>
                <n.icono className={cn('size-[18px]', pagina === n.id ? 'text-indigo-600' : 'text-slate-400 group-hover:text-slate-600')} />
                <span>
                  <span className="block text-[13px] font-semibold leading-tight">{n.etiqueta}</span>
                  <span className={cn('block text-[10.5px]', pagina === n.id ? 'text-indigo-500/80' : 'text-slate-400')}>{n.sub}</span>
                </span>
              </button>
            ))}
          </nav>

          <div className="mt-auto space-y-3 p-3">
            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3">
              <p className="mb-2 flex items-center gap-1.5 text-[11px] font-semibold text-slate-600"><Cpu className="size-3.5" /> Motor de los agentes</p>
              <div className="grid grid-cols-2 gap-1 rounded-lg bg-slate-200/60 p-0.5">
                {(['claude', 'simulado'] as Modo[]).map((m) => {
                  const disponible = salud?.modos.includes(m)
                  return (
                    <button key={m} disabled={!disponible} onClick={() => setModo(m)}
                      title={!disponible ? 'Configura ANTHROPIC_API_KEY en el backend para usar Claude' : undefined}
                      className={cn('rounded-md px-2 py-1 text-[11px] font-medium capitalize transition cursor-pointer disabled:cursor-not-allowed disabled:opacity-40',
                        modo === m ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-500')}>
                      {m === 'claude' ? 'Claude' : 'Simulado'}
                    </button>
                  )
                })}
              </div>
              <p className="mt-2 text-[10.5px] leading-snug text-slate-500">
                {modo === 'claude' ? <>Modelo <span className="font-mono text-slate-700">{salud?.modelo}</span> con razonamiento adaptativo.</>
                  : 'Mismos agentes y herramientas, con planificación determinista (sin LLM).'}
              </p>
            </div>
            <button onClick={async () => { await api.reiniciarDemo(); setVersion((v) => v + 1) }}
              className="flex w-full items-center justify-center gap-1.5 rounded-lg px-3 py-2 text-[11px] font-medium text-slate-500 hover:bg-slate-50 hover:text-slate-700 cursor-pointer">
              <RotateCcw className="size-3.5" /> Reiniciar datos de demostración
            </button>
            <p className="px-1 text-center text-[10px] leading-snug text-slate-400">
              Proyecto académico no oficial · datos ficticios · periodo {salud?.periodo ?? '—'}
            </p>
          </div>
        </aside>

        <main className="relative min-w-0 flex-1">
          {errorApi && (
            <div className="absolute inset-x-0 top-0 z-50 flex items-center justify-center gap-2 bg-rose-600 px-4 py-2 text-xs font-medium text-white">
              <Sparkles className="size-3.5" /> No se pudo conectar con la API. Inicia el backend con <code className="rounded bg-white/15 px-1">uv run matria</code> y recarga.
            </div>
          )}
          {/* El asistente permanece montado para conservar la conversación al navegar. */}
          <div className={cn('h-full', pagina !== 'asistente' && 'hidden')}>
            <Asistente key={`${estudiante}-${version}`} />
          </div>
          {pagina === 'coordinacion' && <Coordinacion inicial={extra} />}
          {pagina === 'observabilidad' && <Observabilidad inicial={extra} />}
          {pagina === 'arquitectura' && <Arquitectura />}
        </main>
      </div>
    </Ctx.Provider>
  )
}
