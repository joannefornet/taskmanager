<template>
  <div 
    class="card task-card mb-2" 
    :class="{ 'selected-card': isSelected, 'select-mode': isSelectMode }"
    @click="$emit('click')"
  >
    <div class="card-body p-2 position-relative">
      
      <div v-if="isSelectMode" class="selection-indicator">
          <input class="form-check-input" type="checkbox" :checked="isSelected" style="pointer-events: none;">
      </div>

      <div 
        v-else
        class="work-status-indicator" 
        :class="statusClass"
        @click.stop="toggleStatus"
        title="状態: 実行中 / 保留 / 待機"
      ></div>

      <h5 class="card-title fs-6 mb-1 pe-4">
        <i class="bi bi-lock-fill text-danger me-1" v-if="task.is_locked" title="スケジュール固定"></i>
        <span v-if="task.status === 'withdraw'" class="badge bg-secondary me-1" style="font-size: 0.65rem;">
            <i class="bi bi-x-circle-fill me-1"></i>取り下げ
        </span>
        <span :class="{'text-decoration-line-through text-muted': task.status === 'withdraw'}">
            {{ task.text }}
        </span>
      </h5>
      
      <div class="d-flex justify-content-between align-items-end mt-1">
        <div class="task-card-assignee">
            <i class="bi bi-person"></i> {{ task.assignee || '未割り当て' }}
        </div>

        <button v-if="!isSelectMode" 
                class="btn btn-sm btn-light border btn-duplicate" 
                @click.stop="$emit('duplicate', task)" 
                title="タスクを複製">
            <i class="bi bi-copy"></i>
        </button>
      </div>

      <div class="mt-1" v-if="task.tags">
         <span class="badge bg-secondary text-light" style="font-size: 0.7rem;">{{ task.tags }}</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useTaskStore } from '@/stores/taskStore'

const props = defineProps({
  task: Object,
  // 選択モードかどうかのフラグ
  isSelectMode: {
      type: Boolean,
      default: false
  },
  // このカードが選択されているか
  isSelected: {
      type: Boolean,
      default: false
  }
})

// イベント定義 (duplicateを追加)
defineEmits(['click', 'duplicate'])

const taskStore = useTaskStore()

// 楽観的UI更新のためのローカルステータス変数
const localWorkStatus = ref(props.task.work_status || 'active')

watch(() => props.task.work_status, (newVal) => {
  if (newVal) {
    localWorkStatus.value = newVal
  }
})

const statusClass = computed(() => {
  const s = localWorkStatus.value
  switch (s) {
    case 'pending': return 'status-pending' // 緑 (保留)
    case 'waiting': return 'status-waiting' // 黄 (待機)
    case 'active':
    default:        return 'status-active'  // 赤 (実行)
  }
})

const toggleStatus = async () => {
  const current = localWorkStatus.value
  let next = 'active'
  
  if (current === 'active') next = 'pending'
  else if (current === 'pending') next = 'waiting'
  else next = 'active'

  localWorkStatus.value = next

  try {
    const updatedTask = { ...props.task, work_status: next }
    await taskStore.saveTask(updatedTask)
  } catch (e) {
    console.error("Save failed", e)
  }
}
</script>

<style scoped>
.task-card {
    transition: border-color 0.2s, background-color 0.2s, box-shadow 0.2s;
    cursor: pointer;
}

/* 選択時のスタイル */
.selected-card {
    border-color: var(--accent-color) !important;
    background-color: rgba(13, 110, 253, 0.1);
    box-shadow: 0 0 0 1px var(--accent-color);
}

.select-mode {
    cursor: pointer;
}

.selection-indicator {
    position: absolute;
    top: 8px;
    right: 8px;
    z-index: 10;
}

/* 複製ボタンのスタイル (常時表示・押しやすく調整) */
.btn-duplicate {
    padding: 0 6px;
    font-size: 0.8rem;
    color: var(--text-muted);
    transition: all 0.2s;
}
.btn-duplicate:hover {
    color: var(--accent-color);
    background-color: rgba(13, 110, 253, 0.1);
    border-color: var(--accent-color);
}

.work-status-indicator {
  position: absolute;
  top: 8px;
  right: 8px;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  cursor: pointer;
  z-index: 10;
  transition: all 0.3s ease;
}

.work-status-indicator:hover {
  transform: scale(1.3);
}

.status-waiting {
  background-color: #ff5252;
  box-shadow: 0 0 6px #ff5252, 0 0 10px rgba(255, 82, 82, 0.5);
  animation: lamp-pulse 2s infinite ease-in-out;
}

.status-active {
  background-color: #00e676;
  box-shadow: 0 0 6px #00e676, 0 0 10px rgba(0, 230, 118, 0.4);
}

.status-pending {
  background-color: #ffea00;
  box-shadow: 0 0 6px #ffea00, 0 0 10px rgba(255, 234, 0, 0.4);
}

@keyframes lamp-pulse {
  0% { opacity: 1; box-shadow: 0 0 6px #ff5252, 0 0 10px rgba(255, 82, 82, 0.5); }
  50% { opacity: 0.8; box-shadow: 0 0 2px #ff5252, 0 0 5px rgba(255, 82, 82, 0.3); }
  100% { opacity: 1; box-shadow: 0 0 6px #ff5252, 0 0 10px rgba(255, 82, 82, 0.5); }
}

.task-card-assignee {
    font-size: 0.75rem; 
    color: var(--text-muted); 
}
</style>
