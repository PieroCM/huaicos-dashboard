<script setup>
import { ref, computed, onMounted } from 'vue'
import { Bar } from 'vue-chartjs'
import { Chart as ChartJS, registerables } from 'chart.js'
import api from '../api'

ChartJS.register(...registerables)

const ESTACIONES = ['Chosica', 'Chaclacayo', 'Lurigancho']
const estacionSel = ref('Chosica')
const dias = ref([])
const umbral = ref(0.07)
const loading = ref(false)
const error = ref(null)

function diaCorto(fecha) {
  const d = new Date(fecha + 'T00:00:00')
  return d.toLocaleDateString('es-PE', { weekday: 'short', day: 'numeric' })
}

async function cargar() {
  loading.value = true
  error.value = null
  try {
    const { data } = await api.get('/pronostico', { params: { estacion: estacionSel.value } })
    dias.value = data?.pronostico || []
    umbral.value = data?.umbral_decision ?? 0.07
  } catch (e) {
    error.value = e?.response?.data?.detail || e?.message || 'Error al cargar el pronóstico.'
    dias.value = []
  } finally {
    loading.value = false
  }
}

const umbralPct = computed(() => +(umbral.value * 100).toFixed(1))

const chartData = computed(() => ({
  labels: dias.value.map((d) => diaCorto(d.fecha)),
  datasets: [
    {
      label: 'Probabilidad (%)',
      data: dias.value.map((d) => +(d.prob_temporal * 100).toFixed(2)),
      backgroundColor: dias.value.map((d) =>
        d.prob_temporal >= umbral.value ? 'rgba(245, 158, 11, 0.85)' : 'rgba(34, 197, 94, 0.8)'
      ),
      borderRadius: 6,
      order: 2,
    },
    {
      type: 'line',
      label: `Umbral de decisión (${umbralPct.value}%)`,
      data: dias.value.map(() => umbralPct.value),
      borderColor: '#ef4444',
      borderWidth: 2,
      borderDash: [6, 4],
      pointRadius: 0,
      fill: false,
      order: 1,
    },
  ],
}))

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: { display: true, position: 'bottom', labels: { boxWidth: 12, font: { size: 11 } } },
    tooltip: {
      callbacks: {
        label: (ctx) => `${ctx.dataset.label}: ${ctx.parsed.y}%`,
      },
    },
  },
  scales: {
    y: {
      beginAtZero: true,
      title: { display: true, text: 'Probabilidad de huaico (%)' },
      ticks: { callback: (v) => `${v}%` },
    },
    x: { grid: { display: false } },
  },
}

onMounted(cargar)
</script>

<template>
  <div class="prono-panel panel">
    <div class="prono-head">
      <div class="panel-titulo" style="margin:0">Pronóstico 7 días</div>
      <select v-model="estacionSel" @change="cargar" class="selector">
        <option v-for="e in ESTACIONES" :key="e" :value="e">{{ e }}</option>
      </select>
    </div>

    <div class="grafico">
      <div v-if="loading" class="estado">Cargando…</div>
      <div v-else-if="error" class="estado err">{{ error }}</div>
      <div v-else-if="!dias.length" class="estado">Sin datos.</div>
      <Bar v-else :data="chartData" :options="chartOptions" />
    </div>

    <p class="nota">
      🗓️ Los huaicos se concentran de <b>enero a abril</b>; <b>marzo</b> es el pico.
      Las barras ámbar superan el umbral de decisión ({{ umbralPct }}%).
    </p>
  </div>
</template>

<style scoped>
.prono-panel { padding: 0.9rem; display: flex; flex-direction: column; height: 100%; gap: 0.6rem; }
.prono-head { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; }
.selector {
  font: inherit;
  font-size: 0.82rem;
  padding: 0.3rem 0.5rem;
  border: 1px solid var(--slate-300);
  border-radius: 8px;
  background: #fff;
  color: var(--azul-800);
  font-weight: 600;
  cursor: pointer;
}
.grafico { flex: 1; min-height: 220px; position: relative; }
.estado { color: var(--slate-500); font-size: 0.85rem; padding: 1rem 0; }
.estado.err { color: var(--rojo); }
.nota { margin: 0; font-size: 0.74rem; color: var(--slate-500); line-height: 1.4; }
</style>
