<script setup>
import { useRiesgoStore } from '../stores/riesgo'

const store = useRiesgoStore()

// WMO weather_code -> [etiqueta, emoji]
const WEATHER = {
  0: ['Despejado', '☀️'], 1: ['Mayorm. despejado', '🌤️'], 2: ['Parcial. nublado', '⛅'], 3: ['Nublado', '☁️'],
  45: ['Niebla', '🌫️'], 48: ['Niebla', '🌫️'],
  51: ['Llovizna', '🌦️'], 53: ['Llovizna', '🌦️'], 55: ['Llovizna', '🌦️'],
  56: ['Llovizna helada', '🌧️'], 57: ['Llovizna helada', '🌧️'],
  61: ['Lluvia', '🌧️'], 63: ['Lluvia', '🌧️'], 65: ['Lluvia fuerte', '🌧️'],
  66: ['Lluvia helada', '🌧️'], 67: ['Lluvia helada', '🌧️'],
  71: ['Nieve', '🌨️'], 73: ['Nieve', '🌨️'], 75: ['Nieve', '🌨️'], 77: ['Nieve', '🌨️'],
  80: ['Chubascos', '🌦️'], 81: ['Chubascos', '🌦️'], 82: ['Chubascos fuertes', '⛈️'],
  85: ['Chubascos nieve', '🌨️'], 86: ['Chubascos nieve', '🌨️'],
  95: ['Tormenta', '⛈️'], 96: ['Tormenta granizo', '⛈️'], 99: ['Tormenta granizo', '⛈️'],
}
function condicion(code) {
  return WEATHER[code] || ['—', '🌡️']
}

function fmt(v, dec = 0) {
  return v === null || v === undefined ? '—' : Number(v).toFixed(dec)
}
function claseLluvia(mm) {
  if (!mm || mm <= 0) return 'lluvia cero'
  if (mm < 5) return 'lluvia leve'
  if (mm < 15) return 'lluvia media'
  return 'lluvia alta'
}

// Humedad del suelo (m3/m3) -> % volumétrico + estado cualitativo (precursor de huaicos).
function sueloPct(v) {
  return v === null || v === undefined ? '—' : (v * 100).toFixed(0)
}
function sueloEstado(v) {
  if (v === null || v === undefined) return { txt: '—', cls: 'seco' }
  if (v < 0.10) return { txt: 'Seco', cls: 'seco' }
  if (v < 0.25) return { txt: 'Húmedo', cls: 'humedo' }
  if (v < 0.40) return { txt: 'Muy húmedo', cls: 'muyhumedo' }
  return { txt: 'Saturado', cls: 'saturado' }
}
function diasSin(d) {
  if (d === null || d === undefined) return '—'
  return d >= 31 ? '31+' : d
}
</script>

<template>
  <div class="clima-strip">
    <div v-if="!store.clima.length && store.loading" class="clima-vacio">Cargando clima…</div>
    <div v-else-if="!store.clima.length" class="clima-vacio">Sin datos de clima.</div>

    <div v-for="e in store.clima" :key="e.estacion" class="clima-card panel">
      <!-- Cabecera: estación + condición + hora -->
      <div class="clima-head">
        <span class="estacion">{{ e.estacion }}</span>
        <span class="cond">{{ condicion(e.condicion_codigo)[1] }} {{ condicion(e.condicion_codigo)[0] }}</span>
        <span class="hora">{{ e.hora ? e.hora.slice(11, 16) : '' }}</span>
      </div>

      <!-- Métricas instantáneas -->
      <div class="metrica-grid">
        <div class="metrica">
          <span class="ico">🌡️</span>
          <div>
            <b>{{ fmt(e.temperatura, 1) }}<small>°C</small></b>
            <span>Temp · ST {{ fmt(e.sensacion, 0) }}°</span>
          </div>
        </div>
        <div class="metrica">
          <span class="ico">💧</span>
          <div><b>{{ fmt(e.humedad) }}<small>%</small></b><span>Humedad</span></div>
        </div>
        <div class="metrica">
          <span class="ico">🌬️</span>
          <div>
            <b>{{ fmt(e.viento, 1) }}<small>km/h</small></b>
            <span>Viento · ráf {{ fmt(e.rachas, 0) }}</span>
          </div>
        </div>
      </div>

      <!-- Suelo (precursor) + prob lluvia + nubes -->
      <div class="mini-grid">
        <div class="suelo" :class="sueloEstado(e.suelo_0_1).cls">
          <span class="mini-label">🌱 Saturación del suelo</span>
          <b>{{ sueloPct(e.suelo_0_1) }}% · {{ sueloEstado(e.suelo_0_1).txt }}</b>
        </div>
        <div class="mini">
          <span class="mini-label">☔ Prob. lluvia</span>
          <b>{{ fmt(e.prob_lluvia) }}%</b>
        </div>
        <div class="mini">
          <span class="mini-label">☁️ Nubes</span>
          <b>{{ fmt(e.nubosidad) }}%</b>
        </div>
      </div>

      <!-- Lluvia: ahora (24/72h) + contexto histórico -->
      <div class="lluvia-grid">
        <div :class="claseLluvia(e.precip_24h)"><span>Lluvia 24h</span><b>{{ fmt(e.precip_24h, 1) }} mm</b></div>
        <div :class="claseLluvia(e.precip_72h)"><span>Lluvia 72h</span><b>{{ fmt(e.precip_72h, 1) }} mm</b></div>
      </div>
      <div class="historico">
        📅 Últimos 30 días: <b>{{ fmt(e.lluvia_30d, 1) }} mm</b>
        · <b>{{ diasSin(e.dias_sin_lluvia) }}</b> días sin lluvia
      </div>
    </div>
  </div>
</template>

<style scoped>
.clima-strip { display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.8rem; width: 100%; }
.clima-vacio { grid-column: 1 / -1; color: var(--slate-500); font-size: 0.85rem; padding: 0.5rem; }
.clima-card { padding: 0.7rem 0.85rem; display: flex; flex-direction: column; gap: 0.5rem; }

.clima-head { display: flex; align-items: baseline; gap: 0.5rem; }
.estacion { font-weight: 700; color: var(--azul-800); }
.cond { font-size: 0.78rem; color: var(--slate-700); margin-left: auto; }
.hora { font-size: 0.75rem; color: var(--slate-500); font-variant-numeric: tabular-nums; }

.metrica-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.4rem; }
.metrica { display: flex; align-items: center; gap: 0.4rem; }
.metrica .ico { font-size: 1.05rem; }
.metrica b { display: block; font-size: 1.0rem; line-height: 1.1; font-variant-numeric: tabular-nums; }
.metrica b small { font-size: 0.62rem; font-weight: 600; color: var(--slate-500); margin-left: 1px; }
.metrica span { font-size: 0.64rem; color: var(--slate-500); }

.mini-grid { display: grid; grid-template-columns: 1.6fr 1fr 1fr; gap: 0.4rem; }
.mini, .suelo { background: var(--slate-100); border-radius: 8px; padding: 0.3rem 0.45rem; display: flex; flex-direction: column; border: 1px solid transparent; }
.mini-label { font-size: 0.62rem; color: var(--slate-500); }
.mini b, .suelo b { font-size: 0.82rem; font-variant-numeric: tabular-nums; }
.suelo.seco { background: #f1f5f9; }
.suelo.humedo { background: #dbeafe; border-color: #bfdbfe; }
.suelo.muyhumedo { background: #fde68a; border-color: #fcd34d; }
.suelo.saturado { background: #fecaca; border-color: #fca5a5; color: #991b1b; }

.lluvia-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 0.4rem; }
.lluvia-grid > div { display: flex; flex-direction: column; border-radius: 8px; padding: 0.35rem 0.5rem; border: 1px solid transparent; }
.lluvia-grid > div span { font-size: 0.66rem; color: var(--slate-500); }
.lluvia-grid > div b { font-size: 0.92rem; font-variant-numeric: tabular-nums; }
.cero { background: var(--slate-100); }
.leve { background: #fef9c3; border-color: #fde68a; }
.media { background: #fed7aa; border-color: #fdba74; }
.alta { background: #fecaca; border-color: #fca5a5; color: #991b1b; }

.historico { font-size: 0.72rem; color: var(--slate-500); }
.historico b { color: var(--slate-700); font-variant-numeric: tabular-nums; }

@media (max-width: 900px) { .clima-strip { grid-template-columns: 1fr; } }
</style>
