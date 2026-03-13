<template>
  <div class="stopwatch-wrapper">
    <div class="watch-body">
      
      <div class="btn-group-top">
        <button class="phys-btn left-btn" @mousedown="triggerLapReset">
            <span class="btn-text">LAP/RESET</span>
        </button>
        <button class="phys-btn right-btn" @mousedown="toggleStartStop" :class="{ 'btn-active': state.isRunning }">
            <span class="btn-text">START/STOP</span>
        </button>
      </div>

      <button class="btn-close-custom" @click="$emit('close')">×</button>

      <div class="lcd-panel">
        <div class="lcd-glass">
            <div class="d-flex justify-content-between px-2 pt-1 border-bottom border-dark border-opacity-10 pb-1">
                <div class="text-start">
                    <span class="lcd-label">SPLIT</span>
                    <div class="lcd-sub-digit">{{ formatTime(state.splitTimeDisplay, true) }}</div>
                </div>
                <div class="text-end">
                    <span class="lcd-label">LAP</span>
                    <div class="lcd-sub-digit">{{ String(state.lapCounter).padStart(3, '0') }}</div>
                </div>
            </div>
            
            <div class="main-display py-2 text-center">
                <div class="main-digit">{{ formatTime(state.mainTimeDisplay, false) }}</div>
            </div>

            <div class="d-flex justify-content-center border-top border-dark border-opacity-10 pt-1">
                <div class="text-center">
                    <span class="lcd-label">CURRENT LAP</span>
                    <div class="lcd-sub-digit">{{ formatTime(state.lapTimeDisplay, true) }}</div>
                </div>
            </div>
        </div>
      </div>

      <div class="brand-logo">SPORTS TIMER</div>
    </div>

    <div class="laps-container" :class="{ show: state.laps.length > 0 && !state.isRunning }">
        <div class="laps-header">
            <span>HISTORY</span>
            <span class="badge bg-secondary rounded-pill">{{ state.laps.length }}</span>
        </div>
        <div class="laps-list custom-scrollbar">
            <div v-for="lap in [...state.laps].reverse()" :key="lap.num" class="lap-item">
                <span class="lap-idx text-muted">#{{ lap.num }}</span>
                <span class="lap-val">{{ formatTime(lap.lap, true) }}</span>
                <span class="lap-split text-muted">/ {{ formatTime(lap.split, true) }}</span>
            </div>
        </div>
    </div>

  </div>
</template>

<script setup>
import { reactive, onUnmounted } from 'vue'

defineEmits(['close'])

const state = reactive({
  isRunning: false,
  startTime: 0,
  lapStartTime: 0,
  mainAccumulated: 0,
  lapAccumulated: 0,
  mainTimeDisplay: 0,
  lapTimeDisplay: 0,
  splitTimeDisplay: 0,
  lapCounter: 0,
  laps: [],
  animationFrameId: null
})

const update = () => {
  const now = performance.now()
  state.mainTimeDisplay = state.mainAccumulated + (now - state.startTime)
  state.lapTimeDisplay = state.lapAccumulated + (now - state.lapStartTime)
  state.animationFrameId = requestAnimationFrame(update)
}

const toggleStartStop = () => {
  if (state.isRunning) {
    cancelAnimationFrame(state.animationFrameId)
    const now = performance.now()
    state.mainAccumulated += now - state.startTime
    state.lapAccumulated += now - state.lapStartTime
    state.isRunning = false
  } else {
    const now = performance.now()
    state.startTime = now
    state.lapStartTime = now
    state.isRunning = true
    if (state.lapCounter === 0) state.lapCounter = 1
    state.animationFrameId = requestAnimationFrame(update)
  }
}

const triggerLapReset = () => {
  if (state.isRunning) {
    const currentSplit = state.mainTimeDisplay
    const currentLap = state.lapTimeDisplay
    state.laps.push({ num: state.lapCounter, split: currentSplit, lap: currentLap })
    state.splitTimeDisplay = currentSplit
    state.lapCounter++
    
    const now = performance.now()
    state.lapStartTime = now
    state.lapAccumulated = 0 
    state.lapTimeDisplay = 0
  } else {
    state.mainAccumulated = 0
    state.lapAccumulated = 0
    state.mainTimeDisplay = 0
    state.lapTimeDisplay = 0
    state.splitTimeDisplay = 0
    state.lapCounter = 0
    state.laps = []
  }
}

const formatTime = (ms, smallFormat = false) => {
  if (ms < 0) ms = 0
  const totalSec = Math.floor(ms / 1000)
  const h = Math.floor(totalSec / 3600)
  const m = Math.floor((totalSec % 3600) / 60)
  const s = totalSec % 60
  const cs = Math.floor((ms % 1000) / 10) 

  const hh = String(h).padStart(totalSec >= 36000 ? 2 : 1, '0')
  const mm = String(m).padStart(2, '0')
  const ss = String(s).padStart(2, '0')
  const ccss = String(cs).padStart(2, '0')

  if (smallFormat) {
    if (h > 0) return `${h}:${mm}'${ss}"${ccss}`
    return `${m}'${ss}"${ccss}`
  } else {
    if (h > 0) return `${hh}:${mm}:${ss}.${ccss}`
    return `${mm}:${ss}.${ccss}`
  }
}

onUnmounted(() => {
  if (state.animationFrameId) cancelAnimationFrame(state.animationFrameId)
})
</script>

<style scoped>
@import url('https://fonts.googleapis.com/css2?family=Roboto+Mono:wght@500;700&display=swap');

.stopwatch-wrapper {
    width: 260px;
    font-family: 'Roboto Mono', monospace;
    position: relative;
    padding-bottom: 20px;
}

/* ボディデザイン (スポーティなストップウォッチ) */
.watch-body {
    width: 100%;
    height: 300px;
    background: #333;
    border-radius: 40px;
    border: 4px solid #1a1a1a;
    box-shadow: 
        0 10px 20px rgba(0,0,0,0.4),
        inset 0 2px 10px rgba(255,255,255,0.1);
    position: relative;
    display: flex; flex-direction: column; align-items: center;
    padding-top: 50px; /* ボタン領域の確保 */
}

/* 上部ボタン */
.btn-group-top {
    position: absolute; top: -15px; width: 100%;
    display: flex; justify-content: space-between; padding: 0 20px;
}
.phys-btn {
    width: 60px; height: 50px;
    background: #444;
    border: none; border-radius: 8px;
    box-shadow: 0 4px 0 #222;
    color: white; font-size: 0.6rem; font-weight: bold;
    cursor: pointer; position: relative;
    transition: all 0.1s;
}
.phys-btn:active { transform: translateY(4px); box-shadow: none; }
.left-btn { background: #555; }
.right-btn { background: #d32f2f; }
.right-btn.btn-active { background: #fbc02d; color: #333; }
.btn-text { position: absolute; top: -18px; width: 100%; left: 0; text-align: center; color: #888; text-shadow: none; }

/* 閉じるボタン */
.btn-close-custom {
    position: absolute; top: 10px; right: 10px;
    background: none; border: none; color: #666; font-size: 1.2rem;
    cursor: pointer; z-index: 10;
}
.btn-close-custom:hover { color: #fff; }

/* 液晶パネル */
.lcd-panel {
    width: 85%; height: 60%;
    background: #222;
    border-radius: 15px;
    padding: 8px;
    box-shadow: inset 0 2px 5px rgba(0,0,0,0.5);
    margin-bottom: 15px;
}
.lcd-glass {
    width: 100%; height: 100%;
    background: #b0c4de; /* 青みがかったグレー液晶 */
    border-radius: 8px;
    box-shadow: inset 0 2px 5px rgba(0,0,0,0.1);
    color: #212529;
    display: flex; flex-direction: column; justify-content: center;
}

.lcd-label { font-size: 0.6rem; font-weight: bold; color: #555; }
.lcd-sub-digit { font-size: 1.1rem; font-weight: bold; line-height: 1.2; }
.main-display { background: rgba(0,0,0,0.03); border-radius: 4px; margin: 4px 0; }
.main-digit { font-size: 2.2rem; font-weight: bold; letter-spacing: -1px; }

.brand-logo {
    color: #666; font-weight: bold; font-size: 0.8rem; letter-spacing: 2px;
}

/* ラップリスト */
.laps-container {
    position: absolute; top: 92%; left: 5%; width: 90%;
    background: #f8f9fa; border: 1px solid #ccc;
    border-radius: 8px;
    box-shadow: 0 5px 15px rgba(0,0,0,0.2);
    max-height: 0; overflow: hidden;
    transition: all 0.3s;
    opacity: 0; z-index: -1;
}
.laps-container.show { max-height: 200px; opacity: 1; z-index: 20; top: 98%; }

.laps-header {
    background: #e9ecef; font-size: 0.75rem; font-weight: bold;
    padding: 5px 10px; display: flex; justify-content: space-between; align-items: center;
}
.laps-list { max-height: 160px; overflow-y: auto; }
.lap-item {
    display: flex; justify-content: space-between; padding: 4px 10px;
    font-size: 0.8rem; border-bottom: 1px solid #eee;
}
.lap-idx { width: 30px; }
.lap-val { font-weight: bold; }

.custom-scrollbar::-webkit-scrollbar { width: 4px; }
.custom-scrollbar::-webkit-scrollbar-thumb { background-color: #ccc; border-radius: 2px; }
</style>
