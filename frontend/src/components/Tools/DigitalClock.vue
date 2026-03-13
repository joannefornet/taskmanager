<template>
  <div class="p-3 text-center d-flex flex-column h-100">
    <div class="clock-display mb-3 flex-shrink-0">
      <div class="clock-date small text-muted">{{ state.dateStr }}</div>
      <div class="clock-time">{{ state.timeStr }}</div>
    </div>

    <div class="alarm-section mb-3 p-2 rounded flex-shrink-0">
      <div class="d-flex justify-content-between align-items-center mb-1">
        <span class="x-small fw-bold text-white-50">
          <i class="bi bi-bell-fill me-1"></i>Alarm
        </span>
        <div class="form-check form-switch m-0">
          <input class="form-check-input" type="checkbox" v-model="state.alarmEnabled">
        </div>
      </div>
      <input 
        type="time" 
        class="form-control form-control-sm text-center bg-transparent border-0 fw-bold" 
        v-model="state.alarmTime"
      >
    </div>

    <div class="world-clock-section flex-grow-1 d-flex flex-column" style="min-height: 0;">
      <div class="d-flex justify-content-between align-items-center mb-1 border-bottom pb-1 border-secondary flex-shrink-0">
        <span class="x-small fw-bold text-white-50">
          <i class="bi bi-globe me-1"></i>World
        </span>
        <button class="btn btn-xs btn-link p-0 text-white-50" @click="addWorldClock">
          <i class="bi bi-plus-circle"></i>
        </button>
      </div>
      
      <div class="world-clock-list custom-scrollbar flex-grow-1 overflow-auto">
        <div v-for="(wc, idx) in state.worldClocks" :key="idx" class="d-flex justify-content-between align-items-center py-1 border-bottom border-secondary x-small">
          <select class="form-select form-select-sm py-0 px-1 border-0 bg-transparent w-50 x-small" v-model="wc.timezone">
            <option value="America/New_York">New York</option>
            <option value="Europe/London">London</option>
            <option value="Asia/Tokyo">Tokyo</option>
            <option value="Asia/Seoul">Seoul</option>
            <option value="Australia/Sydney">Sydney</option>
            <option value="UTC">UTC</option>
          </select>
          <span class="font-monospace text-light">{{ getWorldTime(wc.timezone) }}</span>
          <button class="btn btn-link text-danger p-0 ms-1" @click="removeWorldClock(idx)">×</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, onMounted, onUnmounted, defineExpose } from 'vue'

const state = reactive({
  dateStr: '',
  timeStr: '',
  alarmTime: '07:00',
  alarmEnabled: false,
  interval: null,
  worldClocks: [{ timezone: 'America/New_York' }]
})

// 親から状態を参照できるように公開
defineExpose({ state })

// --- Helpers ---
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

const updateClock = () => {
  const now = new Date()
  state.dateStr = now.toLocaleDateString()
  state.timeStr = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
  
  // 簡易アラームチェック (毎秒チェック)
  if (state.alarmEnabled) {
    const currentHM = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', hour12: false })
    // 秒が0のタイミングでのみ鳴らす（1分間鳴り続けないように）
    if (currentHM === state.alarmTime && now.getSeconds() === 0) {
      playBeep(880, 1)
      alert(`Alarm: ${state.alarmTime}`)
      state.alarmEnabled = false
    }
  }
}

const getWorldTime = (timezone) => {
  try {
    return new Date().toLocaleTimeString('en-US', { timeZone: timezone, hour: '2-digit', minute: '2-digit', hour12: false })
  } catch {
    return '--:--'
  }
}

const addWorldClock = () => {
  state.worldClocks.push({ timezone: 'UTC' })
}

const removeWorldClock = (idx) => {
  state.worldClocks.splice(idx, 1)
}

onMounted(() => {
  updateClock()
  state.interval = setInterval(updateClock, 1000)
})

onUnmounted(() => {
  if (state.interval) clearInterval(state.interval)
})
</script>

<style scoped>
.x-small { font-size: 0.75rem; }
.btn-xs { padding: 0.1rem 0.4rem; font-size: 0.7rem; }
.custom-scrollbar::-webkit-scrollbar { width: 4px; }
.custom-scrollbar::-webkit-scrollbar-thumb { background-color: rgba(255,255,255,0.2); border-radius: 2px; }

.clock-display {
  background: #000;
  border-radius: 8px;
  padding: 15px;
  border: 2px solid #616161;
  box-shadow: inset 0 0 10px rgba(0,255,0,0.2);
}

.clock-date {
  color: #757575;
  margin-bottom: 2px;
}

.clock-time {
  font-family: 'Orbitron', sans-serif;
  font-size: 2.5rem;
  color: #76ff03;
  text-shadow: 0 0 5px rgba(118, 255, 3, 0.6);
  line-height: 1;
}

.alarm-section {
  background: #333;
  border: 1px solid #424242;
}
.alarm-section input[type="time"] {
  color: #ffeb3b;
}

.world-clock-list select { color: #bdbdbd; }
.world-clock-list select option { background: #333; }
</style>
