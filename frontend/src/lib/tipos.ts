export type Modo = 'claude' | 'simulado'
export type Agente = 'estudiante' | 'orquestador' | 'especialista' | 'herramienta' | 'sistema' | 'coordinacion'
export type TipoEvento =
  | 'inicio' | 'mensaje_usuario' | 'intencion' | 'razonamiento' | 'llamada_llm' | 'herramienta'
  | 'resultado' | 'delegacion' | 'retorno' | 'regla' | 'dictamen' | 'puerta' | 'respuesta'
  | 'aviso' | 'error' | 'fin'

export interface EventoTraza {
  id: number
  run_id: string
  t_ms: number
  ts: string
  agente: Agente
  tipo: TipoEvento
  titulo: string
  detalle: string
  datos: any
  duracion_ms: number | null
  padre: number | null
  nivel: number
  estado?: string
  padre_evento?: number
}

export interface Metricas {
  llamadas_llm: number
  llamadas_herramientas: number
  tokens_entrada: number
  tokens_salida: number
  tokens_cache: number
  costo_usd: number
  delegaciones: number
  reglas_evaluadas: number
  duracion_ms: number
}

export interface Bloque {
  dia: 'LU' | 'MA' | 'MI' | 'JU' | 'VI' | 'SA'
  inicio: string
  fin: string
  tipo: 'teoria' | 'practica' | 'laboratorio'
  aula: string
}

export interface SeccionDetalle {
  id: string
  curso: string
  nombre: string
  creditos: number
  ciclo: number
  grupo: string
  docente: string
  vacantes: number
  capacidad: number
  bloques: Bloque[]
}

export type EstadoRegla = 'cumple' | 'no_cumple' | 'advertencia' | 'requiere_excepcion'
export type Veredicto = 'APTO' | 'APTO_CON_OBSERVACIONES' | 'NO_APTO'
export type EstadoSolicitud =
  | 'BORRADOR' | 'PENDIENTE_COORDINACION' | 'APROBADA' | 'OBSERVADA' | 'RECHAZADA' | 'ANULADA'

export interface ResultadoRegla {
  regla: string
  nombre: string
  articulo: string
  estado: EstadoRegla
  severidad: 'bloqueante' | 'observacion' | 'info'
  detalle: string
  cursos: string[]
}

export interface Dictamen {
  veredicto: Veredicto
  secciones: string[]
  creditos_totales: number
  limite_creditos: number
  horas_semanales: number
  resultados: ResultadoRegla[]
  excepcion: { tipo: string; justificacion: string } | null
  resumen: string
}

export interface Decision {
  decision: 'aprobar' | 'observar' | 'rechazar'
  comentario: string
  coordinador: string
  aprobar_excepcion: boolean
}

export interface Solicitud {
  id: string
  estudiante: string
  estudiante_nombre: string
  periodo: string
  secciones: string[]
  dictamen: Dictamen
  estado: EstadoSolicitud
  mensaje_estudiante: string
  decision: Decision | null
  revalidacion: Dictamen | null
  constancia: string | null
  run_id: string | null
  creada: string
  actualizada: string
  secciones_detalle?: SeccionDetalle[]
  expediente?: Expediente
  auditoria?: Auditoria[]
}

export interface Expediente {
  codigo: string
  nombre: string
  escuela: string
  perfil: string
  ciclo_relativo: number
  creditos_aprobados: number
  creditos_plan: number
  creditos_faltantes: number
  promedio_ponderado: number
  condicion: 'regular' | 'destacado' | 'riesgo_academico'
  limite_creditos: number
  minimo_creditos: number
  aprobados: string[]
  desaprobados_pendientes: Record<string, number>
}

export interface EstudianteDetalle extends Expediente {
  historial: { curso: string; nombre: string; periodo: string; nota: number; creditos: number; ciclo: number }[]
  estado: { confirmada: Solicitud | null; pendiente: Solicitud | null; borrador: Solicitud | null }
}

export interface EstudianteResumen {
  codigo: string
  nombre: string
  perfil: string
  ciclo: number
  condicion: Expediente['condicion']
  creditos_aprobados: number
}

export interface Auditoria {
  id: number
  ts: string
  actor: string
  accion: string
  estudiante: string | null
  solicitud: string | null
  detalle: Record<string, any>
}

export interface CursoHabilitado {
  codigo: string
  nombre: string
  ciclo: number
  creditos: number
  tipo: string
  habilitado: boolean
  motivo: string
  desaprobado_veces: number
  prioridad: 'obligatoria' | 'plan' | 'adelanto'
  secciones: string[]
}

export interface Combinacion {
  secciones: string[]
  creditos: number
  dias_con_clase: string[]
  horas_muertas: number
  bloques_fuera_de_turno: number
  puntaje: number
  detalle: SeccionDetalle[]
}

export type Adjunto =
  | { tipo: 'dictamen'; propuesta_id: string; vigente: boolean; estado: EstadoSolicitud; dictamen: Dictamen; secciones: SeccionDetalle[] }
  | { tipo: 'combinaciones'; cursos: string[]; turno: string; completa: boolean; combinaciones: Combinacion[]; total_encontradas: number; diagnostico: any }
  | { tipo: 'habilitados'; cursos: CursoHabilitado[]; limite_creditos: number }
  | { tipo: 'reglamento'; tema: string; articulos: { articulo: string; titulo: string; texto: string }[] }
  | { tipo: 'solicitud'; id: string; estado: EstadoSolicitud; secciones: SeccionDetalle[]; creditos: number }
  | { tipo: 'estado'; confirmada: any; pendiente: any; borrador: any; ultimas: any[] }

export interface Final {
  run_id: string
  modo: Modo
  texto: string
  adjuntos: Adjunto[]
  propuesta_id: string | null
  metricas: Metricas
}

export interface Salud {
  version: string
  periodo: string
  plan: string
  modo_defecto: Modo
  modos: Modo[]
  modelo: string
  esfuerzo: { orquestador: string; especialista: string }
  fallbacks: boolean
}

export interface Run {
  id: string
  sesion: string
  estudiante: string
  modo: Modo
  mensaje: string
  eventos: EventoTraza[]
  final: Final | null
  metricas: Metricas | null
  creada: string
}
