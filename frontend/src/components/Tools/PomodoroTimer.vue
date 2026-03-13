<template>
  <div class="bg-white d-flex flex-column h-100 position-relative">
    
    <template v-if="state.viewMode === 'timer'">
      <div class="p-2 border-bottom bg-light text-center small text-truncate">
        <span v-if="state.currentTemplateName" class="badge bg-secondary">{{ state.currentTemplateName }}</span>
        <span v-else class="text-muted">- Custom -</span>
      </div>

      <div class="flex-grow-1 d-flex flex-column align-items-center justify-content-center text-center p-3 position-relative overflow-hidden">
        <div class="tomato-bg-icon"><i class="bi bi-alarm"></i></div>
        
        <div v-if="currentStep" class="position-relative" style="z-index: 2;">
          <div class="badge rounded-pill mb-2 shadow-sm" 
               :class="currentStep.type === 'work' ? 'bg-danger' : 'bg-success'">
            {{ currentStep.type === 'work' ? 'WORK' : 'BREAK' }}
          </div>
          <h5 class="mb-1 text-muted">{{ currentStep.label }}</h5>
          
          <div class="timer-display-main mb-3" :class="currentStep.type === 'work' ? 'text-danger' : 'text-success'">
            {{ formatTime(state.remaining) }}
          </div>
          
          <div class="d-flex justify-content-center gap-2">
            <button class="btn btn-sm btn-primary shadow-sm rounded-pill px-3" @click="toggle">
              <i class="bi" :class="state.isRunning ? 'bi-pause-fill' : 'bi-play-fill'"></i>
            </button>
            <button class="btn btn-sm btn-outline-secondary rounded-pill" @click="skipStep" title="スキップ">
              <i class="bi bi-skip-end-fill"></i>
            </button>
            <button class="btn btn-sm btn-outline-secondary rounded-pill" @click="stopSession" title="停止">
              <i class="bi bi-stop-fill"></i>
            </button>
          </div>
        </div>
        
        <div v-else class="text-muted small">
          <p>リストが空です</p>
          <button class="btn btn-sm btn-outline-primary" @click="state.viewMode = 'list'">設定を開く</button>
        </div>
      </div>

      <div class="p-2 border-top bg-light d-flex justify-content-between align-items-center x-small">
        <div class="form-check form-switch m-0">
          <input class="form-check-input" type="checkbox" v-model="state.autoContinue">
          <label class="form-check-label">Auto</label>
        </div>
        <select class="form-select form-select-sm py-0 ps-1" style="width: 100px; height: 24px; font-size: 0.7rem;" v-model="state.targetTaskId">
          <option :value="null">記録なし</option>
          <option v-for="t in taskStore.filteredTasks" :key="t.id" :value="t.id">{{ t.text }}</option>
        </select>
      </div>
    </template>

    <template v-else>
      <div class="p-2 border-bottom bg-light d-flex gap-1 justify-content-between align-items-center">
        <select class="form-select form-select-sm x-small flex-grow-1" v-model="selectedTemplateId" @change="applyTemplate">
          <option value="" disabled selected>プリセット読込...</option>
          <option v-for="tmpl in savedTemplates" :key="tmpl.id" :value="tmpl.id">{{ tmpl.name }}</option>
        </select>
        <button class="btn btn-xs btn-outline-secondary" @click="saveCurrentTemplate" title="名前を付けて保存"><i class="bi bi-save"></i></button>
        <button class="btn btn-xs btn-outline-danger" @click="deleteTemplate" :disabled="selectedTemplateId === ''" title="削除"><i class="bi bi-trash"></i></button>
      </div>

      <div class="flex-grow-1 overflow-auto custom-scrollbar p-2 bg-white">
        <div v-for="(step, idx) in state.sequence" :key="idx" class="d-flex align-items-center gap-1 mb-1 p-1 border rounded bg-light">
          <span class="badge rounded-pill text-dark border" style="width:20px;">{{ idx + 1 }}</span>
          <select class="form-select form-select-sm py-0 px-1 x-small" v-model="step.type" style="width: 60px;">
            <option value="work">Work</option>
            <option value="break">Break</option>
          </select>
          <input type="number" class="form-control form-control-sm py-0 px-1 text-center x-small" v-model.number="step.duration" style="width: 40px;">
          <span class="x-small">分</span>
          <input type="text" class="form-control form-control-sm py-0 px-1 x-small flex-grow-1" v-model="step.label" placeholder="工程名">
          <button class="btn btn-link text-danger p-0" @click="removeStep(idx)"><i class="bi bi-x"></i></button>
        </div>
        <div class="text-center mt-2">
          <button class="btn btn-xs btn-outline-primary me-2" @click="addStep('work')">+ 作業</button>
          <button class="btn btn-xs btn-outline-success" @click="addStep('break')">+ 休憩</button>
        </div>
      </div>
      
      <div class="p-2 border-top bg-light text-center">
        <button class="btn btn-sm btn-primary w-100" @click="state.viewMode = 'timer'">完了 / タイマーへ</button>
      </div>
    </template>

  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onUnmounted, defineExpose } from 'vue'
import { useTaskStore } from '@/stores/taskStore'
import { apiClient } from '@/api'

const taskStore = useTaskStore()

// --- State ---
const state = reactive({
  targetTaskId: null,
  sequence: [],
  currentStepIndex: -1,
  remaining: 0,
  isRunning: false,
  intervalId: null,
  autoContinue: true,
  isLoop: true,
  accumulatedMinutes: 0,
  sessionStartDate: null,
  currentTemplateName: '',
  viewMode: 'timer' // 'timer' | 'list'
})

// 親コンポーネントから viewMode を切り替えられるように公開
defineExpose({ state })

const currentStep = computed(() => 
  (state.currentStepIndex >= 0 && state.currentStepIndex < state.sequence.length) 
    ? state.sequence[state.currentStepIndex] 
    : null
)

const savedTemplates = ref([])
const selectedTemplateId = ref("")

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

const formatTime = (s) => {
  const min = String(Math.floor(s / 60)).padStart(2,'0')
  const sec = String(s % 60).padStart(2,'0')
  return `${min}:${sec}`
}

// --- Template Actions ---
const loadTemplates = async () => { 
  try { savedTemplates.value = await apiClient.getPomodoroTemplates() } catch(e){ console.error(e) } 
}

const saveCurrentTemplate = async () => {
  const name = prompt("テンプレート名を入力:", "マイ・ポモドーロ")
  if (name) {
    const cleanSeq = state.sequence.map(s => ({ type: s.type, duration: s.duration, label: s.label || '' }))
    try { 
      await apiClient.addPomodoroTemplate(name, cleanSeq)
      await loadTemplates()
      state.currentTemplateName = name
      alert("保存しました") 
    } catch(e){ alert("保存失敗") }
  }
}

const applyTemplate = () => {
  if(selectedTemplateId.value === "") return
  const tmpl = savedTemplates.value.find(t => t.id === selectedTemplateId.value)
  if(tmpl) {
    if(state.isRunning && !confirm("停止して上書きしますか？")) { selectedTemplateId.value=""; return }
    stopSession() 
    state.sequence = JSON.parse(JSON.stringify(tmpl.sequence))
    state.currentTemplateName = tmpl.name
    initStep(false) 
  }
  selectedTemplateId.value = ""
}

const deleteTemplate = async () => {
  if(selectedTemplateId.value === "") return
  if(confirm("削除しますか？")) { 
    try { 
      await apiClient.deletePomodoroTemplate(selectedTemplateId.value)
      await loadTemplates()
      selectedTemplateId.value = "" 
    } catch(e){ alert("削除失敗") } 
  }
}

// --- Sequence Actions ---
const addStep = (type = 'work') => { 
  state.sequence.push({ type, duration: type==='work'?25:5, label: type==='work'?'作業':'休憩' }) 
}
const removeStep = (i) => state.sequence.splice(i, 1)

// --- Timer Logic ---
const initStep = (autoStart) => {
  if (state.sequence.length === 0) return
  if (state.currentStepIndex < 0) state.currentStepIndex = 0
  state.remaining = state.sequence[state.currentStepIndex].duration * 60
  if (autoStart) toggle(true)
}

const toggle = (forceStart = false) => {
  if(!forceStart && state.isRunning) { 
    clearInterval(state.intervalId)
    state.isRunning = false 
  } else {
    if(state.remaining <= 0) return
    if(state.intervalId) clearInterval(state.intervalId)
    state.isRunning = true
    state.intervalId = setInterval(() => {
      state.remaining--
      if(state.remaining <= 0) stepComplete()
    }, 1000)
  }
}

const stopSession = () => { 
  clearInterval(state.intervalId)
  state.isRunning = false
  state.currentStepIndex = 0
  state.accumulatedMinutes = 0
  initStep(false) 
}

const stepComplete = () => {
  clearInterval(state.intervalId)
  state.isRunning = false
  playBeep(880)
  
  if(currentStep.value) {
    state.accumulatedMinutes += currentStep.value.duration
  }
  
  if(state.currentStepIndex < state.sequence.length - 1) { 
    state.currentStepIndex++
    initStep(state.autoContinue) 
  } else { 
    if(state.isLoop) { 
      state.currentStepIndex = 0
      initStep(state.autoContinue) 
    } else { 
      alert("完了！")
      finishSession(true) 
    } 
  }
}

const skipStep = () => {
  clearInterval(state.intervalId)
  state.isRunning = false
  
  if(state.currentStepIndex < state.sequence.length - 1) { 
    state.currentStepIndex++
    initStep(state.autoContinue) 
  } else if(state.isLoop) { 
    state.currentStepIndex = 0
    initStep(state.autoContinue) 
  } else { 
    finishSession(false) 
  }
}

const finishSession = (isComplete, shouldRecord = true) => {
  clearInterval(state.intervalId)
  state.isRunning = false
  
  // 最後のステップが完了していなければ、経過時間分だけ加算（簡易計算）
  if(!isComplete && shouldRecord && currentStep.value && (currentStep.value.duration * 60 - state.remaining >= 60)) {
    state.accumulatedMinutes += Math.floor((currentStep.value.duration * 60 - state.remaining) / 60)
  }
  
  if(shouldRecord && state.accumulatedMinutes > 0 && state.targetTaskId) {
    recordTotalProgress()
  }
  stopSession()
}

const recordTotalProgress = async () => {
  const task = taskStore.tasks.find(t => t.id === state.targetTaskId)
  if(!task) return
  
  const hours = Math.floor((state.accumulatedMinutes / 60) * 10) / 10
  if(hours <= 0) return
  
  const dateStr = (state.sessionStartDate || new Date()).toISOString().split('T')[0]
  const logs = [...(task.daily_hours || [])]
  const idx = logs.findIndex(l => l.date === dateStr)
  
  if(idx !== -1) logs[idx] = { ...logs[idx], hours: Math.round((parseFloat(logs[idx].hours)+hours)*10)/10 }
  else logs.push({ date: dateStr, hours })
  
  await taskStore.saveTask({ ...task, daily_hours: logs })
  alert(`実績 ${hours}h を記録しました`)
}

// --- Init ---
onMounted(() => {
  loadTemplates()
  // 初期シーケンス
  if(state.sequence.length === 0) {
    state.sequence = [{ type: 'work', duration: 25, label: '作業' }, { type: 'break', duration: 5, label: '休憩' }]
  }
  state.currentTemplateName = '標準設定'
  state.currentStepIndex = 0
  initStep(false)
})

onUnmounted(() => { 
  if(state.intervalId) clearInterval(state.intervalId) 
})
</script>

<style scoped>
.x-small { font-size: 0.75rem; }
.btn-xs { padding: 0.1rem 0.4rem; font-size: 0.7rem; }
.custom-scrollbar::-webkit-scrollbar { width: 4px; }
.custom-scrollbar::-webkit-scrollbar-thumb { background-color: rgba(0,0,0,0.2); border-radius: 2px; }

.tomato-bg-icon {
  position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%);
  font-size: 8rem; color: rgba(0,0,0,0.05); pointer-events: none;
}
.timer-display-main {
  font-size: 3rem; font-weight: bold; font-family: 'Arial', sans-serif;
  text-shadow: 2px 2px 0px rgba(0,0,0,0.1);
}
</style>
