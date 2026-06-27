<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue'
import { useRiesgoStore } from './stores/riesgo'
import { ETIQUETA } from './niveles'
import MapaQuebradas from './components/MapaQuebradas.vue'
import PanelClima from './components/PanelClima.vue'
import PanelAlerta from './components/PanelAlerta.vue'
import Pronostico from './components/Pronostico.vue'

const store = useRiesgoStore()

const ahora = ref(new Date())
let reloj = null

const fechaTexto = () =>
  ahora.value.toLocaleDateString('es-PE', {
    weekday: 'long', year: 'numeric', month: 'long', day: 'numeric',
    timeZone: 'America/Lima',
  })
const horaTexto = () =>
  ahora.value.toLocaleTimeString('es-PE', {
    hour: '2-digit', minute: '2-digit', timeZone: 'America/Lima',
  })

function horaActualizacion() {
  if (!store.ultimaActualizacion) return '—'
  return store.ultimaActualizacion.toLocaleTimeString('es-PE', {
    hour: '2-digit', minute: '2-digit', timeZone: 'America/Lima',
  })
}

onMounted(() => {
  store.iniciarRefresco()
  reloj = setInterval(() => (ahora.value = new Date()), 1000)
})
onBeforeUnmount(() => {
  store.detenerRefresco()
  if (reloj) clearInterval(reloj)
})
</script>

<template>
  <header class="cabecera">
    <div class="marca">
      <div class="escudo">⛰️</div>
      <div>
        <h1>Sistema de Alerta Temprana de Huaicos</h1>
        <p>Lima Este · Huarochirí — Chosica · Chaclacayo · Lurigancho</p>
      </div>
    </div>

    <div class="cab-derecha">
      <div class="fecha">
        <span class="dia">{{ fechaTexto() }}</span>
        <span class="hora">{{ horaTexto() }} <small>(hora Lima)</small></span>
      </div>
      <div class="estado-global" :class="`borde-${store.nivelGlobal}`">
        <span class="estado-label">Estado general</span>
        <span class="badge grande" :class="`nivel-${store.nivelGlobal}`">
          <span class="punto"></span>{{ ETIQUETA[store.nivelGlobal] }}
        </span>
      </div>
    </div>
  </header>

  <div v-if="store.error" class="banner err">
    ⚠️ {{ store.error }}
    <button @click="store.cargarTodo()">Reintentar</button>
  </div>
  <div v-else class="banner info">
    <span :class="{ parpadea: store.loading }">
      {{ store.loading ? 'Actualizando datos…' : `Datos en vivo · actualizado ${horaActualizacion()}` }}
    </span>
    <button v-if="!store.loading" @click="store.cargarTodo()" title="Refrescar ahora">↻</button>
  </div>

  <main class="contenido">
    <section class="franja-clima">
      <PanelClima />
    </section>

    <div class="tres-columnas">
      <aside class="col col-izq"><PanelAlerta /></aside>
      <section class="col col-centro"><MapaQuebradas /></section>
      <aside class="col col-der"><Pronostico /></aside>
    </div>
  </main>
</template>

<style scoped>
.cabecera {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  padding: 0.7rem 1.2rem;
  background: linear-gradient(100deg, var(--azul-900), var(--azul-700));
  color: #fff;
  box-shadow: var(--sombra-md);
  z-index: 5;
}
.marca { display: flex; align-items: center; gap: 0.8rem; }
.escudo {
  font-size: 1.7rem;
  background: rgba(255, 255, 255, 0.12);
  width: 46px; height: 46px;
  display: grid; place-items: center;
  border-radius: 12px;
}
.marca h1 { font-size: 1.15rem; letter-spacing: 0.01em; }
.marca p { margin: 2px 0 0; font-size: 0.78rem; opacity: 0.82; }

.cab-derecha { display: flex; align-items: center; gap: 1.2rem; }
.fecha { text-align: right; display: flex; flex-direction: column; line-height: 1.25; }
.fecha .dia { font-size: 0.8rem; opacity: 0.9; text-transform: capitalize; }
.fecha .hora { font-size: 1.05rem; font-weight: 700; font-variant-numeric: tabular-nums; }
.fecha .hora small { font-size: 0.62rem; font-weight: 500; opacity: 0.7; }

.estado-global {
  display: flex; flex-direction: column; align-items: flex-end; gap: 0.25rem;
  background: rgba(255, 255, 255, 0.1);
  padding: 0.4rem 0.7rem;
  border-radius: 10px;
  border-right: 4px solid var(--slate-300);
}
.estado-global.borde-VERDE { border-right-color: var(--verde); }
.estado-global.borde-AMARILLO { border-right-color: var(--amarillo); }
.estado-global.borde-ROJO { border-right-color: var(--rojo); }
.estado-label { font-size: 0.62rem; text-transform: uppercase; letter-spacing: 0.05em; opacity: 0.8; }
.badge.grande { font-size: 0.9rem; padding: 0.3rem 0.8rem; }

.banner {
  padding: 0.3rem 1.2rem;
  font-size: 0.78rem;
  display: flex; align-items: center; gap: 0.6rem;
}
.banner.info { background: #ecfdf5; color: #065f46; border-bottom: 1px solid #d1fae5; }
.banner.err { background: #fef2f2; color: #991b1b; border-bottom: 1px solid #fecaca; }
.banner button {
  font: inherit; cursor: pointer; border: 1px solid currentColor;
  background: transparent; color: inherit; border-radius: 6px; padding: 0 0.5rem; line-height: 1.6;
}
.parpadea { animation: parp 1s ease-in-out infinite; }
@keyframes parp { 50% { opacity: 0.4; } }

.contenido {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 0.8rem;
  padding: 0.8rem;
}
.franja-clima { flex: 0 0 auto; }

.tres-columnas {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: 320px 1fr 370px;
  gap: 0.8rem;
}
.col { min-height: 0; min-width: 0; }
.col-centro { min-height: 420px; }

@media (max-width: 1100px) {
  .tres-columnas { grid-template-columns: 1fr; grid-auto-rows: min-content; }
  .col-centro { height: 460px; }
  .contenido { overflow-y: auto; }
}
@media (max-width: 760px) {
  .cabecera { flex-direction: column; align-items: flex-start; gap: 0.6rem; }
  .cab-derecha { width: 100%; justify-content: space-between; }
  .marca h1 { font-size: 1rem; }
}
</style>
