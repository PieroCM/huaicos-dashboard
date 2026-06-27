<script setup>
import { useRiesgoStore } from '../stores/riesgo'

const store = useRiesgoStore()

function fmt(v, dec = 0) {
  return v === null || v === undefined ? '—' : Number(v).toFixed(dec)
}
// Resalta lluvia: gris si 0, ámbar si hay acumulado relevante.
function claseLluvia(mm) {
  if (!mm || mm <= 0) return 'lluvia cero'
  if (mm < 5) return 'lluvia leve'
  if (mm < 15) return 'lluvia media'
  return 'lluvia alta'
}
</script>

<template>
  <div class="clima-strip">
    <div v-if="!store.clima.length && store.loading" class="clima-vacio">Cargando clima…</div>
    <div v-else-if="!store.clima.length" class="clima-vacio">Sin datos de clima.</div>

    <div v-for="e in store.clima" :key="e.estacion" class="clima-card panel">
      <div class="clima-head">
        <span class="estacion">{{ e.estacion }}</span>
        <span class="hora">{{ e.hora ? e.hora.slice(11, 16) : '' }}</span>
      </div>

      <div class="metrica-grid">
        <div class="metrica">
          <span class="ico">🌡️</span>
          <div><b>{{ fmt(e.temperatura, 1) }}<small>°C</small></b><span>Temp.</span></div>
        </div>
        <div class="metrica">
          <span class="ico">💧</span>
          <div><b>{{ fmt(e.humedad) }}<small>%</small></b><span>Humedad</span></div>
        </div>
        <div class="metrica">
          <span class="ico">🌬️</span>
          <div><b>{{ fmt(e.viento, 1) }}<small>km/h</small></b><span>Viento</span></div>
        </div>
      </div>

      <div class="lluvia-grid">
        <div :class="claseLluvia(e.precip_24h)">
          <span>Lluvia 24h</span><b>{{ fmt(e.precip_24h, 1) }} mm</b>
        </div>
        <div :class="claseLluvia(e.precip_72h)">
          <span>Lluvia 72h</span><b>{{ fmt(e.precip_72h, 1) }} mm</b>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.clima-strip {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 0.8rem;
  width: 100%;
}
.clima-vacio {
  grid-column: 1 / -1;
  color: var(--slate-500);
  font-size: 0.85rem;
  padding: 0.5rem;
}
.clima-card { padding: 0.7rem 0.85rem; }
.clima-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin-bottom: 0.5rem;
}
.estacion { font-weight: 700; color: var(--azul-800); }
.hora { font-size: 0.75rem; color: var(--slate-500); font-variant-numeric: tabular-nums; }

.metrica-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.4rem; }
.metrica { display: flex; align-items: center; gap: 0.4rem; }
.metrica .ico { font-size: 1.1rem; }
.metrica b { display: block; font-size: 1.02rem; line-height: 1.1; font-variant-numeric: tabular-nums; }
.metrica b small { font-size: 0.65rem; font-weight: 600; color: var(--slate-500); margin-left: 1px; }
.metrica span { font-size: 0.68rem; color: var(--slate-500); }

.lluvia-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 0.4rem; margin-top: 0.6rem; }
.lluvia-grid > div {
  display: flex;
  flex-direction: column;
  border-radius: 8px;
  padding: 0.35rem 0.5rem;
  border: 1px solid transparent;
}
.lluvia-grid > div span { font-size: 0.68rem; color: var(--slate-500); }
.lluvia-grid > div b { font-size: 0.95rem; font-variant-numeric: tabular-nums; }
.cero { background: var(--slate-100); }
.leve { background: #fef9c3; border-color: #fde68a; }
.media { background: #fed7aa; border-color: #fdba74; }
.alta { background: #fecaca; border-color: #fca5a5; color: #991b1b; }

@media (max-width: 900px) {
  .clima-strip { grid-template-columns: 1fr; }
}
</style>
