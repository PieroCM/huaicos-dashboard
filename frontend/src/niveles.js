// Semáforo de riesgo: colores, orden, etiquetas y recomendaciones por nivel.
// Colores alineados al mockup (verde/ámbar/rojo bien visibles).

export const COLORES = {
  VERDE: '#22c55e',
  AMARILLO: '#f59e0b',
  ROJO: '#ef4444',
}

export const ORDEN = { VERDE: 0, AMARILLO: 1, ROJO: 2 }

export const ETIQUETA = {
  VERDE: 'Normal',
  AMARILLO: 'Alerta',
  ROJO: 'Emergencia',
}

export const RECOMENDACION = {
  VERDE: 'Monitoreo normal. Sin acciones especiales; mantente informado.',
  AMARILLO: 'Precaución: evita quebradas, cauces y zonas bajas. Atento a los avisos.',
  ROJO: 'Peligro: evacúa las quebradas hacia puntos altos seguros y sigue a Defensa Civil.',
}

// Nivel más alto de una lista de niveles (string[]).
export function nivelMaximo(niveles) {
  let max = 'VERDE'
  for (const n of niveles || []) {
    if ((ORDEN[n] ?? -1) > (ORDEN[max] ?? -1)) max = n
  }
  return max
}
