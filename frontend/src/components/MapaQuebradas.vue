<script setup>
import { onMounted, onBeforeUnmount, ref, watch } from 'vue'
import L from 'leaflet'
import { useRiesgoStore } from '../stores/riesgo'
import { COLORES, ETIQUETA } from '../niveles'

const store = useRiesgoStore()
const contenedor = ref(null)

const CENTRO = [-11.93, -76.70] // Chosica
let map = null
let capaBase = null
let capaLuces = null
let lienzo = null

// Color tenue de la capa base según susceptibilidad (el DÓNDE).
function colorSusc(s) {
  if (s >= 0.6) return '#b91c1c'
  if (s >= 0.4) return '#ea580c'
  if (s >= 0.25) return '#f59e0b'
  if (s >= 0.1) return '#eab308'
  return '#3b82f6'
}

function dibujarBase() {
  if (!map || !store.quebradas) return
  if (capaBase) { capaBase.remove(); capaBase = null }
  capaBase = L.layerGroup()
  for (const f of store.quebradas.features) {
    const [lon, lat] = f.geometry.coordinates
    const s = f.properties?.susceptibilidad ?? 0
    L.circleMarker([lat, lon], {
      renderer: lienzo,
      radius: 3,
      weight: 0,
      fillColor: colorSusc(s),
      fillOpacity: 0.35,
    }).addTo(capaBase)
  }
  capaBase.addTo(map)
}

function popupHtml(p) {
  const pct = (x) => `${(Number(x) * 100).toFixed(1)}%`
  const nombre = p.tipo === 'estacion'
    ? `Estación ${p.estacion_cercana}`
    : `Celda de alerta · ${p.estacion_cercana}`
  return `
    <div class="popup-alerta">
      <h4>${nombre}</h4>
      <div class="fila"><span>Nivel</span><b class="texto-${p.nivel}">${ETIQUETA[p.nivel]} (${p.nivel})</b></div>
      <div class="fila"><span>Susceptibilidad (DÓNDE)</span><b>${pct(p.susceptibilidad)}</b></div>
      <div class="fila"><span>Probabilidad hoy (CUÁNDO)</span><b>${pct(p.prob_temporal)}</b></div>
      <div class="fila"><span>Riesgo combinado</span><b>${pct(p.riesgo_combinado)}</b></div>
      <div class="fila"><span>Lluvia 24h / 72h</span><b>${p.lluvia_24h ?? 0} / ${p.lluvia_72h ?? 0} mm</b></div>
    </div>`
}

function dibujarLuces() {
  if (!map) return
  if (capaLuces) { capaLuces.remove(); capaLuces = null }
  capaLuces = L.layerGroup()
  for (const p of store.puntos) {
    const color = COLORES[p.nivel] || '#94a3b8'
    const esEstacion = p.tipo === 'estacion'
    const marker = L.circleMarker([p.lat, p.lon], {
      radius: esEstacion ? 11 : 8,
      color: '#ffffff',
      weight: 2,
      fillColor: color,
      fillOpacity: 0.95,
      className: p.nivel === 'ROJO' ? 'luz-pulso' : '',
    })
    marker.bindPopup(popupHtml(p))
    if (esEstacion) {
      marker.bindTooltip(p.estacion_cercana, { permanent: true, direction: 'top', offset: [0, -10], className: 'lbl-estacion' })
    }
    marker.addTo(capaLuces)
  }
  capaLuces.addTo(map)
}

onMounted(() => {
  map = L.map(contenedor.value, { center: CENTRO, zoom: 12, zoomControl: true })
  lienzo = L.canvas({ padding: 0.5 })
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '© OpenStreetMap',
    maxZoom: 18,
  }).addTo(map)
  // Asegura el dimensionado correcto del contenedor.
  setTimeout(() => map && map.invalidateSize(), 200)
  dibujarBase()
  dibujarLuces()
})

watch(() => store.quebradas, dibujarBase)
watch(() => store.puntos, dibujarLuces, { deep: true })

onBeforeUnmount(() => {
  if (map) { map.remove(); map = null }
})
</script>

<template>
  <div class="mapa-panel panel">
    <div ref="contenedor" class="mapa"></div>
    <div class="leyenda">
      <div class="leyenda-titulo">Nivel de riesgo</div>
      <div class="leyenda-item"><span class="dot" style="background:#22c55e"></span> Normal</div>
      <div class="leyenda-item"><span class="dot" style="background:#f59e0b"></span> Alerta</div>
      <div class="leyenda-item"><span class="dot pulso" style="background:#ef4444"></span> Emergencia</div>
      <div class="leyenda-sep"></div>
      <div class="leyenda-item peq"><span class="dot" style="background:#3b82f6;opacity:.45"></span> Susceptibilidad base</div>
    </div>
  </div>
</template>

<style scoped>
.mapa-panel {
  position: relative;
  height: 100%;
  width: 100%;
  overflow: hidden;
  padding: 0;
}
.mapa {
  position: absolute;
  inset: 0;
  height: 100%;
  width: 100%;
  z-index: 1;
}
.leyenda {
  position: absolute;
  bottom: 14px;
  left: 14px;
  z-index: 1000;
  background: rgba(255, 255, 255, 0.95);
  border: 1px solid var(--slate-200);
  border-radius: 10px;
  padding: 0.55rem 0.7rem;
  box-shadow: var(--sombra-md);
  font-size: 0.8rem;
}
.leyenda-titulo {
  font-weight: 700;
  font-size: 0.72rem;
  text-transform: uppercase;
  letter-spacing: 0.03em;
  color: var(--slate-500);
  margin-bottom: 0.35rem;
}
.leyenda-item { display: flex; align-items: center; gap: 0.45rem; padding: 0.1rem 0; color: var(--slate-700); }
.leyenda-item.peq { font-size: 0.74rem; }
.leyenda-sep { height: 1px; background: var(--slate-200); margin: 0.4rem 0; }
.dot { width: 12px; height: 12px; border-radius: 50%; display: inline-block; }
.dot.pulso { animation: luz-pulso-anim 1.2s ease-in-out infinite; }
:deep(.lbl-estacion) {
  background: var(--azul-800);
  color: #fff;
  border: none;
  font-weight: 600;
  font-size: 0.7rem;
  padding: 1px 6px;
  border-radius: 6px;
  box-shadow: none;
}
:deep(.lbl-estacion::before) { display: none; }
</style>
