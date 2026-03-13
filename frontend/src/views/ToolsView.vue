<template>
  <div class="h-100 d-flex flex-column tools-view-container">
    <div class="view-header flex-shrink-0 d-flex justify-content-between align-items-center mb-0 px-3 py-2 bg-white border-bottom shadow-sm" style="z-index: 100;">
        <h1 class="view-title fs-5 m-0">
            <i class="bi bi-tools text-primary me-2"></i>Desk Tools
        </h1>
        <div class="d-flex align-items-center gap-3">
            <div class="launcher-dock d-flex gap-2">
                <button class="launcher-btn" :class="{active: widgets.timer.visible}" @click="toggleWidget('timer')" title="タイマー">
                    <span class="emoji-icon">⏳</span>
                </button>
                <button class="launcher-btn" :class="{active: widgets.pomo.visible}" @click="toggleWidget('pomo')" title="ポモドーロ">
                    <span class="emoji-icon">🍅</span>
                </button>
                <button class="launcher-btn" :class="{active: widgets.memo.visible}" @click="toggleWidget('memo')" title="メモ帳">
                    <span class="emoji-icon">📝</span>
                </button>
                
                <button class="launcher-btn" @click="addStickyNote" title="付箋を追加">
                    <span class="emoji-icon">🏷️</span>
                </button>

                <button class="launcher-btn" :class="{active: widgets.calc.visible}" @click="toggleWidget('calc')" title="電卓">
                    <span class="emoji-icon">🧮</span>
                </button>
                <button class="launcher-btn" :class="{active: widgets.roulette.visible}" @click="toggleWidget('roulette')" title="ルーレット">
                    <span class="emoji-icon">🎯</span>
                </button>
                
                <div class="vr mx-1"></div>
                
                <button class="launcher-btn" :class="{active: widgets.stopwatch.visible}" @click="toggleWidget('stopwatch')" title="ストップウォッチ">
                    <span class="emoji-icon">⏱️</span>
                </button>
                <button class="launcher-btn" :class="{active: widgets.clock.visible}" @click="toggleWidget('clock')" title="時計・アラーム">
                    <span class="emoji-icon">⏰</span>
                </button>
            </div>
            
            <div class="vr"></div>
            
            <button class="btn btn-sm btn-light text-muted" @click="saveAllLayout" title="配置を保存">
                <i class="bi bi-cloud-upload"></i>
            </button>
            <button class="btn btn-sm btn-light text-muted" @click="resetLayout" title="配置リセット">
                <i class="bi bi-arrow-counterclockwise"></i>
            </button>

            <button class="help-btn" @click="taskStore.openTutorial" title="ガイドを表示">
                <i class="bi bi-question-lg"></i>
            </button>
        </div>
    </div>

    <div class="board-area flex-grow-1 position-relative overflow-hidden" ref="boardRef">
        
        <StickyNotes
            v-for="note in stickyNotes"
            :key="note.id"
            :note="note"
            @update:note="updateNote"
            @delete="deleteNote"
            @activate="bringNoteToFront"
        />

        <WidgetWindow
          v-if="widgets.timer.visible"
          v-model:x="widgets.timer.x"
          v-model:y="widgets.timer.y"
          :z="widgets.timer.z"
          custom-class="style-calculator"
          @activate="bringWidgetToFront('timer')"
        >
          <template #header>
            <div class="d-flex justify-content-end align-items-center pe-2 h-100 w-100">
               <div class="status-lamp" :class="{active: timerRef?.state?.isRunning}"></div>
            </div>
          </template>
          <template #body>
            <SimpleTimer ref="timerRef" />
          </template>
        </WidgetWindow>

        <WidgetWindow
          v-if="widgets.pomo.visible"
          v-model:x="widgets.pomo.x"
          v-model:y="widgets.pomo.y"
          :z="widgets.pomo.z"
          custom-class="style-pomodoro"
          @activate="bringWidgetToFront('pomo')"
        >
          <template #header>
            <div class="d-flex justify-content-between align-items-center px-2 h-100 w-100">
                <span class="fw-bold text-white small"><i class="bi bi-clock-history me-1"></i>Pomodoro</span>
                <div class="d-flex align-items-center">
                    <button class="btn-icon-widget me-2" @click="togglePomoMode">
                        <i class="bi" :class="pomoRef?.state.viewMode === 'timer' ? 'bi-list-ul' : 'bi-clock'"></i>
                    </button>
                    <button class="btn-close-widget" @click="widgets.pomo.visible = false">×</button>
                </div>
            </div>
          </template>
          <template #body>
            <PomodoroTimer ref="pomoRef" />
          </template>
        </WidgetWindow>

        <WidgetWindow
          v-if="widgets.memo.visible"
          v-model:x="widgets.memo.x"
          v-model:y="widgets.memo.y"
          v-model:width="widgets.memo.w"
          v-model:height="widgets.memo.h"
          :z="widgets.memo.z"
          custom-class="style-notebook"
          resizable
          @activate="bringWidgetToFront('memo')"
        >
          <template #header>
            <div class="d-flex align-items-center px-2 pt-2 h-100 w-100">
                <div class="d-flex align-items-center gap-2 flex-grow-1 overflow-hidden ps-2">
                    <span class="fw-bold small text-truncate">{{ memoRef?.state.title || '（未保存）' }}</span>
                </div>
                <div class="d-flex gap-1">
                    <button class="btn btn-xs btn-link text-muted" @click="memoRef?.openMemoSearch()"><i class="bi bi-folder2-open"></i></button>
                    <button class="btn btn-xs btn-link text-muted" @click="memoRef?.saveCurrentMemo()"><i class="bi bi-save"></i></button>
                    <button class="btn btn-xs btn-link text-muted" @click="memoRef?.createNewMemo()"><i class="bi bi-plus-lg"></i></button>
                </div>
            </div>
          </template>
          <template #body>
             <div class="notebook-rings"></div>
             <MemoPad ref="memoRef" />
          </template>
        </WidgetWindow>

        <WidgetWindow
          v-if="widgets.calc.visible"
          v-model:x="widgets.calc.x"
          v-model:y="widgets.calc.y"
          :z="widgets.calc.z"
          custom-class="style-calc"
          @activate="bringWidgetToFront('calc')"
        >
          <template #header>
             <div class="d-flex justify-content-between align-items-center px-2 h-100 w-100">
                <span class="fw-bold text-white small"><i class="bi bi-calculator me-1"></i>Calc</span>
                <button class="btn-close-widget" @click="widgets.calc.visible = false">×</button>
             </div>
          </template>
          <template #body>
             <Calculator />
          </template>
        </WidgetWindow>

        <WidgetWindow
          v-if="widgets.roulette.visible"
          v-model:x="widgets.roulette.x"
          v-model:y="widgets.roulette.y"
          :z="widgets.roulette.z"
          custom-class="style-roulette"
          @activate="bringWidgetToFront('roulette')"
        >
          <template #header>
             <div class="text-center py-1 w-100">
                <span class="badge bg-dark text-warning rounded-pill px-3 border border-warning">DECISION MAKER</span>
             </div>
          </template>
          <template #body>
             <DecisionRoulette />
          </template>
        </WidgetWindow>

        <WidgetWindow
          v-if="widgets.stopwatch.visible"
          v-model:x="widgets.stopwatch.x"
          v-model:y="widgets.stopwatch.y"
          :z="widgets.stopwatch.z"
          custom-class="style-stopwatch"
          :resizable="false"
          @activate="bringWidgetToFront('stopwatch')"
        >
          <template #header>
             <div class="stopwatch-handle-container">
                 <div class="stopwatch-handle-ring"></div>
             </div>
          </template>
          <template #body>
             <Stopwatch @close="widgets.stopwatch.visible = false" />
          </template>
        </WidgetWindow>

        <WidgetWindow
          v-if="widgets.clock.visible"
          v-model:x="widgets.clock.x"
          v-model:y="widgets.clock.y"
          :z="widgets.clock.z"
          custom-class="style-clock"
          @activate="bringWidgetToFront('clock')"
        >
          <template #header>
             <div class="d-flex justify-content-between align-items-center pe-2 h-100 ps-2 w-100">
                <div class="d-flex align-items-center">
                    <div class="status-lamp me-2" :class="{active: clockRef?.state.alarmEnabled}"></div>
                    <span class="fw-bold small" style="color: #bdbdbd;">Digital Clock</span>
                </div>
                <button class="btn-close-widget" @click="widgets.clock.visible = false">×</button>
             </div>
          </template>
          <template #body>
             <DigitalClock ref="clockRef" />
          </template>
        </WidgetWindow>

    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { apiClient } from '@/api'
import { useTaskStore } from '@/stores/taskStore' // Storeをインポート

// コンポーネントインポート
import WidgetWindow from '@/components/Tools/WidgetWindow.vue'
import StickyNotes from '@/components/Tools/StickyNotes.vue'
import SimpleTimer from '@/components/Tools/SimpleTimer.vue'
import PomodoroTimer from '@/components/Tools/PomodoroTimer.vue'
import MemoPad from '@/components/Tools/MemoPad.vue'
import Calculator from '@/components/Tools/Calculator.vue'
import DecisionRoulette from '@/components/Tools/DecisionRoulette.vue'
import Stopwatch from '@/components/Tools/Stopwatch.vue'
import DigitalClock from '@/components/Tools/DigitalClock.vue'

const taskStore = useTaskStore() // Storeの使用定義

const timerRef = ref(null)
const pomoRef = ref(null)
const memoRef = ref(null)
const clockRef = ref(null)

const boardRef = ref(null)
const widgets = reactive({
    timer:    { x: 50,  y: 50,  z: 10, visible: false },
    pomo:     { x: 350, y: 50,  z: 9,  visible: false },
    memo:     { x: 50,  y: 350, z: 8,  visible: false, w: 320, h: 400 },
    calc:     { x: 650, y: 250, z: 8,  visible: false },
    roulette: { x: 400, y: 50,  z: 7,  visible: false },
    stopwatch: { x: 680, y: 50, z: 11, visible: false },
    clock:    { x: 680, y: 550, z: 12, visible: false }
})

const stickyNotes = ref([])

const globalMaxZ = computed(() => {
    const widgetZ = Math.max(...Object.values(widgets).map(w => w.z), 0)
    const noteZ = Math.max(...stickyNotes.value.map(n => n.z || 0), 0)
    return Math.max(widgetZ, noteZ) + 1
})

const toggleWidget = (key) => {
    widgets[key].visible = !widgets[key].visible
    if (widgets[key].visible) bringWidgetToFront(key)
}
const bringWidgetToFront = (key) => { widgets[key].z = globalMaxZ.value }

const addStickyNote = () => {
    stickyNotes.value.push({
        id: Date.now(),
        text: '',
        color: 'yellow',
        x: 100 + (Math.random() * 50),
        y: 100 + (Math.random() * 50),
        z: globalMaxZ.value
    })
    saveStickyNotes()
}
const updateNote = (updatedNote) => { 
    const index = stickyNotes.value.findIndex(n => n.id === updatedNote.id)
    if (index !== -1) {
        stickyNotes.value[index] = updatedNote
        saveStickyNotes() 
    }
}
const deleteNote = (id) => {
    if(confirm("付箋を削除しますか？")) {
        stickyNotes.value = stickyNotes.value.filter(n => n.id !== id)
        saveStickyNotes()
    }
}
const bringNoteToFront = (id) => {
    const note = stickyNotes.value.find(n => n.id === id)
    if(note) {
        note.z = globalMaxZ.value
        saveStickyNotes()
    }
}

const saveAllLayout = async () => {
    try { 
        await apiClient.saveToolData('layout_widgets', JSON.stringify(widgets))
        await saveStickyNotes()
        alert("配置を保存しました") 
    } catch(e) { console.error(e) }
}
const saveStickyNotes = async () => {
    try {
        await apiClient.saveToolData('sticky_notes', JSON.stringify(stickyNotes.value))
    } catch(e) {}
}

const resetLayout = () => {
    if(confirm("配置を初期化しますか？ (付箋は消えません)")) {
        widgets.timer = { x: 50, y: 50, z: 10, visible: false }
        widgets.pomo = { x: 350, y: 50, z: 9, visible: false }
        widgets.memo = { x: 50, y: 350, z: 8, visible: false, w: 320, h: 400 }
        widgets.calc = { x: 650, y: 250, z: 8, visible: false }
        widgets.roulette = { x: 400, y: 50, z: 7, visible: false }
        widgets.stopwatch = { x: 680, y: 50, z: 11, visible: false }
        widgets.clock = { x: 680, y: 550, z: 12, visible: false }
        saveAllLayout()
    }
}

const togglePomoMode = () => {
    if (pomoRef.value?.state) {
        pomoRef.value.state.viewMode = pomoRef.value.state.viewMode === 'timer' ? 'list' : 'timer'
    }
}

onMounted(async () => {
    try { 
        const layoutData = await apiClient.getToolData('layout_widgets')
        if(layoutData?.content) { 
            const savedW = JSON.parse(layoutData.content)
            Object.keys(widgets).forEach(k => { if(savedW[k]) widgets[k] = savedW[k] }) 
        } 
        
        const noteData = await apiClient.getToolData('sticky_notes')
        if(noteData?.content) {
            stickyNotes.value = JSON.parse(noteData.content)
        }
    } catch(e){}
})
</script>

<style scoped>
.tools-view-container { background-color: #f8f9fa; }
.board-area {
    background-color: #f3f3f3;
    background-image: 
        linear-gradient(#e0e0e0 1px, transparent 1px),
        linear-gradient(90deg, #e0e0e0 1px, transparent 1px);
    background-size: 20px 20px;
}

.launcher-dock { background: #f0f0f0; padding: 4px; border-radius: 12px; box-shadow: inset 0 2px 4px rgba(0,0,0,0.1); }
.launcher-btn { border: none; background: white; width: 40px; height: 40px; border-radius: 8px; font-size: 1.2rem; cursor: pointer; transition: transform 0.1s, background-color 0.2s; box-shadow: 0 2px 2px rgba(0,0,0,0.1); display: flex; align-items: center; justify-content: center; }
.launcher-btn:hover { transform: translateY(-2px); }
.launcher-btn.active { background-color: #e6f7ff; border: 2px solid #1890ff; }

.btn-close-widget { background: none; border: none; color: white; font-weight: bold; font-size: 1.2rem; cursor: pointer; }
.btn-icon-widget { background: none; border: none; color: white; font-size: 1rem; cursor: pointer; opacity: 0.8; }
.btn-icon-widget:hover { opacity: 1; }
.text-dark { color: #333 !important; }

:deep(.style-calculator) { background-color: #ff8a80; width: 220px; border: 4px solid #e57373; border-radius: 20px; }
:deep(.style-calculator .widget-header) { height: 30px; } 
.status-lamp { width: 12px; height: 12px; background: #b71c1c; border-radius: 50%; box-shadow: inset 0 2px 2px rgba(0,0,0,0.3); }
.status-lamp.active { background: #ffea00; box-shadow: 0 0 10px #ffea00; }

:deep(.style-pomodoro) { background-color: #ef5350; border: 1px solid #b71c1c; width: 260px; }
:deep(.style-pomodoro .widget-header) { background: #c62828; color: white; height: 32px; }

:deep(.style-notebook) { background-color: #ffffff; min-width: 250px; min-height: 250px; border-radius: 4px; box-shadow: 5px 5px 15px rgba(0,0,0,0.2); border-left: 2px solid #ccc; }
:deep(.style-notebook .widget-header) { border-bottom: 2px solid #eee; height: 32px; }
.notebook-rings { position: absolute; left: 10px; top: 0; bottom: 0; width: 20px; background-image: radial-gradient(circle at center, #333 3px, transparent 4px); background-size: 100% 30px; z-index: 5; pointer-events: none; }
.notebook-rings::after { content: ''; position: absolute; left: 12px; top: 0; bottom: 0; width: 2px; border-left: 2px double #ccc; }

:deep(.style-calc) { background-color: #2c3e50; border-radius: 12px; width: 240px; box-shadow: 0 10px 20px rgba(0,0,0,0.3); }
:deep(.style-calc .widget-header) { background: #34495e; height: 30px; }

:deep(.style-roulette) { background-color: white; border: 4px solid #333; border-radius: 30px; width: 280px; }

:deep(.style-stopwatch) {
    background-color: transparent;
    border: none;
    box-shadow: none;
    width: auto;
    overflow: visible;
}
:deep(.style-stopwatch .widget-header) {
    background: transparent;
    border: none;
    height: 40px;
    display: flex; justify-content: center; align-items: flex-end;
    cursor: grab;
    z-index: 10;
}
:deep(.style-stopwatch .widget-header:active) { cursor: grabbing; }
.stopwatch-handle-container {
    width: 60px; height: 30px;
    background: #333;
    border-radius: 10px 10px 0 0;
    display: flex; justify-content: center;
    position: relative;
    top: 5px;
    box-shadow: inset 0 2px 3px rgba(255,255,255,0.2);
}
.stopwatch-handle-ring {
    width: 40px; height: 30px;
    border: 4px solid #aaa;
    border-radius: 50% 50% 0 0;
    border-bottom: none;
    position: absolute;
    top: -20px;
    z-index: -1;
}

:deep(.style-clock) { background-color: #212121; border: 4px solid #424242; width: 280px; color: #e0e0e0; border-radius: 12px; }
:deep(.style-clock .widget-header) { background: #424242; color: #bdbdbd; height: 30px; }
</style>
