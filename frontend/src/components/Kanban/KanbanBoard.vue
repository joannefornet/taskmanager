<template>
  <div class="kanban-board" 
       :key="boardKey"
       :style="{ gridTemplateColumns: `repeat(${activeColumns.length}, 1fr)` }">
    
    <div class="kanban-column" v-for="status in activeColumns" :key="status">
      <div class="column-header">
        <div class="d-flex align-items-center gap-2">
            <h6 class="fw-bold mb-0">{{ statusLabels[status] }}</h6>
            
            <select v-if="status === 'done'" 
                    class="form-select form-select-sm py-0 px-1 ms-1 text-muted border-0 bg-transparent" 
                    style="width: auto; font-size: 0.8rem; cursor: pointer;"
                    v-model="taskStore.filters.doneRange"
                    @click.stop
                    title="表示期間を選択 (デフォルト: 1ヶ月)"
            >
                <option value="1m">1ヶ月</option>
                <option value="3m">3ヶ月</option>
                <option value="6m">半年</option>
                <option value="1y">1年</option>
                <option value="all">全期間</option>
            </select>
        </div>

        <button class="btn btn-sm btn-link p-0 text-secondary" @click="openModal({ status })">
           <i class="bi bi-plus-lg"></i>
        </button>
      </div>
      
      <div class="tasks-container" :data-status="status" ref="containers">
        
        <div v-if="status === 'doing' && taskStore.isEmpty" class="doing-empty-hint">
            <div class="roadmap-visual"></div>
            <div class="roadmap-text">
                <div class="roadmap-title">ロードマップ</div>
                <div class="roadmap-desc">
                    「TODO」からタスクを移して、<br>
                    今やることに集中しましょう。
                </div>
            </div>
        </div>

        <template v-for="item in getKanbanItems(status)" :key="item.isGroup ? item.id : item.task.id">
            
            <div v-if="item.isGroup" 
                 class="card group-card mb-2 shadow-sm" 
                 :class="{'border-primary bg-light': !isDarkMode, 'border-primary bg-dark text-white': isDarkMode, 'select-mode': isSelectMode}"
                 @click="!isSelectMode && openGroupTasksModal(item.tag)">
                <div class="card-body p-2 position-relative cursor-pointer">
                    <div class="d-flex justify-content-between align-items-start mb-1">
                        <h6 class="card-title fs-6 mb-0 text-primary fw-bold text-truncate pe-2">
                            <i class="bi bi-tags-fill me-1"></i>{{ item.tag }}
                        </h6>
                        <button class="btn btn-sm btn-link text-danger p-0 flex-shrink-0" 
                                @click.stop="deleteGroupTasks(item.tag)" 
                                title="このグループのタスクを一括削除">
                            <i class="bi bi-trash"></i>
                        </button>
                    </div>

                    <div class="small text-muted mb-1 d-flex justify-content-between">
                        <span>{{ statusLabels[status] }}</span>
                        <span>{{ item.tasks.length }} 件</span>
                    </div>
                    <div class="progress" style="height: 5px;">
                        <div class="progress-bar bg-primary" :style="{ width: (item.doneCount / item.totalCount * 100) + '%' }"></div>
                    </div>
                </div>
            </div>

            <TaskCard 
              v-else
              :task="item.task" 
              :data-id="item.task.id"
              :is-select-mode="isSelectMode"
              :is-selected="selectedTaskIds.includes(item.task.id)"
              @click="handleTaskClick(item.task)"
              @duplicate="handleDuplicate"
            />
        </template>
      </div>
    </div>

    <div class="modal fade" id="workLogModal" tabindex="-1" ref="workLogModalRef" data-bs-backdrop="static" data-bs-keyboard="false">
      <div class="modal-dialog modal-dialog-centered">
        <div class="modal-content" :class="{'bg-dark text-white': isDarkMode}">
          <div class="modal-header">
            <h5 class="modal-title">工数実績の登録</h5>
          </div>
          <div class="modal-body">
            <p class="small text-muted mb-3">タスク完了お疲れ様でした！これまでの作業時間を記録しましょう。</p>
            <div class="mb-3">
              <label class="form-label small fw-bold border-bottom w-100">日次作業時間 (h)</label>
              <div class="overflow-auto custom-scrollbar px-1" style="max-height: 250px;">
                <div v-for="(entry, index) in tempDailyHours" :key="index" class="d-flex mb-2 gap-2 align-items-center">
                    <span class="me-auto small" :class="{'text-primary fw-bold': isToday(entry.date)}">
                        {{ entry.date }} <span v-if="isToday(entry.date)" class="badge bg-primary ms-1" style="font-size: 0.6rem;">今日</span>
                    </span>
                    <input type="number" class="form-control form-control-sm" style="width: 80px;" v-model.number="entry.hours" step="0.5" min="0" placeholder="0">
                    <span class="small">h</span>
                    <button type="button" class="btn btn-outline-danger btn-sm py-0" @click="removeLog(index)" title="この行を削除"><i class="bi bi-x"></i></button>
                </div>
              </div>
              
              <div class="input-group input-group-sm mt-3 pt-2 border-top">
                  <input type="date" class="form-control" v-model="newLogDate">
                  <input type="number" class="form-control" placeholder="h" v-model.number="newLogHours" step="0.5" min="0">
                  <button type="button" class="btn btn-outline-primary" @click="addLog">個別追加</button>
              </div>
            </div>
          </div>
          <div class="modal-footer d-flex justify-content-between">
            <button type="button" class="btn btn-link text-secondary text-decoration-none" @click="handleCancel">キャンセル</button>
            <div>
                <button type="button" class="btn btn-secondary me-2" @click="handleSkip">SKIP (移動のみ)</button>
                <button type="button" class="btn btn-primary" @click="handleRegister">実績を保存して完了</button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="modal fade" id="groupTasksModal" tabindex="-1" ref="groupTasksModalRef">
        <div class="modal-dialog modal-xl modal-dialog-centered">
            <div class="modal-content" :class="{'bg-dark text-white': isDarkMode}">
                <div class="modal-header bg-primary text-white">
                    <h5 class="modal-title"><i class="bi bi-tags-fill me-2"></i>{{ selectedGroupTag }} のタスク一覧</h5>
                    <button type="button" class="btn-close btn-close-white" @click="closeGroupModal"></button>
                </div>
                <div class="modal-body p-0 custom-scrollbar group-modal-body" style="max-height: 70vh; overflow-y: auto; overflow-x: visible;">
                    <table class="table table-hover align-middle mb-0 text-center small" :class="{'table-dark': isDarkMode}">
                        <thead class="sticky-top" :class="isDarkMode ? 'table-dark' : 'table-light'" style="z-index: 10;">
                            <tr>
                                <th width="60">完了</th>
                                <th class="text-start">タスク名</th>
                                <th>担当者</th>
                                <th>ステータス</th>
                                <th width="300">実績記録 (日付 / 時間)</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr v-for="task in groupTasksList" :key="task.id" :class="{'bg-light opacity-75': task.status === 'done' && !isDarkMode, 'opacity-50': task.status === 'done' && isDarkMode}">
                                <td>
                                    <input type="checkbox" class="form-check-input" style="transform: scale(1.2);"
                                           :checked="task.status === 'done'" 
                                           @change="toggleGroupTaskStatus(task)">
                                </td>
                                <td class="text-start fw-bold" :class="{'text-decoration-line-through text-muted': task.status === 'done'}">
                                    {{ task.text }}
                                    <div class="x-small fw-normal text-muted mt-1" v-if="task.start_date">
                                        予定日: {{ task.start_date }}
                                    </div>
                                </td>
                                <td>{{ task.assignee || '-' }}</td>
                                <td>
                                    <span class="badge" :class="statusBadgeClass(task.status)">{{ task.status.toUpperCase() }}</span>
                                </td>
                                <td>
                                    <div class="d-flex align-items-center gap-1 justify-content-center mb-1">
                                        <input type="date" class="form-control form-control-sm" style="width: 120px;"
                                               v-model="taskDailyDate[task.id]">
                                        <input type="number" class="form-control form-control-sm" style="width: 60px;"
                                               v-model.number="taskDailyHours[task.id]" 
                                               step="0.5" min="0" placeholder="h">
                                        <button class="btn btn-sm btn-primary py-0 px-2" @click="saveGroupTaskDailyLog(task)" title="登録・上書き更新">
                                            <i class="bi bi-save"></i>
                                        </button>
                                    </div>

                                    <div class="d-flex flex-wrap gap-1 justify-content-center mb-2 px-1">
                                        <span v-for="(log, index) in (task.daily_hours || [])" :key="index" 
                                              class="badge d-flex align-items-center cursor-pointer log-badge shadow-sm"
                                              :class="isDarkMode ? 'bg-secondary text-light' : 'bg-white text-dark border'"
                                              title="クリックで編集"
                                              @click="editDailyLog(task.id, log)">
                                            {{ log.date.slice(5) }} ({{ log.hours }}h)
                                            <i class="bi bi-x text-danger ms-1 delete-log-icon" @click.stop="deleteDailyLog(task, index)" title="削除"></i>
                                        </span>
                                    </div>

                                    <div class="time-tooltip-wrapper x-small text-muted position-relative d-inline-block">
                                        <span class="border-bottom border-dashed cursor-help">
                                            累計: {{ calcTotalHours(task) }}h / 予定: {{ task.estimated_hours || 0 }}h
                                        </span>
                                        <div class="time-tooltip shadow-lg">
                                            <div class="fw-bold mb-2 border-bottom pb-1 text-white d-flex align-items-center gap-2">
                                                <i class="bi bi-clock-history text-info"></i> 稼働履歴
                                            </div>
                                            <div v-if="!task.daily_hours || task.daily_hours.length === 0" class="text-white-50 text-center py-2">
                                                記録なし
                                            </div>
                                            <div v-else class="d-flex flex-column gap-1">
                                                <div v-for="log in task.daily_hours" :key="log.date" class="d-flex justify-content-between align-items-center">
                                                    <span class="text-info">{{ log.date }}</span>
                                                    <span class="fw-bold text-white fs-6">{{ parseFloat(log.hours).toFixed(1) }} <span class="x-small text-white-50">h</span></span>
                                                </div>
                                            </div>
                                            <div class="mt-2 text-end border-top pt-2 border-secondary">
                                                <span class="fw-bold text-white fs-6">Total: <span class="text-success">{{ calcTotalHours(task) }}</span> h</span>
                                            </div>
                                        </div>
                                    </div>
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>

  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch, nextTick, onUnmounted, defineExpose } from 'vue'
import TaskCard from './TaskCard.vue'
import Sortable from 'sortablejs'
import { useTaskStore } from '@/stores/taskStore'
import { Modal } from 'bootstrap'

const props = defineProps(['tasks', 'showDone'])
const emit = defineEmits(['update:selectionCount'])

const taskStore = useTaskStore()

const statusLabels = { todo: 'TODO', doing: 'DOING', done: 'DONE' }
const containers = ref([])
const boardKey = ref(0)
const sortableInstances = []
const isDarkMode = ref(document.body.classList.contains('dark-mode'))

// --- 選択モード関連 ---
const isSelectMode = ref(false)
const selectedTaskIds = ref([])

// --- 実績登録モーダル関連 ---
const workLogModalRef = ref(null)
let workLogModalInstance = null
const targetTaskId = ref(null)
const pendingStatus = ref(null)
const tempDailyHours = ref([])
const newLogDate = ref('')
const newLogHours = ref(0)

// --- 自動生成グループモーダル関連 ---
const groupTasksModalRef = ref(null)
let groupTasksModalInstance = null
const selectedGroupTag = ref('')
const taskDailyDate = ref({})
const taskDailyHours = ref({})

const activeColumns = computed(() => {
    return props.showDone ? ['todo', 'doing', 'done'] : ['todo', 'doing'];
})

const getTasksByStatus = (status) => {
  let tasks = [];
  if (status === 'done') {
    tasks = props.tasks.filter(t => t.status === 'done' || t.status === 'withdraw')
  } else {
    tasks = props.tasks.filter(t => (t.status || 'todo') === status)
  }
  return tasks;
}

const getKanbanItems = (status) => {
    const rawTasks = getTasksByStatus(status);
    const items = [];
    const groupMap = {};

    const autoGenTags = (taskStore.settings || []).map(s => s.tag);

    rawTasks.forEach(task => {
        if (task.tags && autoGenTags.includes(task.tags)) {
            if (!groupMap[task.tags]) {
                groupMap[task.tags] = {
                    id: `group-${task.tags}-${status}`,
                    isGroup: true,
                    tag: task.tags,
                    status: status,
                    tasks: [],
                    doneCount: 0,
                    totalCount: taskStore.tasks.filter(t => t.tags === task.tags).length,
                    sort_order: task.sort_order || 0
                };
                items.push(groupMap[task.tags]);
            }
            groupMap[task.tags].tasks.push(task);
            
            groupMap[task.tags].doneCount = taskStore.tasks.filter(t => t.tags === task.tags && t.status === 'done').length;
        } else {
            items.push({
                id: `task-${task.id}`,
                isGroup: false,
                task: task,
                sort_order: task.sort_order || 0
            });
        }
    });

    return items.sort((a, b) => (a.sort_order || 0) - (b.sort_order || 0));
}

const openModal = (taskOrDefaults) => {
    if (taskOrDefaults.id) {
        taskStore.openModal(taskOrDefaults)
    } else {
        taskStore.openModal(null, taskOrDefaults)
    }
}

const toggleSelectMode = () => {
    isSelectMode.value = !isSelectMode.value
    selectedTaskIds.value = []
    emit('update:selectionCount', 0)
    nextTick(() => initSortable())
}

const bulkDelete = async () => {
    if (selectedTaskIds.value.length === 0) return
    await taskStore.deleteTasks(selectedTaskIds.value)
    selectedTaskIds.value = []
    emit('update:selectionCount', 0)
    isSelectMode.value = false
    nextTick(() => initSortable())
}

defineExpose({
    toggleSelectMode,
    bulkDelete,
    isSelectMode,
    selectedTaskIds
})

const handleTaskClick = (task) => {
    if (isSelectMode.value) {
        if (selectedTaskIds.value.includes(task.id)) {
            selectedTaskIds.value = selectedTaskIds.value.filter(i => i !== task.id)
        } else {
            selectedTaskIds.value.push(task.id)
        }
        emit('update:selectionCount', selectedTaskIds.value.length)
    } else {
        openModal(task)
    }
}

const handleDuplicate = async (task) => {
    if(confirm(`「${task.text}」を複製しますか？`)) {
        await taskStore.duplicateTask(task.id)
    }
}

const deleteGroupTasks = async (tag) => {
    if (!confirm(`タグ「${tag}」のすべてのタスクを削除しますか？`)) return;
    const taskIds = taskStore.tasks.filter(t => t.tags === tag).map(t => t.id);
    if (taskIds.length > 0) {
        await taskStore.deleteTasks(taskIds);
    }
}

const openGroupTasksModal = (tag) => {
    selectedGroupTag.value = tag
    const todayStr = new Date().toISOString().split('T')[0]
    taskStore.tasks.forEach(t => {
        if (t.tags === tag) {
            if (!taskDailyDate.value[t.id]) {
                taskDailyDate.value[t.id] = todayStr
            }
            if (taskDailyHours.value[t.id] === undefined) {
                taskDailyHours.value[t.id] = ''
            }
        }
    })

    if (!groupTasksModalInstance) groupTasksModalInstance = new Modal(groupTasksModalRef.value)
    groupTasksModalInstance.show()
}

const closeGroupModal = () => {
    if (groupTasksModalInstance) groupTasksModalInstance.hide()
}

const groupTasksList = computed(() => {
    if (!selectedGroupTag.value) return []
    return taskStore.tasks.filter(t => t.tags === selectedGroupTag.value)
        .sort((a,b) => {
            const orderDiff = (a.process_order || 0) - (b.process_order || 0);
            if (orderDiff !== 0) return orderDiff;
            
            const getSerialNum = (text) => {
                const match = text.match(/-(\d+)$/);
                return match ? parseInt(match[1], 10) : 0;
            };
            
            return getSerialNum(a.text) - getSerialNum(b.text);
        })
})

const toggleGroupTaskStatus = async (task) => {
    const newStatus = task.status === 'done' ? 'todo' : 'done'
    const updated = { ...task, status: newStatus }
    updated.progress = newStatus === 'done' ? 1 : 0
    await taskStore.saveTask(updated)
}

const saveGroupTaskDailyLog = async (task) => {
    const date = taskDailyDate.value[task.id]
    const hours = parseFloat(taskDailyHours.value[task.id])
    if (!date || isNaN(hours) || hours <= 0) {
        alert("有効な日付と時間を入力してください")
        return
    }
    
    const logs = task.daily_hours ? [...task.daily_hours] : []
    const idx = logs.findIndex(l => l.date === date)
    
    if (idx !== -1) {
        logs[idx].hours = Math.round(hours * 10) / 10
    } else {
        logs.push({ date, hours: Math.round(hours * 10) / 10 })
        logs.sort((a, b) => a.date.localeCompare(b.date))
    }
    
    await taskStore.saveTask({ ...task, daily_hours: logs })
    taskDailyHours.value[task.id] = ''
}

const editDailyLog = (taskId, log) => {
    taskDailyDate.value[taskId] = log.date;
    taskDailyHours.value[taskId] = log.hours;
}

const deleteDailyLog = async (task, index) => {
    if (!confirm("この記録を削除しますか？")) return;
    const logs = [...(task.daily_hours || [])];
    logs.splice(index, 1);
    await taskStore.saveTask({ ...task, daily_hours: logs });
}

const calcTotalHours = (task) => {
    if (!task.daily_hours || task.daily_hours.length === 0) return 0
    return task.daily_hours.reduce((sum, l) => sum + (parseFloat(l.hours) || 0), 0).toFixed(1)
}

const statusBadgeClass = (status) => {
    if (status === 'done') return 'bg-success'
    if (status === 'doing') return 'bg-primary'
    return 'bg-secondary'
}

const isToday = (dateStr) => {
    return dateStr === new Date().toISOString().split('T')[0]
}

const openWorkLogModal = (taskId, status) => {
    const task = taskStore.tasks.find(t => t.id == taskId)
    if (!task) return
    
    targetTaskId.value = taskId
    pendingStatus.value = status

    const existingLogs = task.daily_hours ? JSON.parse(JSON.stringify(task.daily_hours)) : []
    const logMap = {}
    existingLogs.forEach(l => { logMap[l.date] = l.hours })

    const today = new Date()
    const todayStr = today.toISOString().split('T')[0]
    
    let startDate = task.start_date ? new Date(task.start_date) : new Date()
    if (!task.start_date) {
        startDate.setDate(today.getDate() - 3)
    }
    if (startDate > today) startDate = new Date()

    const limitDate = new Date()
    limitDate.setDate(today.getDate() - 13) 
    if (startDate < limitDate) startDate = limitDate

    const displayList = []
    let curr = new Date(startDate)
    while (curr <= today) {
        const dStr = curr.toISOString().split('T')[0]
        displayList.push({
            date: dStr,
            hours: logMap[dStr] || 0
        })
        curr.setDate(curr.getDate() + 1)
    }

    tempDailyHours.value = displayList.sort((a, b) => b.date.localeCompare(a.date))
    
    newLogDate.value = todayStr
    newLogHours.value = 0
    
    if (!workLogModalInstance) workLogModalInstance = new Modal(workLogModalRef.value)
    workLogModalInstance.show()
}

const addLog = () => {
    if (newLogDate.value && newLogHours.value > 0) {
        const idx = tempDailyHours.value.findIndex(h => h.date === newLogDate.value)
        if (idx !== -1) {
            tempDailyHours.value[idx].hours = parseFloat(newLogHours.value)
        } else {
            tempDailyHours.value.push({ date: newLogDate.value, hours: parseFloat(newLogHours.value) })
            tempDailyHours.value.sort((a,b) => b.date.localeCompare(a.date))
        }
        newLogHours.value = 0
    }
}

const removeLog = (index) => { tempDailyHours.value.splice(index, 1) }

const handleCancel = async () => {
    if (workLogModalInstance) workLogModalInstance.hide()
    boardKey.value++
    await nextTick()
    initSortable()
}

const handleSkip = async () => {
    if (targetTaskId.value && pendingStatus.value) {
        await taskStore.updateTaskStatus(targetTaskId.value, pendingStatus.value)
    }
    if (workLogModalInstance) workLogModalInstance.hide()
    
    boardKey.value++
    await nextTick()
    initSortable()
}

const handleRegister = async () => {
    if (targetTaskId.value && pendingStatus.value) {
        const task = taskStore.tasks.find(t => t.id == targetTaskId.value)
        if (task) {
            const validLogs = tempDailyHours.value.filter(h => h.hours > 0)
            const updatedTask = { ...task, daily_hours: validLogs }
            await taskStore.saveTask(updatedTask)
            await taskStore.updateTaskStatus(updatedTask.id, pendingStatus.value)
        }
    }
    if (workLogModalInstance) workLogModalInstance.hide()
    
    boardKey.value++
    await nextTick()
    initSortable()
}

const initSortable = () => {
  sortableInstances.forEach(i => i.destroy())
  sortableInstances.length = 0
  
  containers.value.forEach(container => {
    if(!container) return
    const inst = new Sortable(container, {
      group: 'tasks',
      animation: 150,
      item: '.task-card',
      disabled: isSelectMode.value,
      delay: 100, 
      delayOnTouchOnly: true,
      
      onEnd: async (evt) => {
        const itemEl = evt.item
        const taskId = itemEl.dataset.id
        const newStatus = evt.to.dataset.status
        const oldStatus = evt.from.dataset.status
        
        if (!taskId || !newStatus) return

        if (newStatus === oldStatus && evt.oldIndex === evt.newIndex) return;

        // 1. 移動先のカラムでの新しい順番を取得
        const newOrderIds = Array.from(evt.to.querySelectorAll('.task-card')).map(el => el.dataset.id)

        // 2. SortableがDOM上に移動させた実要素を削除し、Vueによる再描画に任せる (2重表示・元に戻るバグの防止)
        if (itemEl.parentNode) {
            itemEl.parentNode.removeChild(itemEl);
        }

        // 3. DONEへの移動時は、実績登録モーダルを表示（以降の処理はモーダル側へ委譲）
        if (newStatus === 'done' && oldStatus !== 'done') {
           openWorkLogModal(taskId, newStatus)
           return
        }

        // 4. データ(State)の更新
        const updates = newOrderIds.map((id, index) => {
            return {
                id: id,
                sort_order: index, 
                status: newStatus 
            }
        })

        if (updates.length > 0) {
            await taskStore.updateTasksOrder(updates)
        }
      }
    })
    sortableInstances.push(inst)
  })
}

onMounted(() => { initSortable() })
onUnmounted(() => { sortableInstances.forEach(i => i.destroy()) })

watch(() => [props.tasks, activeColumns.value], async () => {
    boardKey.value++
    await nextTick()
    initSortable()
}, { deep: true })

watch(() => isDarkMode.value, () => {
    isDarkMode.value = document.body.classList.contains('dark-mode')
})
</script>

<style scoped>
.kanban-board {
    display: grid;
    gap: 1rem; 
    height: 100%;
    min-height: 0;
    overflow: hidden;
    position: relative;
}

.doing-empty-hint {
    position: absolute;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    display: flex;
    flex-direction: column;
    align-items: center;
    opacity: 0.5;
    pointer-events: none;
    width: 100%;
    padding: 20px;
    z-index: 0;
}
.roadmap-visual {
    width: 120px; height: 80px;
    background: url('data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" width="200" height="120" viewBox="0 0 200 120"><path d="M40,80 Q70,40 100,60 T160,40" stroke="%23ffc107" stroke-width="4" fill="none" stroke-dasharray="8"/><circle cx="40" cy="80" r="8" fill="%23ffc107"/><circle cx="100" cy="60" r="8" fill="%23ffc107"/><path d="M152,32 L168,40 L152,48 Z" fill="%23ffc107"/></svg>') no-repeat center;
    background-size: contain;
    margin-bottom: 1rem;
}
.roadmap-text { text-align: center; }
.roadmap-title { font-size: 1.1rem; font-weight: bold; color: var(--text-header); margin-bottom: 0.5rem; }
.roadmap-desc { font-size: 0.8rem; color: var(--text-muted); line-height: 1.4; }

.kanban-column {
    background-color: var(--bg-kanban-column);
    border-radius: 0.5rem;
    display: flex; flex-direction: column;
    height: 100%;
    max-height: 100%;
    min-width: 0;
    overflow: hidden;
    border: 1px solid var(--border-color); 
    position: relative; z-index: 1;
}

.column-header {
    display: flex; justify-content: space-between; align-items: center;
    padding: 0.5rem 0.75rem; 
    border-bottom: 1px solid var(--border-color);
    background-color: var(--bg-card); 
    flex-shrink: 0;
}
.column-header h6 { margin: 0; font-size: 0.95rem; }

.tasks-container {
    padding: 0.5rem;
    flex-grow: 1;
    overflow-y: auto;
    min-height: 0;
}

.custom-scrollbar::-webkit-scrollbar { width: 4px; }
.custom-scrollbar::-webkit-scrollbar-thumb { background-color: rgba(0,0,0,0.1); border-radius: 2px; }

/* グループカードデザイン */
.group-card {
    transition: transform 0.2s, box-shadow 0.2s;
}
.group-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 8px rgba(0,0,0,0.15) !important;
}
.cursor-pointer { cursor: pointer; }
.cursor-help { cursor: help; }
.x-small { font-size: 0.75rem; }
.border-dashed { border-bottom-style: dashed !important; border-bottom-width: 1px; border-bottom-color: #aaa; }

/* ログバッジの装飾 */
.log-badge {
    transition: all 0.2s;
    font-size: 0.7rem;
    padding: 0.25rem 0.4rem;
}
.log-badge:hover {
    transform: scale(1.05);
    border-color: #0d6efd !important;
}
.delete-log-icon {
    font-size: 1rem;
    margin-top: -1px;
    opacity: 0.5;
    transition: opacity 0.2s;
}
.log-badge:hover .delete-log-icon {
    opacity: 1;
}

/* --- かっこいいツールチップ (グラスモーフィズム調) --- */
.time-tooltip-wrapper .time-tooltip {
    visibility: hidden;
    opacity: 0;
    position: absolute;
    bottom: 100%;
    left: 50%;
    transform: translateX(-50%) translateY(10px);
    background: rgba(22, 27, 34, 0.95);
    backdrop-filter: blur(10px);
    border: 1px solid rgba(255,255,255,0.15);
    color: #fff;
    padding: 12px 16px;
    border-radius: 12px;
    width: max-content;
    min-width: 180px;
    z-index: 9999;
    transition: all 0.3s cubic-bezier(0.68, -0.55, 0.27, 1.55);
    pointer-events: none;
    box-shadow: 0 10px 30px rgba(0,0,0,0.5), inset 0 1px 0 rgba(255,255,255,0.1);
    text-align: left;
}

.time-tooltip-wrapper:hover .time-tooltip {
    visibility: visible;
    opacity: 1;
    transform: translateX(-50%) translateY(-10px);
}

/* ツールチップの尻尾（下向き三角） */
.time-tooltip::after {
    content: '';
    position: absolute;
    top: 100%;
    left: 50%;
    margin-left: -6px;
    border-width: 6px;
    border-style: solid;
    border-color: rgba(22, 27, 34, 0.95) transparent transparent transparent;
}

/* モーダルが切れないようにする */
.group-modal-body {
    overflow-x: visible !important;
    overflow-y: auto;
}
</style>
