import clsx, { type ClassValue } from 'clsx'
import type { Agente, EstadoSolicitud, Veredicto } from './tipos'

export const cn = (...c: ClassValue[]) => clsx(c)

export const AGENTES: Record<Agente, { nombre: string; color: string; suave: string; texto: string }> = {
  estudiante: { nombre: 'Estudiante', color: '#0ea5e9', suave: 'bg-sky-500/15', texto: 'text-sky-300' },
  orquestador: { nombre: 'Orquestador', color: '#818cf8', suave: 'bg-indigo-500/15', texto: 'text-indigo-300' },
  especialista: { nombre: 'Especialista', color: '#2dd4bf', suave: 'bg-teal-500/15', texto: 'text-teal-300' },
  herramienta: { nombre: 'Herramientas', color: '#fbbf24', suave: 'bg-amber-500/15', texto: 'text-amber-300' },
  coordinacion: { nombre: 'Coordinación', color: '#fb7185', suave: 'bg-rose-500/15', texto: 'text-rose-300' },
  sistema: { nombre: 'Sistema', color: '#94a3b8', suave: 'bg-slate-500/15', texto: 'text-slate-300' },
}

export const VEREDICTO: Record<Veredicto, { etiqueta: string; clase: string; punto: string }> = {
  APTO: { etiqueta: 'Apto', clase: 'bg-emerald-50 text-emerald-700 ring-emerald-600/20', punto: 'bg-emerald-500' },
  APTO_CON_OBSERVACIONES: { etiqueta: 'Apto con observaciones', clase: 'bg-amber-50 text-amber-700 ring-amber-600/20', punto: 'bg-amber-500' },
  NO_APTO: { etiqueta: 'No apto', clase: 'bg-rose-50 text-rose-700 ring-rose-600/20', punto: 'bg-rose-500' },
}

export const ESTADO: Record<EstadoSolicitud, { etiqueta: string; clase: string }> = {
  BORRADOR: { etiqueta: 'Borrador validado', clase: 'bg-slate-100 text-slate-700 ring-slate-500/20' },
  PENDIENTE_COORDINACION: { etiqueta: 'Pendiente de Coordinación', clase: 'bg-violet-50 text-violet-700 ring-violet-600/20' },
  APROBADA: { etiqueta: 'Matrícula confirmada', clase: 'bg-emerald-50 text-emerald-700 ring-emerald-600/20' },
  OBSERVADA: { etiqueta: 'Observada', clase: 'bg-amber-50 text-amber-700 ring-amber-600/20' },
  RECHAZADA: { etiqueta: 'Rechazada', clase: 'bg-rose-50 text-rose-700 ring-rose-600/20' },
  ANULADA: { etiqueta: 'Anulada', clase: 'bg-slate-100 text-slate-500 ring-slate-500/20' },
}

export const CONDICION = {
  regular: { etiqueta: 'Regular', clase: 'bg-slate-100 text-slate-700 ring-slate-500/20' },
  destacado: { etiqueta: 'Rendimiento destacado', clase: 'bg-indigo-50 text-indigo-700 ring-indigo-600/20' },
  riesgo_academico: { etiqueta: 'Riesgo académico', clase: 'bg-rose-50 text-rose-700 ring-rose-600/20' },
} as const

export const DIAS = ['LU', 'MA', 'MI', 'JU', 'VI', 'SA'] as const
export const DIA_LARGO: Record<string, string> = {
  LU: 'Lunes', MA: 'Martes', MI: 'Miércoles', JU: 'Jueves', VI: 'Viernes', SA: 'Sábado',
}

export const ms = (n?: number | null) =>
  n == null ? '' : n < 1000 ? `${n} ms` : `${(n / 1000).toFixed(n < 10000 ? 2 : 1)} s`

export const hora = (iso: string) =>
  new Date(iso).toLocaleTimeString('es-PE', { hour: '2-digit', minute: '2-digit' })

export const fechaHora = (iso: string) =>
  new Date(iso).toLocaleString('es-PE', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' })

export const iniciales = (nombre: string) =>
  nombre.split(' ').filter(Boolean).slice(0, 2).map((p) => p[0]).join('').toUpperCase()

/** Color estable por curso para el horario. */
const PALETA = ['#6366f1', '#14b8a6', '#f59e0b', '#ec4899', '#0ea5e9', '#8b5cf6', '#10b981', '#f97316', '#e11d48']
export const colorCurso = (codigo: string) => {
  let h = 0
  for (const ch of codigo) h = (h * 31 + ch.charCodeAt(0)) >>> 0
  return PALETA[h % PALETA.length]
}

export const uid = () => Math.random().toString(36).slice(2, 10)
