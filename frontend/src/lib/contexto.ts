import { createContext, useContext } from 'react'
import type { EstudianteResumen, Modo, Salud } from './tipos'

export type Pagina = 'asistente' | 'coordinacion' | 'observabilidad' | 'arquitectura'

export interface Global {
  salud: Salud | null
  modo: Modo
  setModo: (m: Modo) => void
  estudiantes: EstudianteResumen[]
  estudiante: string
  setEstudiante: (c: string) => void
  version: number
  refrescar: () => void
  ir: (p: Pagina, extra?: string) => void
}

export const Ctx = createContext<Global>(null as unknown as Global)
export const useGlobal = () => useContext(Ctx)
