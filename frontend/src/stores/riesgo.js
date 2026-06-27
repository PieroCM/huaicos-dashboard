import { defineStore } from 'pinia'
import api from '../api'
import { nivelMaximo } from '../niveles'

// Refresco alineado a la caché del backend (60 min).
const REFRESCO_MS = 60 * 60 * 1000

export const useRiesgoStore = defineStore('riesgo', {
  state: () => ({
    quebradas: null,        // GeoJSON de susceptibilidad (capa base, el DÓNDE)
    puntos: [],             // /riesgo -> puntos de alerta (mapa de luces)
    clima: [],              // /clima -> estaciones
    climaActualizado: null, // hora del dato de clima (Open-Meteo)
    cargado: false,
    loading: false,
    error: null,
    ultimaActualizacion: null,
    _timer: null,
  }),

  getters: {
    // Las 3 estaciones (Chosica, Chaclacayo, Lurigancho) desde /riesgo.
    estacionesRiesgo: (s) => s.puntos.filter((p) => p.tipo === 'estacion'),
    // Las ~10 celdas de mayor susceptibilidad.
    celdasAlerta: (s) => s.puntos.filter((p) => p.tipo !== 'estacion'),
    // Nivel global = el más alto entre todos los puntos de alerta.
    nivelGlobal: (s) => nivelMaximo(s.puntos.map((p) => p.nivel)),
  },

  actions: {
    async cargarTodo() {
      this.loading = true
      this.error = null
      try {
        const [q, r, c] = await Promise.all([
          api.get('/quebradas'),
          api.get('/riesgo'),
          api.get('/clima'),
        ])
        this.quebradas = q.data
        this.puntos = r.data?.puntos || []
        this.clima = c.data?.estaciones || []
        this.climaActualizado = c.data?.actualizado || null
        this.cargado = true
        this.ultimaActualizacion = new Date()
      } catch (e) {
        this.error =
          e?.response?.data?.detail ||
          e?.message ||
          'No se pudo conectar con el backend (http://localhost:8000).'
      } finally {
        this.loading = false
      }
    },

    iniciarRefresco() {
      this.cargarTodo()
      this.detenerRefresco()
      this._timer = setInterval(() => this.cargarTodo(), REFRESCO_MS)
    },

    detenerRefresco() {
      if (this._timer) {
        clearInterval(this._timer)
        this._timer = null
      }
    },
  },
})
