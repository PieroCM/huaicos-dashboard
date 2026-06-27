<script setup>
import { computed } from 'vue'
import { useRiesgoStore } from '../stores/riesgo'
import { ETIQUETA, RECOMENDACION } from '../niveles'

const store = useRiesgoStore()

const ORDEN_EST = ['Chosica', 'Chaclacayo', 'Lurigancho']

const estaciones = computed(() => {
  const arr = [...store.estacionesRiesgo]
  arr.sort((a, b) => ORDEN_EST.indexOf(a.estacion_cercana) - ORDEN_EST.indexOf(b.estacion_cercana))
  return arr
})

const pct = (x) => `${(Number(x) * 100).toFixed(0)}%`
</script>

<template>
  <div class="alerta-panel panel">
    <div class="panel-titulo">Alerta por estación</div>

    <!-- Recomendación del nivel más alto -->
    <div class="reco" :class="`borde-${store.nivelGlobal}`">
      <div class="reco-head">
        <span class="badge" :class="`nivel-${store.nivelGlobal}`">
          <span class="punto"></span>{{ ETIQUETA[store.nivelGlobal] }}
        </span>
        <span class="reco-label">Recomendación</span>
      </div>
      <p class="reco-texto">{{ RECOMENDACION[store.nivelGlobal] }}</p>
    </div>

    <div v-if="!estaciones.length" class="vacio">Sin datos de alerta.</div>

    <div v-for="e in estaciones" :key="e.estacion_cercana" class="est-card">
      <div class="est-top">
        <span class="est-nombre">{{ e.estacion_cercana }}</span>
        <span class="badge" :class="`nivel-${e.nivel}`">
          <span class="punto"></span>{{ ETIQUETA[e.nivel] }}
        </span>
      </div>

      <div class="riesgo-row">
        <span class="riesgo-label">Riesgo combinado</span>
        <span class="riesgo-val" :class="`texto-${e.nivel}`">{{ pct(e.riesgo_combinado) }}</span>
      </div>
      <div class="barra">
        <div class="barra-fill" :class="`nivel-${e.nivel}`" :style="{ width: pct(e.riesgo_combinado) }"></div>
      </div>

      <div class="tags">
        <span class="tag" title="Susceptibilidad del terreno (el DÓNDE)">📍 DÓNDE: {{ pct(e.susceptibilidad) }}</span>
        <span class="tag" title="Probabilidad temporal por lluvia (el CUÁNDO)">🕒 CUÁNDO: {{ pct(e.prob_temporal) }}</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.alerta-panel { padding: 0.9rem; display: flex; flex-direction: column; gap: 0.7rem; height: 100%; overflow-y: auto; }
.vacio { color: var(--slate-500); font-size: 0.85rem; }

.reco { border-radius: 10px; padding: 0.6rem 0.7rem; background: var(--slate-50); border-left: 4px solid var(--slate-300); }
.borde-VERDE { border-left-color: var(--verde); }
.borde-AMARILLO { border-left-color: var(--amarillo); }
.borde-ROJO { border-left-color: var(--rojo); background: #fef2f2; }
.reco-head { display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.3rem; }
.reco-label { font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.04em; color: var(--slate-500); font-weight: 700; }
.reco-texto { margin: 0; font-size: 0.84rem; color: var(--slate-700); line-height: 1.35; }

.est-card { border: 1px solid var(--slate-200); border-radius: 10px; padding: 0.6rem 0.7rem; }
.est-top { display: flex; align-items: center; justify-content: space-between; margin-bottom: 0.45rem; }
.est-nombre { font-weight: 700; color: var(--azul-800); }

.riesgo-row { display: flex; align-items: baseline; justify-content: space-between; }
.riesgo-label { font-size: 0.74rem; color: var(--slate-500); }
.riesgo-val { font-size: 1.1rem; font-weight: 800; font-variant-numeric: tabular-nums; }
.barra { height: 7px; background: var(--slate-200); border-radius: 999px; overflow: hidden; margin: 0.3rem 0 0.55rem; }
.barra-fill { height: 100%; border-radius: 999px; transition: width 0.4s ease; }

.tags { display: flex; gap: 0.4rem; flex-wrap: wrap; }
</style>
