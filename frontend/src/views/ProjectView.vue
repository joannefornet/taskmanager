<template>
  <div class="h-100 d-flex flex-column project-view-container">
    <div class="view-header flex-shrink-0 px-3 py-2 bg-transparent border-0 mb-0">
        <h1 class="view-title">
            <i class="bi bi-kanban text-primary"></i> プロジェクトボード
        </h1>
        
        <div class="d-flex gap-2 align-items-center">
            <div class="form-check form-switch small">
                <input class="form-check-input" type="checkbox" role="switch" id="show-done" v-model="taskStore.filters.showDone">
                <label class="form-check-label" for="show-done">DONE表示</label>
            </div>

            <div class="form-check form-switch small me-2">
                <input class="form-check-input" type="checkbox" role="switch" id="my-task" v-model="taskStore.filters.onlyMyTasks">
                <label class="form-check-label" for="my-task">自分のみ</label>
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

            <button class="btn btn-sm btn-success" @click="openSettingsModal">
                <i class="bi bi-calendar-plus"></i> 自動計画生成
            </button>

            <button class="btn btn-sm" :class="isSelectMode ? 'btn-primary' : 'btn-outline-secondary'" @click="toggleSelectMode" title="選択モード切替">
                <i class="bi" :class="isSelectMode ? 'bi-check-square-fill' : 'bi-check-square'"></i> 選択
            </button>
            
            <button v-if="selectionCount > 0" class="btn btn-sm btn-danger animate-fade-in" @click="bulkDelete">
                <i class="bi bi-trash-fill me-1"></i>削除 ({{ selectionCount }})
            </button>

            <button class="help-btn ms-1" @click="taskStore.openTutorial" title="ガイドを表示">
                <i class="bi bi-question-lg"></i>
            </button>
        </div>
    </div>
    
    <div class="flex-grow-1 d-flex flex-column px-3 pb-3" style="min-height: 0; gap: 1rem;">
        
        <div class="kanban-section" style="height: 55%; min-height: 0; display: flex; flex-direction: column;">
            <div class="d-flex align-items-center mb-1">
                <h6 class="section-title opacity-75"><i class="bi bi-columns-gap me-2"></i>KANBAN BOARD</h6>
            </div>
            <div class="flex-grow-1" style="min-height: 0;">
                <KanbanBoard 
                    ref="kanbanBoardRef" 
                    :tasks="taskStore.filteredTasks" 
                    :showDone="taskStore.filters.showDone"
                    @update:selectionCount="cnt => selectionCount = cnt"
                />
            </div>
        </div>

        <div class="dashboard-section" style="height: 45%; min-height: 0; display: flex; flex-direction: column;">
            <div class="d-flex align-items-center mb-2">
                <h6 class="section-title opacity-75"><i class="bi bi-cpu me-2"></i>INSIGHT DASHBOARD</h6>
            </div>
            <div class="flex-grow-1 row g-3" style="min-height: 0;">
                <div class="col-md-4 h-100">
                    <WeatherPanel />
                </div>
                <div class="col-md-8 h-100">
                    <HabitPanel />
                </div>
            </div>
        </div>

    </div>

    <CalendarSettingsModal 
        ref="settingsModal" 
        :all-tags="taskStore.allTags" 
        :is-dark-mode="isDarkMode"
        :initial-settings="{}"
        @recalculate="onRecalculate"
    />
  </div>
</template>

<script setup>
import { ref, watch, onMounted } from 'vue';
import { useTaskStore } from '@/stores/taskStore';
import KanbanBoard from '@/components/Kanban/KanbanBoard.vue';
import WeatherPanel from '@/components/Dashboard/WeatherPanel.vue';
import HabitPanel from '@/components/Dashboard/HabitPanel.vue'; // 習慣トラッカーをインポート
import CalendarSettingsModal from '@/components/Calendar/CalendarSettingsModal.vue';
import { apiClient } from '@/api';

const taskStore = useTaskStore();
const filterAssignee = ref('');
const filterTag = ref('');

// KanbanBoardコンポーネントへの参照
const kanbanBoardRef = ref(null);
const isSelectMode = ref(false);
const selectionCount = ref(0);

const settingsModal = ref(null);
const isDarkMode = ref(document.body.classList.contains('dark-mode'));

// フィルター変更の監視
watch(filterAssignee, (val) => { taskStore.filters.assignees = val ? [val] : []; });
watch(filterTag, (val) => { taskStore.filters.tags = val ? [val] : []; });

// 子コンポーネントのメソッド呼び出し
const toggleSelectMode = () => {
    if (kanbanBoardRef.value) {
        kanbanBoardRef.value.toggleSelectMode();
        // コンポーネント側の状態と同期
        isSelectMode.value = kanbanBoardRef.value.isSelectMode;
    }
};

const bulkDelete = () => {
    if (kanbanBoardRef.value) {
        kanbanBoardRef.value.bulkDelete();
        // 削除後は選択モード解除
        isSelectMode.value = false;
        selectionCount.value = 0;
    }
};

// 自動計画生成モーダル関連処理
const openSettingsModal = () => {
    if (settingsModal.value) {
        settingsModal.value.show({}, []);
    }
};

const onRecalculate = async ({ settings, processes }) => {
    try {
        await apiClient.updateSchedule({ settings, processes });
        await taskStore.fetchData();
        alert("自動計画の生成・再計算が完了しました");
    } catch(e) { 
        alert("エラー: " + e.message); 
    }
};

onMounted(() => {
    // Lucideアイコンの初期化実行
    if (window.lucide) {
        lucide.createIcons();
    }
});
</script>

<style scoped>
.project-view-container {
    background: var(--bg-main);
}
.section-title {
    font-size: 0.75rem;
    letter-spacing: 0.1em;
    font-weight: 700;
}
.animate-fade-in {
    animation: fadeIn 0.3s ease-out;
}
@keyframes fadeIn {
    from { opacity: 0; transform: translateY(-5px); }
    to { opacity: 1; transform: translateY(0); }
}
</style>
