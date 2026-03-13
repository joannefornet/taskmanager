<template>
  <div class="calendar-view-container">
    
    <div class="calendar-left-column">
      
      <div class="calendar-wrapper">
        <div class="view-header px-3 mt-2 border-0 mb-0 pb-2">
            <h1 class="view-title">
                <i class="bi bi-calendar3 text-primary"></i> カレンダー
            </h1>
            
            <div class="d-flex align-items-center gap-3">
                <div class="d-flex align-items-center fw-bold">
                    <button class="btn btn-sm btn-link text-decoration-none fs-5 p-0 me-2" @click="changeMonth(-1)">◀</button>
                    {{ currentYear }}年 {{ currentMonth + 1 }}月
                    <button class="btn btn-sm btn-link text-decoration-none fs-5 p-0 ms-2" @click="changeMonth(1)">▶</button>
                </div>

                <select class="form-select form-select-sm" v-model="activeTag" style="width: auto; min-width: 150px;">
                    <option value="">全てのタスク</option>
                    <option v-for="tag in taskStore.allTags" :key="tag" :value="tag">{{ tag }}</option>
                </select>

                <button class="help-btn" @click="taskStore.openTutorial" title="ガイドを表示">
                    <i class="bi bi-question-lg"></i>
                </button>
            </div>
        </div>
        
        <div class="calendar-header-row">
            <div v-for="(day, i) in ['日','月','火','水','木','金','土']" :key="day" 
                 :class="{'text-danger': i===0, 'text-primary': i===6}">
                 {{ day }}
            </div>
        </div>
        <div class="calendar-body-grid">
            <div v-for="(cell, i) in calendarCells" :key="i" 
                 class="calendar-cell day-cell position-relative"
                 :class="{
                    'bg-light opacity-50': !cell.isCurrentMonth,
                    'border border-2 border-primary': cell.isToday,
                    'bg-danger bg-opacity-10': cell.isHoliday,
                    'cursor-pointer': true
                 }"
                 @click="openDayModal(cell.date)"
            >
                <div class="d-flex justify-content-between px-1">
                    <span class="fw-bold small" :class="{'text-danger': cell.isHoliday}">{{ cell.date.getDate() }}</span>
                    <span v-if="cell.holidayName" class="holiday-label" :title="cell.holidayName">{{ cell.holidayName }}</span>
                </div>
                
                <div class="d-flex flex-column gap-1 p-1 overflow-hidden" style="margin-bottom: 24px;">
                    <div v-for="evt in cell.events" :key="evt.id" 
                         class="event-badge text-truncate" 
                         :class="`border-start border-3 border-${evt.color || 'blue'}`">
                        <i class="bi bi-pin-angle-fill me-1"></i>{{ evt.title }}
                    </div>

                    <div v-for="(stats, name) in cell.summaries" :key="name" 
                         class="badge text-start text-truncate position-relative task-summary-badge" 
                         :style="{backgroundColor: getTagColor(name)}">
                        {{ name }} {{ stats.done }}/{{ stats.total }}
                        <div class="progress-mini-bar" :style="{width: (stats.done / stats.total * 100) + '%'}"></div>
                    </div>
                </div>

                <div class="other-users-icons">
                    <div v-for="u in cell.otherUsers" :key="u.user_id" 
                         class="other-user-icon-wrapper"
                         @mouseenter="showTooltip($event, u)"
                         @mouseleave="hideTooltip">
                        <UserIcon :user="u.user_info" :size="24" class="shadow-sm border border-white" />
                        <span class="count-badge" v-if="u.tasks.length > 1">{{ u.tasks.length }}</span>
                    </div>
                </div>
            </div>
        </div>
      </div>

      <div class="progress-dashboard-area d-flex align-items-stretch">
        
        <div class="dashboard-section border-end d-flex align-items-center justify-content-center gap-3" style="flex: 1; width: 0;">
            <div class="chart-container-wrapper flex-shrink-0" style="width: 110px; height: 110px;">
                <canvas ref="progressChartCanvas"></canvas>
                <div class="chart-center-text" style="font-size: 0.7rem;">
                    <div>進捗 {{ metrics.progressRate }}%</div>
                    <div>稼働 {{ metrics.operatingRate }}%</div>
                </div>
            </div>
            <div class="small lh-sm text-nowrap">
                <div class="mb-1"><span class="text-white-50 d-inline-block w-50px">開始:</span> <span class="fw-bold">{{ dateInfo.start }}</span></div>
                <div class="mb-1"><span class="text-white-50 d-inline-block w-50px">経過:</span> <span class="fw-bold">{{ dateInfo.elapsed }}</span></div>
                <div class="mb-1"><span class="text-white-50 d-inline-block w-50px">〆切:</span> <span class="fw-bold">{{ dateInfo.end }}</span></div>
                <div class="border-top border-secondary pt-1 mt-1">
                    <span class="text-white-50">完了予定:</span><br>
                    <span class="fw-bold" :class="{'text-danger': metrics.isDelayed}">{{ metrics.predictedEndDate }}</span>
                </div>
            </div>
        </div>

        <div class="dashboard-section border-end d-flex flex-column overflow-hidden px-3 py-2" style="flex: 1; width: 0;">
            <div class="d-flex justify-content-between align-items-center mb-2 flex-shrink-0">
                <div class="text-white-50 small fw-bold" style="letter-spacing: 1px;">TODAY'S TASKS</div>
                <div class="d-flex align-items-baseline gap-1">
                    <span class="fw-bold fs-5">{{ dailyTaskMetrics.todayDone }}</span>
                    <span class="text-white-50 small">/ {{ dailyTaskMetrics.todayTotal }}</span>
                </div>
            </div>
            
            <div class="flex-grow-1 overflow-auto pe-1 custom-scrollbar w-100">
                <div v-if="dailyTaskMetrics.taskGroups.length === 0" class="text-center text-white-50 small mt-4">
                    今日のタスクはありません
                </div>
                <ul class="list-unstyled mb-0 small" v-else>
                    <li v-for="group in dailyTaskMetrics.taskGroups" :key="group.name" class="d-flex justify-content-between align-items-center mb-1 border-bottom border-secondary border-opacity-25 pb-1">
                        <div class="d-flex align-items-center gap-2 text-truncate">
                            <i class="bi" :class="group.done === group.total ? 'bi-check-circle-fill text-success' : 'bi-circle text-white-50'"></i>
                            <span class="text-truncate">{{ group.name }}</span>
                        </div>
                        <div class="font-monospace ms-2 flex-shrink-0">
                            <span :class="{'text-success fw-bold': group.done === group.total}">{{ group.done }}</span>
                            <span class="text-white-50">/{{ group.total }}</span>
                        </div>
                    </li>
                </ul>
            </div>

            <div v-if="dailyTaskMetrics.isTodayComplete" class="text-center mt-1 flex-shrink-0">
                <span class="badge bg-success shadow-sm w-100"><i class="bi bi-check-lg"></i> COMPLETE!</span>
            </div>
            <div v-else class="text-end mt-1 flex-shrink-0">
                <span class="text-white-50 x-small">Tomorrow: <span class="fw-bold text-white">{{ dailyTaskMetrics.tmrTotal }}</span> tasks</span>
            </div>
        </div>

        <div class="dashboard-section d-flex flex-column align-items-end pe-4" style="flex: 1; width: 0; height: 100%;">
            
            <template v-if="currentSettings.target_end_date">
                <div class="digital-clock-display mt-1 d-flex flex-column justify-content-between w-100 h-100 pb-2">
                    <div class="d-flex align-items-start justify-content-end flex-grow-1" style="position: relative;">
                        <span class="progress-deadline-label me-3 text-nowrap pt-3" style="font-size: 0.9rem; color: rgba(255,255,255,0.7); font-family: var(--font-family); font-weight: normal; margin-top: 10px;">
                            〆切まで残り
                        </span>
                        <span class="digital-num days-part flicker-effect">{{ countdownData.day }}</span>
                    </div>
                    <div class="time-row d-flex align-items-center justify-content-end flicker-effect mb-1">
                        <span class="digital-num time-part time-unit">{{ countdownData.h }}</span>
                        <span class="digital-num time-part time-colon">:</span>
                        <span class="digital-num time-part time-unit">{{ countdownData.m }}</span>
                        <span class="digital-num time-part time-colon">:</span>
                        <span class="digital-num time-part time-unit">{{ countdownData.s }}</span>
                    </div>
                </div>

                <div v-if="metrics.isDelayed" class="badge bg-danger blinking-badge position-absolute" style="bottom: 10px; right: 280px;">
                    <i class="bi bi-exclamation-triangle-fill"></i> DELAYED
                </div>
            </template>

            <template v-else>
                <div class="h-100 d-flex flex-column justify-content-center align-items-end">
                    <div class="text-muted opacity-50 text-end" style="font-family: 'Orbitron', monospace; letter-spacing: 2px;">
                        <div>NO DEADLINE</div>
                        <div style="font-size: 0.8rem;">SETTING</div>
                    </div>
                </div>
            </template>
        </div>
      </div>
    </div>

    <div class="calendar-right-column">
        <div class="d-flex gap-2">
            <button class="btn btn-primary flex-grow-1 shadow-sm btn-sm" @click="openSettingsModal">
                <i class="bi bi-gear-fill me-1"></i> 設定変更 / 再計算
            </button>
        </div>

        <div class="task-list-card">
            <div class="p-2 border-bottom bg-light fw-bold small">
                <i class="bi bi-list-check me-1"></i> 現在のタスク状況
            </div>
            <div class="p-0 overflow-auto flex-grow-1">
                <table class="table table-sm table-hover mb-0 process-table">
                    <thead class="table-light sticky-top">
                        <tr>
                            <th class="ps-3">工程名</th>
                            <th class="text-center" width="50">完了</th>
                            <th class="text-center" width="50">全体</th>
                            <th class="text-center" width="50">率</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr v-for="proc in processStats" :key="proc.name">
                            <td class="ps-3">
                                <div>{{ proc.name }}</div>
                                <div class="custom-progress">
                                    <div class="custom-progress-bar" :style="{width: proc.rate + '%'}"></div>
                                </div>
                            </td>
                            <td class="text-center">{{ proc.done }}</td>
                            <td class="text-center">{{ proc.total }}</td>
                            <td class="text-center small">{{ proc.rate }}%</td>
                        </tr>
                        <tr v-if="processStats.length === 0">
                            <td colspan="4" class="text-center text-muted py-4">データがありません</td>
                        </tr>
                    </tbody>
                </table>
            </div>
        </div>
    </div>

    <div class="modal fade" id="dayTaskModal" tabindex="-1" aria-hidden="true" ref="dayModalRef">
        <div class="modal-dialog modal-xl modal-dialog-centered">
            <div class="modal-content shadow-lg">
                <div class="modal-header bg-primary text-white">
                    <h5 class="modal-title fw-bold">
                        <i class="bi bi-calendar-event me-2"></i>{{ selectedDateStr }} の詳細
                    </h5>
                    <button type="button" class="btn-close btn-close-white" data-bs-dismiss="modal" aria-label="Close"></button>
                </div>
                <div class="modal-body p-0 d-flex flex-column" style="max-height: 70vh;">
                    
                    <ul class="nav nav-tabs nav-fill bg-light px-2 pt-2 border-bottom">
                        <li class="nav-item">
                            <button class="nav-link" :class="{active: activeTab === 'tasks'}" @click="activeTab = 'tasks'">
                                <i class="bi bi-list-task me-1"></i>予定タスク ({{ dayTasks.length }})
                            </button>
                        </li>
                        <li class="nav-item">
                            <button class="nav-link" :class="{active: activeTab === 'events'}" @click="activeTab = 'events'">
                                <i class="bi bi-pin-angle-fill me-1"></i>イベント・メモ ({{ currentDayEvents.length }})
                            </button>
                        </li>
                    </ul>

                    <div class="flex-grow-1 overflow-auto">
                        <div v-if="activeTab === 'tasks'" class="p-0">
                            <div v-if="dayTasks.length === 0" class="p-5 text-center text-muted">
                                <i class="bi bi-emoji-smile fs-1 d-block mb-2"></i>
                                この日の予定タスクはありません
                            </div>
                            <table v-else class="table table-hover align-middle mb-0">
                                <thead class="table-light small">
                                    <tr>
                                        <th class="ps-3">担当者</th>
                                        <th>タスク名 / 工程</th>
                                        <th style="width: 140px;">ステータス</th>
                                        <th style="width: 160px;">実績工数(h)</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <tr v-for="task in dayTasks" :key="task.id" 
                                        :class="{'bg-light opacity-75': !isMyTask(task)}">
                                        <td class="ps-3" style="width: 180px;">
                                            <div class="d-flex align-items-center gap-2">
                                                <UserIcon :user="getUserById(task.assignee_id)" :size="28" />
                                                <div class="d-flex flex-column" style="min-width: 0;">
                                                    <span class="small fw-bold text-truncate" style="max-width: 120px;">
                                                        {{ task.assignee || '未割り当て' }}
                                                    </span>
                                                    <span v-if="!isMyTask(task)" class="badge bg-secondary x-small py-0" style="width: fit-content;">その他</span>
                                                </div>
                                            </div>
                                        </td>
                                        <td>
                                            <div class="fw-bold">{{ task.text }}</div>
                                            <div class="small text-muted">
                                                {{ task.process_name || '未分類' }} 
                                                <span v-if="task.tags" class="badge bg-secondary ms-1">{{ task.tags }}</span>
                                            </div>
                                        </td>
                                        <td>
                                            <select class="form-select form-select-sm" 
                                                    :value="task.status" 
                                                    @change="updateTaskStatus(task, $event.target.value)"
                                                    :disabled="!isMyTask(task)"
                                                    :class="{
                                                        'text-primary fw-bold': task.status === 'doing',
                                                        'text-success fw-bold': task.status === 'done'
                                                    }">
                                                <option value="todo">未着手</option>
                                                <option value="doing">進行中</option>
                                                <option value="done">完了</option>
                                            </select>
                                        </td>
                                        <td>
                                            <div class="input-group input-group-sm">
                                                <input type="number" class="form-control" 
                                                       min="0" step="0.5"
                                                       v-model.number="editingHours[task.id]"
                                                       placeholder="0"
                                                       :disabled="!isMyTask(task)">
                                                <button class="btn btn-outline-primary" type="button" 
                                                        @click="saveTaskHours(task)"
                                                        :disabled="!isMyTask(task)">
                                                    <i class="bi bi-save"></i>
                                                </button>
                                            </div>
                                        </td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>

                        <div v-if="activeTab === 'events'" class="p-3">
                            <div class="card mb-3 bg-light border-dashed">
                                <div class="card-body p-3">
                                    <h6 class="fw-bold small mb-2 text-primary"><i class="bi bi-plus-circle me-1"></i>新しいイベントを追加</h6>
                                    <div class="row g-2">
                                        <div class="col-8">
                                            <input type="text" class="form-control form-control-sm" v-model="newEvent.title" placeholder="タイトル (例: 通院, 飲み会)">
                                        </div>
                                        <div class="col-4">
                                            <select class="form-select form-select-sm" v-model="newEvent.color">
                                                <option value="blue">青 (通常)</option>
                                                <option value="success">緑 (健康)</option>
                                                <option value="danger">赤 (重要)</option>
                                                <option value="warning">黄 (注意)</option>
                                                <option value="purple">紫 (趣味)</option>
                                            </select>
                                        </div>
                                        <div class="col-10">
                                            <input type="text" class="form-control form-control-sm" v-model="newEvent.description" placeholder="詳細メモ (任意)">
                                        </div>
                                        <div class="col-2">
                                            <button class="btn btn-primary btn-sm w-100" @click="saveEvent" :disabled="!newEvent.title">
                                                追加
                                            </button>
                                        </div>
                                    </div>
                                </div>
                            </div>

                            <div class="list-group">
                                <div v-for="evt in currentDayEvents" :key="evt.id" 
                                     class="list-group-item d-flex justify-content-between align-items-center p-3 border-start border-4"
                                     :class="`border-${evt.color || 'blue'}`">
                                    <div>
                                        <div class="fw-bold">{{ evt.title }}</div>
                                        <div class="small text-muted" v-if="evt.description">{{ evt.description }}</div>
                                    </div>
                                    <button class="btn btn-sm btn-link text-danger p-0" @click="deleteEvent(evt.id)">
                                        <i class="bi bi-trash"></i>
                                    </button>
                                </div>
                                <div v-if="currentDayEvents.length === 0" class="text-center text-muted py-4 small">
                                    登録されたイベントはありません
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
                <div class="modal-footer bg-light">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">閉じる</button>
                </div>
            </div>
        </div>
    </div>

    <div v-if="tooltip.visible" 
         class="custom-tooltip-card"
         :style="{ top: tooltip.y + 'px', left: tooltip.x + 'px' }">
        <div class="tooltip-header">
            <UserIcon :user="tooltip.user" :size="20" class="me-2" />
            <span class="fw-bold">{{ tooltip.user.display_name }}</span>
        </div>
        <div class="tooltip-body">
            <div v-for="task in tooltip.tasks" :key="task.id" class="tooltip-task-row">
                <span class="task-status-dot" :class="task.status === 'done' ? 'bg-success' : 'bg-secondary'"></span>
                <span class="task-name text-truncate">{{ task.text }}</span>
                <span class="task-status-text" :class="task.status === 'done' ? 'text-success' : 'text-muted'">
                    ({{ task.status === 'done' ? '済' : '未' }})
                </span>
            </div>
        </div>
    </div>

    <CalendarSettingsModal 
        ref="settingsModal" 
        :all-tags="taskStore.allTags" 
        :is-dark-mode="isDarkMode"
        :initial-settings="currentSettings"
        @recalculate="onRecalculate"
    />

  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch, nextTick, onUnmounted, reactive } from 'vue'
import { useTaskStore } from '@/stores/taskStore'
import { useAuthStore } from '@/stores/authStore'
import { apiClient } from '@/api'
import Chart from 'chart.js/auto'
import { Modal } from 'bootstrap'
import CalendarSettingsModal from '@/components/Calendar/CalendarSettingsModal.vue'
import UserIcon from '@/components/Common/UserIcon.vue'

const taskStore = useTaskStore()
const authStore = useAuthStore()
const settingsModal = ref(null)
const isDarkMode = ref(document.body.classList.contains('dark-mode'))

const currentYear = ref(new Date().getFullYear())
const currentMonth = ref(new Date().getMonth())
const activeTag = ref('')
const calendarEvents = ref([])
const holidaysData = ref({}) 

const now = ref(new Date())
let timerInterval = null

const dayModalRef = ref(null)
let dayModalInstance = null
const selectedDateStr = ref('')
const activeTab = ref('tasks') 
const editingHours = ref({}) 

const newEvent = reactive({
    title: '',
    description: '',
    color: 'blue'
})

// --- ツールチップ管理 ---
const tooltip = reactive({
    visible: false,
    x: 0,
    y: 0,
    user: null,
    tasks: []
})

// ツールチップ表示: アイコンの位置を基準に表示座標を計算
const showTooltip = (event, userData) => {
    const rect = event.currentTarget.getBoundingClientRect();
    tooltip.user = userData.user_info;
    tooltip.tasks = userData.tasks;
    
    // アイコンの右上あたりに表示
    tooltip.x = rect.right + 10;
    tooltip.y = rect.top - 10;
    
    // 画面からはみ出る場合の簡易補正（右端など）
    if (tooltip.x + 250 > window.innerWidth) {
        tooltip.x = rect.left - 260; // 左側に出す
    }
    
    tooltip.visible = true;
}

// ツールチップ非表示
const hideTooltip = () => {
    tooltip.visible = false;
}

// ヘルパー: ユーザーIDからユーザー情報を取得
const getUserById = (userId) => {
    return taskStore.users.find(u => u.user_id === userId) || { display_name: userId }
}

// ヘルパー: 自分のタスクか判定
const isMyTask = (task) => {
    if (!authStore.user) return false
    return task.assignee_id === authStore.user.user_id
}

const currentSettings = computed(() => {
    const settingsList = taskStore.settings || []
    if (activeTag.value) {
        return settingsList.find(s => s.tag === activeTag.value) || { tag: activeTag.value }
    }
    return {}
})

const countdownData = computed(() => {
    if (!currentSettings.value.target_end_date) {
        return { day: '--', h: '--', m: '--', s: '--' }
    }
    
    const targetDate = new Date(`${currentSettings.value.target_end_date}T23:59:59+09:00`)
    const diff = targetDate - now.value

    if (diff <= 0) {
        return { day: '00', h: '00', m: '00', s: '00' }
    }

    const d = Math.floor(diff / (1000 * 60 * 60 * 24))
    const h = Math.floor((diff % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60))
    const m = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60))
    const s = Math.floor((diff % (1000 * 60)) / 1000)

    return {
        day: String(d).padStart(2, '0'),
        h: String(h).padStart(2, '0'),
        m: String(m).padStart(2, '0'),
        s: String(s).padStart(2, '0')
    }
})

const formatDate = (d) => {
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

const dateInfo = computed(() => {
    const sStr = currentSettings.value.target_start_date
    let elapsed = '-'
    if (sStr) {
        const start = new Date(sStr)
        const diff = now.value - start
        if (diff >= 0) {
            const days = Math.floor(diff / (1000 * 60 * 60 * 24))
            elapsed = `${days + 1}日目`
        } else {
            elapsed = '開始前'
        }
    }
    return {
        start: sStr || '未設定',
        end: currentSettings.value.target_end_date || '未設定',
        elapsed
    }
})

const dailyTaskMetrics = computed(() => {
    let tasks = taskStore.tasks
    if (activeTag.value) {
        tasks = tasks.filter(t => t.tags === activeTag.value)
    }
    const todayStr = formatDate(now.value)
    const tmr = new Date(now.value); tmr.setDate(tmr.getDate() + 1)
    const tmrStr = formatDate(tmr)

    const todayTasks = tasks.filter(t => t.start_date === todayStr)
    const todayTotal = todayTasks.length
    const todayDone = todayTasks.filter(t => t.status === 'done').length
    
    const groups = {}
    todayTasks.forEach(t => {
        const key = t.process_name || t.text
        if (!groups[key]) groups[key] = { name: key, done: 0, total: 0 }
        groups[key].total++
        if (t.status === 'done') groups[key].done++
    })
    
    return {
        taskGroups: Object.values(groups).sort((a, b) => a.name.localeCompare(b.name)),
        todayTotal, todayDone,
        isTodayComplete: todayTotal > 0 && todayTotal === todayDone,
        tmrTotal: tasks.filter(t => t.start_date === tmrStr).length
    }
})

const processStats = computed(() => {
    let tasks = taskStore.tasks
    if (activeTag.value) tasks = tasks.filter(t => t.tags === activeTag.value)
    
    const statsMap = {}
    tasks.forEach(t => {
        const pName = t.process_name || '未分類'
        if (!statsMap[pName]) {
            statsMap[pName] = { name: pName, total: 0, done: 0, order: t.process_order || 999 }
        }
        statsMap[pName].total++
        if (t.status === 'done') statsMap[pName].done++
    })
    
    return Object.values(statsMap).sort((a,b) => a.order - b.order)
        .map(p => ({ ...p, rate: p.total ? Math.round((p.done / p.total) * 100) : 0 }))
})

const metrics = computed(() => {
    let tasks = taskStore.tasks
    if (activeTag.value) tasks = tasks.filter(t => t.tags === activeTag.value)
    if (tasks.length === 0) return { progressRate: 0, operatingRate: 0, predictedEndDate: '-', isDelayed: false }

    const totalHours = tasks.reduce((sum, t) => sum + (t.estimated_hours || 1), 0)
    const doneHours = tasks.filter(t => t.status === 'done').reduce((sum, t) => sum + (t.estimated_hours || 1), 0)
    const progressRate = totalHours ? Math.round((doneHours / totalHours) * 100) : 0

    const today = new Date(); today.setHours(23, 59, 59, 999)
    const plannedHours = tasks.filter(t => t.start_date && new Date(t.start_date) <= today)
        .reduce((sum, t) => sum + (t.estimated_hours || 1), 0)
    const operatingRate = plannedHours ? Math.round((doneHours / plannedHours) * 100) : 0

    const sortedTasks = [...tasks].sort((a,b) => (a.start_date || '') < (b.start_date || '') ? 1 : -1)
    const predictedEndDate = sortedTasks[0]?.start_date || '-'

    let isDelayed = false
    if (currentSettings.value.target_end_date && predictedEndDate !== '-') {
        isDelayed = new Date(predictedEndDate) > new Date(currentSettings.value.target_end_date)
    }

    return { progressRate, operatingRate, predictedEndDate, isDelayed }
})

const progressChartCanvas = ref(null)
let chartInstance = null

const renderChart = () => {
    if (!progressChartCanvas.value) return
    if (chartInstance) chartInstance.destroy()
    chartInstance = new Chart(progressChartCanvas.value, {
        type: 'doughnut',
        data: {
            datasets: [
                { data: [metrics.value.progressRate, 100 - metrics.value.progressRate], backgroundColor: ['#0d6efd', '#2c3038'], borderWidth: 0 },
                { data: [Math.min(100, metrics.value.operatingRate), Math.max(0, 100 - metrics.value.operatingRate)], backgroundColor: [metrics.value.operatingRate >= 100 ? '#198754' : '#fd7e14', '#2c3038'], borderWidth: 0, weight: 0.6 }
            ]
        },
        options: { responsive: true, maintainAspectRatio: false, cutout: '60%', plugins: { legend: { display: false }, tooltip: { enabled: false } } }
    })
}

const updateChart = () => {
    if(!chartInstance) { renderChart(); return; }
    chartInstance.data.datasets[0].data = [metrics.value.progressRate, 100 - metrics.value.progressRate]
    chartInstance.data.datasets[1].data = [Math.min(100, metrics.value.operatingRate), Math.max(0, 100 - metrics.value.operatingRate)]
    chartInstance.data.datasets[1].backgroundColor = [metrics.value.operatingRate >= 100 ? '#198754' : '#fd7e14', '#2c3038']
    chartInstance.update()
}

watch(metrics, updateChart, { deep: true })

const changeMonth = (delta) => {
    let m = currentMonth.value + delta
    let y = currentYear.value
    if (m > 11) { m = 0; y++; } else if (m < 0) { m = 11; y--; }
    currentMonth.value = m; currentYear.value = y
}

const calendarCells = computed(() => {
    const cells = []
    const firstDay = new Date(currentYear.value, currentMonth.value, 1)
    const lastDay = new Date(currentYear.value, currentMonth.value + 1, 0)
    const startPadding = firstDay.getDay()
    
    for (let i = 0; i < startPadding; i++) {
        const d = new Date(firstDay); d.setDate(d.getDate() - (startPadding - i));
        cells.push(createCellData(d, false))
    }
    for (let d = 1; d <= lastDay.getDate(); d++) {
        cells.push(createCellData(new Date(currentYear.value, currentMonth.value, d), true))
    }
    while (cells.length % 7 !== 0) {
        const d = new Date(cells[cells.length - 1].date); d.setDate(d.getDate() + 1);
        cells.push(createCellData(d, false))
    }
    return cells
})

const createCellData = (date, isCurrentMonth) => {
    const dateStr = formatDate(date)
    const todayStr = formatDate(new Date())
    
    let isHoliday = date.getDay() === 0 || date.getDay() === 6
    let holidayName = holidaysData.value[dateStr] || null
    if (holidayName) isHoliday = true

    const allRests = [
        ...(currentSettings.value.rest_days ? currentSettings.value.rest_days.split(',') : []),
        ...(currentSettings.value.job_rest_days ? currentSettings.value.job_rest_days.split(',') : [])
    ].map(s => s.trim())
    
    const md = `${date.getMonth()+1}/${date.getDate()}`
    if (allRests.includes(dateStr) || allRests.includes(md)) isHoliday = true

    const summaries = {}
    const otherTasksMap = {} // userId -> [tasks]
    const myId = authStore.user ? authStore.user.user_id : null

    let tasks = taskStore.tasks.filter(t => t.start_date === dateStr)
    if (activeTag.value) tasks = tasks.filter(t => t.tags === activeTag.value)
    
    tasks.forEach(t => {
        if (t.assignee_id === myId) {
            const name = t.process_name || t.text.split('-')[0]
            if (!summaries[name]) summaries[name] = { total: 0, done: 0 }
            summaries[name].total++; 
            if (t.status === 'done') summaries[name].done++
        } else {
            const uid = t.assignee_id || 'unassigned'
            if (!otherTasksMap[uid]) otherTasksMap[uid] = []
            otherTasksMap[uid].push(t)
        }
    })

    const otherUsers = Object.keys(otherTasksMap).map(uid => ({
        user_id: uid,
        user_info: getUserById(uid),
        tasks: otherTasksMap[uid]
    }))

    const events = calendarEvents.value.filter(e => e.event_date === dateStr)

    return { 
        date, 
        isCurrentMonth, 
        isToday: dateStr === todayStr, 
        isHoliday, 
        holidayName, 
        summaries,
        otherUsers, 
        events 
    }
}

const getTagColor = (name) => {
    let hash = 0; for (let i = 0; i < name.length; i++) hash = name.charCodeAt(i) + ((hash << 5) - hash);
    const c = (hash & 0x00FFFFFF).toString(16).toUpperCase();
    return '#' + "00000".substring(0, 6 - c.length) + c;
}

const openSettingsModal = () => {
    settingsModal.value.show(currentSettings.value, processStats.value.map(p => ({
        name: p.name, count: p.total, hours: 0, order: p.order
    }))) 
}

const onRecalculate = async ({ settings, processes }) => {
    try {
        await apiClient.updateSchedule({ settings, processes })
        await taskStore.fetchData()
        activeTag.value = settings.tag; alert("再計算が完了しました")
    } catch(e) { alert("エラー: " + e.message) }
}

const fetchEvents = async () => {
    try { calendarEvents.value = await apiClient.getCalendarEvents() } catch(e) { console.error(e) }
}

const fetchHolidays = async () => {
    try { holidaysData.value = await apiClient.getHolidays() } catch(e) { console.error(e) }
}

const saveEvent = async () => {
    if (!newEvent.title) return
    try {
        await apiClient.saveCalendarEvent({
            event_date: selectedDateStr.value,
            title: newEvent.title,
            description: newEvent.description,
            color: newEvent.color
        })
        newEvent.title = ''; newEvent.description = ''; newEvent.color = 'blue'
        await fetchEvents()
    } catch(e) { alert("保存失敗") }
}

const deleteEvent = async (id) => {
    if (!confirm("削除しますか？")) return
    try {
        await apiClient.deleteCalendarEvent(id)
        await fetchEvents()
    } catch(e) { alert("削除失敗") }
}

const currentDayEvents = computed(() => {
    return calendarEvents.value.filter(e => e.event_date === selectedDateStr.value)
})

const openDayModal = (date) => {
    selectedDateStr.value = formatDate(date)
    activeTab.value = 'tasks'
    editingHours.value = {}
    dayTasks.value.forEach(task => {
        const log = (task.daily_hours || []).find(h => h.date === selectedDateStr.value)
        editingHours.value[task.id] = log ? log.hours : 0
    })
    if (!dayModalInstance) dayModalInstance = new Modal(dayModalRef.value)
    dayModalInstance.show()
}

const dayTasks = computed(() => {
    if (!selectedDateStr.value) return []
    const targetDate = selectedDateStr.value
    return taskStore.tasks.filter(t => {
        if (activeTag.value && t.tags !== activeTag.value) return false
        if (!t.start_date) return false
        if (!t.duration || t.duration <= 1) return t.start_date === targetDate
        const start = new Date(t.start_date); const end = new Date(start)
        end.setDate(end.getDate() + (t.duration - 1))
        const current = new Date(targetDate)
        start.setHours(0,0,0,0); end.setHours(0,0,0,0); current.setHours(0,0,0,0)
        return current >= start && current <= end
    }).sort((a,b) => (a.process_order || 0) - (b.process_order || 0))
})

const updateTaskStatus = async (task, newStatus) => {
    const updatedTask = { ...task, status: newStatus }
    updatedTask.progress = newStatus === 'done' ? 1 : (newStatus === 'doing' ? 0.5 : 0)
    await taskStore.saveTask(updatedTask)
}

const saveTaskHours = async (task) => {
    const hours = parseFloat(editingHours.value[task.id])
    if (isNaN(hours) || hours < 0) { alert("有効な数値を入力してください"); return }
    const logs = [...(task.daily_hours || [])]
    const idx = logs.findIndex(h => h.date === selectedDateStr.value)
    if (hours === 0) { if (idx !== -1) logs.splice(idx, 1) }
    else { if (idx !== -1) logs[idx].hours = hours; else logs.push({ date: selectedDateStr.value, hours }) }
    await taskStore.saveTask({ ...task, daily_hours: logs })
    alert("実績を保存しました")
}

onMounted(async () => {
    if(taskStore.tasks.length === 0) await taskStore.fetchData()
    await fetchEvents()
    await fetchHolidays() 
    timerInterval = setInterval(() => { now.value = new Date() }, 1000)
    nextTick(renderChart)
})

onUnmounted(() => { if (timerInterval) clearInterval(timerInterval) })
</script>

<style scoped>
.day-cell {
    min-height: 100px !important;
}

.event-badge {
    font-size: 0.75rem;
    padding: 2px 6px;
    background: rgba(255, 255, 255, 0.8);
    border-radius: 0 4px 4px 0;
    margin-bottom: 1px;
    font-weight: 500;
}

.holiday-label {
    font-size: 0.65rem;
    color: #dc3545;
    background: rgba(220, 53, 69, 0.1);
    padding: 1px 4px;
    border-radius: 4px;
    max-width: 70%;
    text-overflow: ellipsis;
    white-space: nowrap;
    overflow: hidden;
}

.task-summary-badge {
    font-size: 0.7rem;
    font-weight: normal;
    padding: 2px 4px;
    overflow: hidden;
}

/* 他ユーザーアイコン群のスタイル */
.other-users-icons {
    position: absolute;
    bottom: 4px;
    right: 4px;
    display: flex;
    flex-wrap: wrap;
    justify-content: flex-end;
    gap: 2px;
    max-width: 80%; /* 幅制限 */
}
.other-user-icon-wrapper {
    position: relative;
    cursor: pointer;
    transition: transform 0.2s;
}
.other-user-icon-wrapper:hover {
    transform: scale(1.2);
    z-index: 10;
}
.count-badge {
    position: absolute;
    top: -4px;
    right: -4px;
    background-color: #dc3545;
    color: white;
    font-size: 0.55rem;
    padding: 1px 3px;
    border-radius: 4px;
    line-height: 1;
    border: 1px solid white;
}

.progress-mini-bar {
    position: absolute;
    bottom: 0;
    left: 0;
    height: 2px;
    background: rgba(255, 255, 255, 0.7);
}

.border-dashed { border-style: dashed !important; }

/* 24風 デジタル時計スタイル */
.digital-clock-display { font-family: 'Orbitron', monospace; font-weight: 700; line-height: 1; font-variant-numeric: tabular-nums; }
.flicker-effect { animation: flicker 4s infinite; color: #ffc107; text-shadow: 0 0 5px rgba(255, 193, 7, 0.8), 0 0 10px rgba(255, 193, 7, 0.5); }
@keyframes flicker { 0%, 18%, 22%, 25%, 53%, 57%, 100% { opacity: 1; } 20%, 24%, 55% { opacity: 0.9; } }
.digital-num { font-size: 4.2rem; letter-spacing: 2px; }
.days-part { font-size: 8rem; line-height: 0.85; margin-bottom: -10px; }
.time-part { font-size: 3.5rem; }
.time-unit { display: inline-block; width: 1.6em; text-align: center; }
.time-colon { display: inline-block; width: 0.4em; text-align: center; position: relative; top: -2px; }
.blinking-badge { animation: blink 1.5s linear infinite; }
@keyframes blink { 0% { opacity: 1; } 50% { opacity: 0.4; } 100% { opacity: 1; } }

.custom-scrollbar::-webkit-scrollbar { width: 6px; }
.custom-scrollbar::-webkit-scrollbar-thumb { background-color: rgba(255, 255, 255, 0.3); border-radius: 3px; }
.cursor-pointer { cursor: pointer; transition: background-color 0.2s; }
.cursor-pointer:hover { background-color: rgba(13, 110, 253, 0.1) !important; }

.border-blue { border-color: #0d6efd !important; }
.border-success { border-color: #198754 !important; }
.border-danger { border-color: #dc3545 !important; }
.border-warning { border-color: #ffc107 !important; }
.border-purple { border-color: #6f42c1 !important; }

/* カスタムツールチップ用スタイル */
.custom-tooltip-card {
    position: fixed;
    z-index: 9999;
    background: rgba(33, 37, 41, 0.95); /* ダーク背景 */
    color: #fff;
    border-radius: 8px;
    padding: 12px;
    box-shadow: 0 4px 12px rgba(0,0,0,0.3);
    min-width: 200px;
    max-width: 300px;
    pointer-events: none; /* マウスイベントを透過させてちらつき防止 */
    font-size: 0.85rem;
    backdrop-filter: blur(4px);
    border: 1px solid rgba(255,255,255,0.1);
    animation: fadeInTooltip 0.2s ease-out;
}

@keyframes fadeInTooltip {
    from { opacity: 0; transform: translateY(5px); }
    to { opacity: 1; transform: translateY(0); }
}

.tooltip-header {
    display: flex;
    align-items: center;
    border-bottom: 1px solid rgba(255,255,255,0.2);
    padding-bottom: 8px;
    margin-bottom: 8px;
}

.tooltip-task-row {
    display: flex;
    align-items: center;
    margin-bottom: 4px;
    line-height: 1.3;
}

.task-status-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    margin-right: 6px;
    flex-shrink: 0;
}

.task-name {
    flex-grow: 1;
    margin-right: 8px;
}

.task-status-text {
    font-size: 0.75rem;
    white-space: nowrap;
    font-weight: bold;
}

@media (max-width: 2560px) {
    .days-part { font-size: 6.5rem; }
    .time-part { font-size: 2.8rem; }
}
</style>
