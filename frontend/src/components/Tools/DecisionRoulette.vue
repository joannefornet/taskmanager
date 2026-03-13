<template>
  <div class="p-3 d-flex flex-column align-items-center">
    <div class="roulette-wheel-container mb-3 position-relative d-flex align-items-center justify-content-center">
      <div class="wheel-circle" :class="{spinning: isRouletteSpinning}">
        <div class="wheel-segment" v-for="n in 4" :key="n" :style="{transform: `rotate(${n*90}deg)`}"></div>
      </div>
      <div class="wheel-center"></div>
      <div class="wheel-arrow">▼</div>
    </div>

    <div v-if="rouletteResult" class="result-box mb-3 text-success fw-bold animate-pop-in">
      {{ rouletteResult }}
    </div>
    <div v-else class="result-box mb-3 text-muted small">???</div>

    <div class="d-flex gap-2 w-100 mb-2">
      <input type="text" class="form-control form-control-sm" v-model="newRouletteItem" @keyup.enter="addRouletteItem" placeholder="Add option...">
      <button class="btn btn-sm btn-secondary" @click="addRouletteItem">+</button>
    </div>

    <div class="list-group w-100 overflow-auto custom-scrollbar mb-2" style="max-height: 80px;">
      <div v-for="(item, idx) in rouletteItems" :key="idx" class="list-group-item list-group-item-action py-1 px-2 d-flex justify-content-between align-items-center x-small">
        <span class="text-truncate">{{ item }}</span>
        <button class="btn btn-link text-danger p-0" @click="removeRouletteItem(idx)">×</button>
      </div>
    </div>

    <div class="d-flex gap-2 w-100">
      <button class="btn btn-success flex-grow-1 shadow-sm fw-bold" @click="spinRoulette" :disabled="isRouletteSpinning || rouletteItems.length < 1">
        SPIN!
      </button>
      <button class="btn btn-outline-secondary" @click="resetRoulette"><i class="bi bi-arrow-counterclockwise"></i></button>
      <button class="btn btn-outline-secondary" @click="saveRouletteItems" :class="{'btn-warning': !rouletteSaved}"><i class="bi bi-save"></i></button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { apiClient } from '@/api'

// --- Common Helper ---
const playBeep = (freq = 880, duration = 0.5) => {
  try {
    const AudioContext = window.AudioContext || window.webkitAudioContext
    if (!AudioContext) return
    const ctx = new AudioContext()
    const osc = ctx.createOscillator()
    const gain = ctx.createGain()
    osc.frequency.setValueAtTime(freq, ctx.currentTime)
    osc.connect(gain); gain.connect(ctx.destination)
    osc.start(); osc.stop(ctx.currentTime + duration)
  } catch (e) {}
}

// --- State ---
const rouletteItems = ref(['Option 1', 'Option 2'])
const newRouletteItem = ref('')
const isRouletteSpinning = ref(false)
const rouletteResult = ref('')
const rouletteSaved = ref(true)

// --- Actions ---
const addRouletteItem = () => {
  if(newRouletteItem.value.trim()){
    rouletteItems.value.push(newRouletteItem.value.trim())
    newRouletteItem.value = ''
    rouletteSaved.value = false
  }
}

const removeRouletteItem = (i) => {
  rouletteItems.value.splice(i, 1)
  rouletteSaved.value = false
}

const saveRouletteItems = async () => {
  try { 
    await apiClient.saveToolData('roulette', JSON.stringify(rouletteItems.value))
    rouletteSaved.value = true 
  } catch(e){}
}

const spinRoulette = () => {
  if(rouletteItems.value.length === 0) return
  isRouletteSpinning.value = true
  rouletteResult.value = ''
  
  let c = 0
  const max = 20
  const iv = setInterval(() => {
    rouletteResult.value = rouletteItems.value[Math.floor(Math.random() * rouletteItems.value.length)]
    if(++c >= max) { 
      clearInterval(iv)
      isRouletteSpinning.value = false
      playBeep(1200) 
    }
  }, 100)
}

const resetRoulette = () => {
  rouletteResult.value = ''
  isRouletteSpinning.value = false
}

// --- Init ---
onMounted(async () => {
  try { 
    const rData = await apiClient.getToolData('roulette')
    if(rData?.content) rouletteItems.value = JSON.parse(rData.content) 
  } catch(e){}
})
</script>

<style scoped>
.x-small { font-size: 0.75rem; }
.custom-scrollbar::-webkit-scrollbar { width: 4px; }
.custom-scrollbar::-webkit-scrollbar-thumb { background-color: rgba(0,0,0,0.2); border-radius: 2px; }

.wheel-circle {
  width: 120px; height: 120px;
  border-radius: 50%; border: 4px solid #333;
  position: relative; overflow: hidden;
  background: conic-gradient(
    #ff8a80 0deg 90deg, 
    #ffd180 90deg 180deg, 
    #80d8ff 180deg 270deg, 
    #ccff90 270deg 360deg
  );
  transition: transform 0.1s linear;
}
.wheel-circle.spinning { animation: spin 0.2s linear infinite; }
@keyframes spin { 100% { transform: rotate(360deg); } }

.wheel-center {
  position: absolute; width: 16px; height: 16px;
  background: white; border-radius: 50%; border: 2px solid #333;
  z-index: 2;
}
.wheel-arrow {
  position: absolute; top: -10px; color: #333;
  font-size: 1.5rem; z-index: 3; text-shadow: 0 2px 2px rgba(0,0,0,0.3);
}

.result-box {
  background: #333; color: #fff;
  padding: 4px 12px; border-radius: 4px;
  min-width: 100px; text-align: center;
}

.animate-pop-in { animation: popIn 0.3s ease; }
@keyframes popIn { 0% { transform: scale(0); } 80% { transform: scale(1.1); } 100% { transform: scale(1); } }
</style>
