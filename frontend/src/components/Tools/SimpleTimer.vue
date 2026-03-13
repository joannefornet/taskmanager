<template>
  <div class="h-100 d-flex flex-column align-items-center p-3">
    
    <div class="timer-display mb-3">
      <div v-if="state.isRunning || (!state.isInputting && state.remaining > 0)" class="running-time">
        <div class="time-unit">
            <span class="num">{{ formatParts(state.remaining).h }}</span><span class="unit">h</span>
        </div>
        <div class="time-unit">
            <span class="num">{{ formatParts(state.remaining).m }}</span><span class="unit">m</span>
        </div>
        <div class="time-unit">
            <span class="num">{{ formatParts(state.remaining).s }}</span><span class="unit">s</span>
        </div>
      </div>
      
      <div v-else class="input-time">
        <div class="time-unit" :class="{active: hasInput(5,4)}">
            <span class="num">{{ inputParts.h }}</span><span class="unit">h</span>
        </div>
        <div class="time-unit" :class="{active: hasInput(3,2)}">
            <span class="num">{{ inputParts.m }}</span><span class="unit">m</span>
        </div>
        <div class="time-unit" :class="{active: hasInput(1,0)}">
            <span class="num blink-cursor">{{ inputParts.s }}</span><span class="unit">s</span>
        </div>
      </div>
    </div>
    
    <div class="calc-grid">
      <button class="calc-btn" @click="onNum(7)">7</button>
      <button class="calc-btn" @click="onNum(8)">8</button>
      <button class="calc-btn" @click="onNum(9)">9</button>
      
      <button class="calc-btn" @click="onNum(4)">4</button>
      <button class="calc-btn" @click="onNum(5)">5</button>
      <button class="calc-btn" @click="onNum(6)">6</button>
      
      <button class="calc-btn" @click="onNum(1)">1</button>
      <button class="calc-btn" @click="onNum(2)">2</button>
      <button class="calc-btn" @click="onNum(3)">3</button>
      
      <button class="calc-btn btn-red" @click="reset">C</button>
      <button class="calc-btn" @click="onNum(0)">0</button>
      
      <button class="calc-btn btn-yellow" @click="toggle">
        <i class="bi" :class="state.isRunning ? 'bi-pause-fill' : 'bi-play-fill'"></i>
      </button>
    </div>
  </div>
</template>

<script setup>
import { reactive, computed, onUnmounted, defineExpose } from 'vue'

const state = reactive({
  inputStr: '',      // 入力文字列 (最大6桁: HHMMSS)
  isInputting: true,
  initial: 0,
  remaining: 0,
  isRunning: false,
  intervalId: null
})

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

// 秒数を {h, m, s} (文字列) に分解
const formatParts = (s) => {
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  const sec = s % 60
  return {
      h: String(h).padStart(2,'0'),
      m: String(m).padStart(2,'0'),
      s: String(sec).padStart(2,'0')
  }
}

// 入力文字列を HH, MM, SS にパースして表示用オブジェクトを返す
const inputParts = computed(() => {
  // 右詰めゼロ埋め (例: "125" -> "000125" -> 00h 01m 25s)
  const str = state.inputStr.padStart(6, '0')
  return {
      h: str.slice(0, 2),
      m: str.slice(2, 4),
      s: str.slice(4, 6)
  }
})

// 入力がある桁かどうか判定（スタイル用）
const hasInput = (idx1, idx2) => {
    // inputStrの長さに基づいて、その桁が入力済みかを判定
    // 入力は右から埋まる。inputStr="1" なら sの1の位(idx0相当)が埋まる
    const len = state.inputStr.length
    // 必要な桁位置: 秒(1,2文字目), 分(3,4文字目), 時(5,6文字目) ※右から数えて
    // ここでは簡易的に、入力文字数で色を変える
    if (idx1 === 1 || idx2 === 0) return len > 0 // 秒エリアは常に入力対象
    if (idx1 === 3 || idx2 === 2) return len > 2
    if (idx1 === 5 || idx2 === 4) return len > 4
    return false
}

// --- Actions ---
const onNum = (num) => {
  if (state.isRunning) return 
  state.isInputting = true
  if (state.inputStr.length >= 6) return // 最大6桁 (99h 99m 99s)
  
  if (state.inputStr === '0') state.inputStr = String(num)
  else state.inputStr += String(num)
}

const toggle = () => {
  if (state.isRunning) {
    clearInterval(state.intervalId)
    state.isRunning = false
  } else {
    if (state.isInputting) {
      // 確定処理: HHMMSSとして解釈
      const str = state.inputStr.padStart(6, '0')
      const h = parseInt(str.slice(0, 2))
      const m = parseInt(str.slice(2, 4))
      const s = parseInt(str.slice(4, 6))
      
      const totalSec = h * 3600 + m * 60 + s
      
      if (totalSec <= 0) return
      
      state.initial = totalSec
      state.remaining = totalSec
      state.isInputting = false
    }
    
    if (state.remaining <= 0) return

    state.isRunning = true
    state.intervalId = setInterval(() => {
      state.remaining--
      if (state.remaining <= 0) {
        finish()
      }
    }, 1000)
  }
}

const finish = () => {
  clearInterval(state.intervalId)
  state.isRunning = false
  state.inputStr = ''
  state.isInputting = true
  playBeep(1000)
  alert("タイマー終了")
}

const reset = () => {
  clearInterval(state.intervalId)
  state.isRunning = false
  state.inputStr = ''
  state.remaining = 0
  state.isInputting = true
}

onUnmounted(() => {
  if (state.intervalId) clearInterval(state.intervalId)
})
</script>

<style scoped>
/* ディスプレイエリア */
.timer-display {
  background: #263238; /* ダーク背景 */
  color: #eceff1;
  border-radius: 8px;
  padding: 15px 10px;
  width: 100%;
  text-align: center;
  box-shadow: inset 0 2px 5px rgba(0,0,0,0.5);
  font-family: 'Roboto Mono', monospace;
}

.running-time, .input-time {
  display: flex;
  justify-content: center;
  align-items: baseline;
  gap: 8px;
}

.time-unit {
  display: flex; align-items: baseline;
  opacity: 0.4; /* 未入力桁は薄く */
  transition: opacity 0.2s;
}
.time-unit.active { opacity: 1; color: #81d4fa; } /* 入力中は青白く */
.running-time .time-unit { opacity: 1; color: #69f0ae; } /* 実行中は緑 */

.num {
  font-size: 2.2rem;
  font-weight: bold;
  line-height: 1;
}
.unit {
  font-size: 0.9rem;
  margin-left: 2px;
  color: #90a4ae;
}

.blink-cursor {
    animation: blink 1s infinite;
}
@keyframes blink { 50% { opacity: 0.7; } }


/* テンキー */
.calc-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
  width: 100%;
}

.calc-btn {
  border: none;
  border-radius: 8px;
  font-size: 1.2rem;
  font-weight: bold;
  color: white;
  background: #546e7a;
  padding: 12px 0;
  box-shadow: 0 4px 0 #37474f;
  transition: all 0.1s;
}

.calc-btn:active {
  transform: translateY(4px);
  box-shadow: none;
}

.btn-red { background: #e53935; box-shadow: 0 4px 0 #b71c1c; }
.btn-yellow { background: #fdd835; color: #333; box-shadow: 0 4px 0 #f9a825; }
</style>
