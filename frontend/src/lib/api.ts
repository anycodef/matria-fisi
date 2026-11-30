import type {
  Auditoria, CursoHabilitado, Decision, EstudianteDetalle, EstudianteResumen, EventoTraza,
  Final, Modo, Run, Salud, Solicitud,
} from './tipos'

export class ErrorApi extends Error {
  codigo: string
  datos: any
  constructor(mensaje: string, codigo: string, datos: any) {
    super(mensaje)
    this.codigo = codigo
    this.datos = datos
  }
}

async function pedir<T>(ruta: string, init?: RequestInit): Promise<T> {
  const r = await fetch(`/api${ruta}`, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...(init?.headers ?? {}) },
  })
  const cuerpo = await r.json().catch(() => ({}))
  if (!r.ok) {
    const msg = cuerpo.error ?? cuerpo.detail ?? `Error ${r.status}`
    throw new ErrorApi(typeof msg === 'string' ? msg : JSON.stringify(msg), cuerpo.codigo ?? 'http', cuerpo)
  }
  return cuerpo as T
}

const post = <T,>(ruta: string, body: unknown) =>
  pedir<T>(ruta, { method: 'POST', body: JSON.stringify(body) })

export const api = {
  salud: () => pedir<Salud>('/salud'),
  arquitectura: () => pedir<any>('/arquitectura'),
  estudiantes: () => pedir<EstudianteResumen[]>('/estudiantes'),
  estudiante: (c: string) => pedir<EstudianteDetalle>(`/estudiantes/${c}`),
  habilitados: (c: string) => pedir<CursoHabilitado[]>(`/estudiantes/${c}/habilitados`),
  solicitudesEstudiante: (c: string) => pedir<Solicitud[]>(`/estudiantes/${c}/solicitudes`),
  notificaciones: (c: string) => pedir<Auditoria[]>(`/estudiantes/${c}/notificaciones`),
  solicitudes: (estado?: string) => pedir<Solicitud[]>(`/solicitudes${estado ? `?estado=${estado}` : ''}`),
  solicitud: (id: string) => pedir<Solicitud>(`/solicitudes/${id}`),
  enviar: (id: string, estudiante: string, mensaje = '') =>
    post<Solicitud>(`/solicitudes/${id}/enviar`, { estudiante, mensaje }),
  decidir: (id: string, d: Partial<Decision> & { decision: Decision['decision'] }) =>
    post<Solicitud>(`/solicitudes/${id}/decision`, d),
  runs: (estudiante?: string) => pedir<Run[]>(`/runs${estudiante ? `?estudiante=${estudiante}` : ''}`),
  run: (id: string) => pedir<Run>(`/runs/${id}`),
  auditoria: () => pedir<Auditoria[]>('/auditoria'),
  metricas: () => pedir<any>('/metricas'),
  escenarios: () => pedir<any[]>('/evals/escenarios'),
  ejecutarEvals: (modo: Modo) => post<any>('/evals/ejecutar', { modo }),
  reiniciarDemo: () => post<{ ok: boolean }>('/demo/reiniciar', {}),
  reiniciarSesion: (s: string) => post<{ ok: boolean }>(`/sesiones/${s}/reiniciar`, {}),
}

/** Ejecuta un turno del chat y entrega la traza en vivo (SSE sobre POST). */
export async function chatEnVivo(
  cuerpo: { sesion: string; estudiante: string; mensaje: string; modo?: Modo },
  onEvento: (e: EventoTraza) => void,
  senal?: AbortSignal,
): Promise<Final> {
  const r = await fetch('/api/chat/stream', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(cuerpo),
    signal: senal,
  })
  if (!r.ok || !r.body) {
    const err = await r.json().catch(() => ({}))
    throw new ErrorApi(err.error ?? `Error ${r.status}`, err.codigo ?? 'http', err)
  }
  const lector = r.body.getReader()
  const dec = new TextDecoder()
  let buffer = ''
  for (;;) {
    const { value, done } = await lector.read()
    if (done) break
    buffer += dec.decode(value, { stream: true })
    let corte
    while ((corte = buffer.indexOf('\n\n')) >= 0) {
      const bloque = buffer.slice(0, corte)
      buffer = buffer.slice(corte + 2)
      const linea = bloque.split('\n').find((l) => l.startsWith('data: '))
      if (!linea) continue
      const item = JSON.parse(linea.slice(6))
      if (item.tipo === 'evento') onEvento(item.evento)
      else if (item.tipo === 'final') return item.final as Final
      else if (item.tipo === 'error') throw new ErrorApi(item.error, 'stream', item)
    }
  }
  throw new ErrorApi('La conexión terminó sin respuesta final.', 'stream', null)
}
