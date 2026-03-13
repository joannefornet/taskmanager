<template>
  <div class="h-100 d-flex flex-column p-3">
    <div class="d-flex justify-content-between align-items-center mb-3">
        <h2 class="m-0">カンバンボード</h2>
        
        <div class="d-flex gap-2 align-items-center bg-white p-2 rounded shadow-sm border" id="kanban-filters">
            <div class="form-check form-switch d-flex align-items-center gap-2 border-end pe-3 me-1">
                <input class="form-check-input" type="checkbox" role="switch" id="show-done" 
                       v-model="taskStore.filters.showDone">
                <label class="form-check-label small" for="show-done">DONE表示</label>
            </div>
            
            <select class="form-select form-select-sm w-auto" v-model="filterAssignee">
                <option value="">担当者: 全て</option>
                <option v-for="a in taskStore.allAssignees" :key="a" :value="a">{{ a }}</option>
            </select>
             <select class="form-select form-select-sm w-auto" v-model="filterTag">
                <option value="">タグ: 全て</option>
                <option v-for="t in taskStore.allTags" :key="t" :value="t">{{ t }}</option>
            </select>
    
            <div class="vr mx-1"></div>
    
            <button class="btn btn-sm" :class="isSelectMode ? 'btn-primary' : 'btn-outline-secondary'" @click="toggleSelectMode" title="選択モード切替">
                <i class="bi" :class="isSelectMode ? 'bi-check-square-fill' : 'bi-check-square'"></i> 選択
            </button>
            
            <button v-if="isSelectMode && selectedTaskIds.length > 0" class="btn btn-sm btn-danger animate-fade-in" @click="bulkDelete">
                <i class="bi bi-trash-fill me-1"></i>削除 ({{ selectedTaskIds.length }})
            </button>
        </div>
    </div>

    <div class="kanban-board flex-grow-1" :key="boardKey">
      <div class="kanban-column" v-for="status in ['todo', 'doing', 'done']" :key="status" v-show="status !== 'done' || taskStore.filters.showDone">
        <div class="column-header">
          <h6 class="fw-bold mb-0">{{ statusLabels[status] }}</h6>
          <button class="btn btn-sm btn-link text-secondary" @click="taskStore.openModal(null, { status })">
             <i class="bi bi-plus-lg"></i>
          </button>
        </div>
        
        <div class="tasks-container" :data-status="status" ref="containers">
          <TaskCard 
            v-for="task in getTasksByStatus(status)" 
            :key="task.id" 
            :task="task" 
            :data-id="task.id"
            :is-select-mode="isSelectMode"
            :is-selected="selectedTaskIds.includes(task.id)"
            @click="handleTaskClick(task)"
            @duplicate="handleDuplicate"
          />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { useTaskStore } from '@/stores/taskStore'
import TaskCard from '@/components/Kanban/TaskCard.vue'
import Sortable from 'sortablejs'

const taskStore = useTaskStore()

const statusLabels = { todo: '📝 TODO', doing: '💻 DOING', done: '🎉 DONE' }
const containers = ref([])

const filterAssignee = ref('')
const filterTag = ref('')

// 選択モードと選択済みIDの管理
const isSelectMode = ref(false)
const selectedTaskIds = ref([])

// インスタンス管理と再構築用キー
const boardKey = ref(0)
const sortableInstances = []

// フィルター反映
watch(filterAssignee, (val) => { taskStore.filters.assignees = val ? [val] : [] })
watch(filterTag, (val) => { taskStore.filters.tags = val ? [val] : [] })

const getTasksByStatus = (status) => {
  if (status === 'done') {
    return taskStore.filteredTasks.filter(t => t.status === 'done' || t.status === 'withdraw')
  }
  return taskStore.filteredTasks.filter(t => (t.status || 'todo') === status).sort((a, b) => (a.sort_order || 0) - (b.sort_order || 0))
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
        const taskId = evt.item.dataset.id
        const newStatus = evt.to.dataset.status
        const oldStatus = evt.from.dataset.status
        
        if (!taskId || !newStatus) return
        if (newStatus === oldStatus && evt.oldIndex === evt.newIndex) return;

        // SortableがDOM上に移動させた実要素を削除し、Vueによる再描画に任せる (2重表示防止)
        if (evt.item.parentNode) {
            evt.item.parentNode.removeChild(evt.item);
        }

        // ステータス更新
        if (taskId && newStatus) {
           await taskStore.updateTaskStatus(taskId, newStatus)
        }
      }
    })
    sortableInstances.push(inst)
  })
}

// 選択モードの切り替え
const toggleSelectMode = () => {
    isSelectMode.value = !isSelectMode.value
    selectedTaskIds.value = []
    nextTick(() => initSortable())
}

// タスククリック時の挙動
const handleTaskClick = (task) => {
    if (isSelectMode.value) {
        if (selectedTaskIds.value.includes(task.id)) {
            selectedTaskIds.value = selectedTaskIds.value.filter(i => i !== task.id)
        } else {
            selectedTaskIds.value.push(task.id)
        }
    } else {
        taskStore.openModal(task)
    }
}

// 一括削除の実行
const bulkDelete = async () => {
    if (selectedTaskIds.value.length === 0) return
    await taskStore.deleteTasks(selectedTaskIds.value)
    selectedTaskIds.value = []
    isSelectMode.value = false
    nextTick(() => initSortable())
}

// 複製処理
const handleDuplicate = async (task) => {
    if(confirm(`「${task.text}」を複製しますか？`)) {
        await taskStore.duplicateTask(task.id)
    }
}

onMounted(() => {
  initSortable()
})

onUnmounted(() => {
  sortableInstances.forEach(i => i.destroy())
})

// データ更新時にDnDを再初期化
watch(() => taskStore.filteredTasks, async () => {
    boardKey.value++
    await nextTick()
    initSortable()
}, { deep: true })
</script>

<style scoped>
.kanban-board {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 1rem;
    height: 100%;
    min-height: 0;
}
.kanban-column {
    background-color: var(--bg-kanban-column);
    border-radius: 0.5rem;
    display: flex; flex-direction: column;
    height: 100%;
    border: 1px solid var(--border-color);
}
.column-header {
    padding: 0.75rem;
    border-bottom: 1px solid var(--border-color);
    background-color: var(--bg-card);
    display: flex; justify-content: space-between; align-items: center;
}
.tasks-container {
    padding: 0.5rem;
    flex-grow: 1;
    overflow-y: auto;
}

/* フェードインアニメーション */
.animate-fade-in {
    animation: fadeIn 0.3s ease-out;
}
@keyframes fadeIn {
    from { opacity: 0; transform: translateY(-5px); }
    to { opacity: 1; transform: translateY(0); }
}
</style>
