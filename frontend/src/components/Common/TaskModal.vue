<template>
  <div>
    <div 
      class="modal-backdrop fade show" 
      v-if="taskStore.isModalOpen" 
      @click="taskStore.closeModal" 
      style="z-index: 1040;"
    ></div>

    <div 
      class="offcanvas offcanvas-end" 
      tabindex="-1" 
      :class="{ 'show': taskStore.isModalOpen }"
      :style="{ visibility: taskStore.isModalOpen ? 'visible' : 'hidden', zIndex: 1050 }"
      data-bs-scroll="true"
    >
      <div class="offcanvas-header">
        <h5 class="offcanvas-title">{{ isEdit ? 'タスクの編集' : '新規タスク作成' }}</h5>
        <button type="button" class="btn-close text-reset" :class="{ 'btn-close-white': isDarkMode }" @click="taskStore.closeModal"></button>
      </div>
      
      <div class="offcanvas-body" v-if="localTask">
        <form @submit.prevent="handleSubmit">
          <div class="mb-3">
            <label class="form-label d-flex justify-content-between align-items-center">
                <span>タスク名 <span class="text-danger">*</span></span>
                <button type="button" class="btn btn-xs btn-outline-primary py-0" @click="showHistory = !showHistory">
                    <i class="bi bi-clock-history me-1"></i>履歴から選択
                </button>
            </label>
            
            <div v-if="showHistory" class="card mb-2 border-primary bg-light shadow-sm">
                <div class="card-body p-2">
                    <div class="input-group input-group-sm mb-2">
                        <span class="input-group-text bg-white"><i class="bi bi-search"></i></span>
                        <input type="text" class="form-control" v-model="historySearch" placeholder="履歴を検索...">
                    </div>
                    <div class="list-group overflow-auto custom-scrollbar" style="max-height: 150px;">
                        <button v-for="text in filteredHistory" :key="text" 
                                type="button"
                                class="list-group-item list-group-item-action py-1 px-2 small border-0"
                                @click="selectHistory(text)">
                            {{ text }}
                        </button>
                        <div v-if="filteredHistory.length === 0" class="text-muted small p-2 text-center">
                            履歴が見つかりません
                        </div>
                    </div>
                </div>
            </div>

            <input type="text" class="form-control" v-model="localTask.text" required placeholder="タスク名を入力">
          </div>

          <div class="mb-3 border rounded p-3 bg-light" v-if="!isEdit">
              <div class="form-check form-switch mb-2">
                  <input class="form-check-input" type="checkbox" id="checkRecurring" v-model="isRecurring">
                  <label class="form-check-label fw-bold" for="checkRecurring">
                      <i class="bi bi-arrow-repeat me-1"></i>定期タスクとして一括作成
                  </label>
              </div>
              
              <div v-if="isRecurring" class="animate-fade-in ps-2 border-start border-3 border-primary">
                  <div class="row g-2 mb-2">
                      <div class="col-6">
                          <label class="form-label small text-muted">開始日</label>
                          <input type="date" class="form-control form-control-sm" v-model="recurringConfig.start" required>
                      </div>
                      <div class="col-6">
                          <label class="form-label small text-muted">終了日</label>
                          <input type="date" class="form-control form-control-sm" v-model="recurringConfig.end" required>
                      </div>
                  </div>
                  
                  <label class="form-label small text-muted mb-1">実施曜日</label>
                  <div class="d-flex flex-wrap gap-2 mb-1">
                      <div v-for="(day, idx) in weekDays" :key="idx" class="form-check form-check-inline me-0">
                          <input class="form-check-input" type="checkbox" 
                                 :id="'day-'+idx" :value="idx" 
                                 v-model="recurringConfig.selectedDays">
                          <label class="form-check-label small" :for="'day-'+idx">{{ day }}</label>
                      </div>
                  </div>
                  <div class="form-text x-small text-primary">
                      ※ 指定期間内の該当曜日に、タスク名「{{ localTask.text }}_REG_YYYY-MM-DD」で一括登録します。
                  </div>
              </div>
          </div>
          
          <div class="row mb-3">
            <div class="col">
              <label class="form-label">ステータス</label>
              <select class="form-select" v-model="localTask.status">
                <option value="todo">To Do</option>
                <option value="doing">Doing</option>
                <option value="done">Done</option>
                <option value="withdraw">With Draw</option>
              </select>
            </div>
            <div class="col">
              <label class="form-label">優先度</label>
              <select class="form-select" v-model="localTask.priority">
                <option value="high">High</option>
                <option value="normal">Normal</option>
                <option value="low">Low</option>
              </select>
            </div>
          </div>

          <div class="row mb-3">
            <div class="col">
               <label class="form-label">担当者</label>
               <select class="form-select" v-model="localTask.assignee_id" @change="onAssigneeChange">
                  <option :value="null">未割り当て</option>
                  <option v-for="u in taskStore.users" :key="u.user_id" :value="u.user_id">
                      {{ u.display_name }} ({{ u.user_id }})
                  </option>
               </select>
            </div>
            <div class="col">
               <label class="form-label">グループ</label>
               <input type="text" class="form-control" list="groupOptions" v-model="localTask.group" placeholder="Base/Tent名など">
               <datalist id="groupOptions">
                  <option v-for="g in suggestedGroups" :key="g" :value="g"></option>
               </datalist>
            </div>
          </div>

          <div class="mb-3">
              <label class="form-label small fw-bold"><i class="bi bi-eye me-1"></i>公開設定</label>
              <select class="form-select form-select-sm" v-model="localTask.visibility">
                  <option :value="null">デフォルト (ユーザー設定に従う)</option>
                  <option value="public">Public (全員に公開)</option>
                  <option value="internal">Internal (Tier制限)</option>
                  <option value="friend_only">Friend Only (フレンドのみ)</option>
                  <option value="private">Private (自分のみ)</option>
              </select>
          </div>

          <div class="row mb-3">
            <div class="col">
                <label class="form-label">タグ (案件名)</label>
                <input type="text" class="form-control" list="tagOptions" v-model="localTask.tags">
                <datalist id="tagOptions">
                    <option v-for="t in taskStore.allTags" :key="t" :value="t"></option>
                </datalist>
            </div>
            <div class="col">
                <label class="form-label">工程名 (集計用)</label>
                <input type="text" class="form-control" v-model="localTask.process_name" placeholder="例: 下書き">
            </div>
          </div>

          <div class="mb-3">
               <div class="form-check form-check-inline">
                  <input class="form-check-input" type="radio" value="parent" v-model="localTask.tag_role">
                  <label class="form-check-label">親タスク</label>
               </div>
               <div class="form-check form-check-inline">
                  <input class="form-check-input" type="radio" value="child" v-model="localTask.tag_role">
                  <label class="form-check-label">子タスク</label>
               </div>
          </div>
          
          <div class="row mb-3 align-items-end" :class="{'opacity-50 pointer-events-none': isRecurring}">
               <div class="col-4">
                   <label class="form-label">開始日</label>
                   <input type="date" class="form-control" v-model="localTask.start_date" :disabled="isRecurring">
               </div>
               <div class="col-4">
                   <label class="form-label">終了日</label>
                   <input type="date" class="form-control" v-model="computedEndDate" :disabled="isRecurring">
               </div>
               <div class="col-4">
                   <div class="form-check mb-2">
                       <input class="form-check-input" type="checkbox" id="taskLock" v-model="localTask.is_locked" :disabled="isRecurring">
                       <label class="form-check-label small" for="taskLock">
                           <i class="bi bi-lock-fill"></i> 日程ロック
                       </label>
                   </div>
               </div>
          </div>

          <div class="mb-3" v-if="isEdit">
              <label class="form-label border-bottom w-100">日次作業時間</label>
              <div v-for="(entry, index) in sortedDailyHours" :key="index" class="d-flex mb-2 gap-2 align-items-center">
                  <span class="me-auto">{{ entry.date }}</span>
                  <input type="number" class="form-control form-control-sm" style="width: 80px;" v-model.number="entry.hours" step="0.1">
                  <button type="button" class="btn btn-outline-danger btn-sm" @click="removeDailyHour(index)"><i class="bi bi-trash"></i></button>
              </div>
              <div class="input-group input-group-sm mt-2">
                  <input type="date" class="form-control" v-model="newDailyDate">
                  <input type="number" class="form-control" placeholder="h" v-model.number="newDailyHour" step="0.1">
                  <button type="button" class="btn btn-outline-primary" @click="addDailyHour">追加</button>
              </div>
          </div>

          <div class="mb-3">
              <label class="form-label border-bottom w-100 d-flex justify-content-between align-items-center">
                  <span>チェックリスト</span>
                  <span class="badge bg-secondary rounded-pill" v-if="localTask.checklist && localTask.checklist.length > 0">
                      {{ localTask.checklist.filter(i => i.done).length }} / {{ localTask.checklist.length }}
                  </span>
              </label>
              
              <div v-if="localTask.checklist && localTask.checklist.length > 0" class="mb-2">
                  <div v-for="(item, index) in localTask.checklist" :key="index" class="d-flex align-items-center gap-2 mb-1">
                      <div class="form-check mb-0">
                          <input class="form-check-input cursor-pointer" type="checkbox" v-model="item.done" @change="checkCompletion">
                      </div>
                      <input type="text" class="form-control form-control-sm border-0 bg-transparent" 
                             :class="{'text-decoration-line-through text-muted': item.done}"
                             v-model="item.text" placeholder="TODOを入力...">
                      <button type="button" class="btn btn-link text-danger btn-sm p-0" @click="removeChecklistItem(index)">
                          <i class="bi bi-x"></i>
                      </button>
                  </div>
              </div>
              <div v-else class="text-muted small mb-2 ps-1">
                  アイテムはありません
              </div>

              <div class="input-group input-group-sm">
                  <input type="text" class="form-control" placeholder="新しい項目を追加..." 
                         v-model="newChecklistText" @keyup.enter="addChecklistItem">
                  <button type="button" class="btn btn-outline-secondary" @click="addChecklistItem">
                      <i class="bi bi-plus-lg"></i>
                  </button>
              </div>
          </div>
          
          <div class="mb-3" v-if="isEdit">
              <label class="form-label border-bottom w-100">コメント</label>
              <div class="comments-list mb-2" style="max-height: 200px; overflow-y: auto;">
                   <div v-for="comment in sortedComments" :key="comment.id" class="border-bottom p-2">
                       <div class="d-flex justify-content-between small text-muted">
                           <span>{{ comment.author }}</span>
                           <span>{{ new Date(comment.date).toLocaleString() }}</span>
                       </div>
                       <div style="white-space: pre-wrap;">{{ comment.text }}</div>
                   </div>
              </div>
              <div class="input-group">
                  <input type="text" class="form-control" placeholder="コメントを入力..." v-model="newCommentText">
                  <button type="button" class="btn btn-outline-secondary" @click="addComment">送信</button>
              </div>
          </div>

          <div class="mt-4 d-flex justify-content-between">
              <button type="button" class="btn btn-danger" v-if="isEdit" @click="handleDelete">削除</button>
              <div v-else></div>
              <div>
                  <button type="button" class="btn btn-secondary me-2" @click="taskStore.closeModal">キャンセル</button>
                  <button type="submit" class="btn btn-primary">保存</button>
              </div>
          </div>
        </form>
      </div>
    </div>

    <ConfirmDialog 
        :visible="showConfirmDialog"
        :title="confirmDialogConfig.title"
        :message="confirmDialogConfig.message"
        :confirm-text="confirmDialogConfig.confirmText"
        :cancel-text="confirmDialogConfig.cancelText"
        :is-dark-mode="isDarkMode"
        @confirm="handleConfirmDialog"
        @cancel="showConfirmDialog = false"
    />
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, reactive } from 'vue'
import { useTaskStore } from '@/stores/taskStore'
import { useAuthStore } from '@/stores/authStore'
import { useGroupStore } from '@/stores/groupStore'
import ConfirmDialog from './ConfirmDialog.vue' 

const taskStore = useTaskStore()
const authStore = useAuthStore()
const groupStore = useGroupStore()

const localTask = ref(null)
const isEdit = computed(() => !!localTask.value?.id)
const isDarkMode = ref(document.body.classList.contains('dark-mode'))

// --- グループサジェスト ---
const suggestedGroups = computed(() => {
    const fromTasks = taskStore.allGroups || []
    const fromMyGroups = groupStore.myGroups.map(g => g.name)
    return [...new Set([...fromTasks, ...fromMyGroups])].filter(Boolean)
})

// --- 履歴選択機能 ---
const showHistory = ref(false)
const historySearch = ref('')

// 全タスク名をユニークにして取得
const allTaskTexts = computed(() => {
    return [...new Set(taskStore.tasks.map(t => t.text).filter(Boolean))]
})

// 検索ワードでフィルタリングした履歴リスト
const filteredHistory = computed(() => {
    if (!historySearch.value) return allTaskTexts.value.slice(0, 10) // デフォルトは最新10件程度
    return allTaskTexts.value.filter(t => t.toLowerCase().includes(historySearch.value.toLowerCase())).slice(0, 10)
})

// 履歴選択時の処理
const selectHistory = (text) => {
    if (localTask.value) {
        localTask.value.text = text
    }
    showHistory.value = false
}

// --- 確認ダイアログ用ステート ---
const showConfirmDialog = ref(false)
const confirmDialogConfig = reactive({
    title: '',
    message: '',
    confirmText: 'はい',
    cancelText: 'いいえ',
    onConfirm: null
})

onMounted(() => {})

const newDailyDate = ref('')
const newDailyHour = ref(0)
const newCommentText = ref('')
const newChecklistText = ref('')

// --- 定期タスク設定用ステート ---
const isRecurring = ref(false)
const weekDays = ['日', '月', '火', '水', '木', '金', '土']
const recurringConfig = reactive({
    start: '',
    end: '',
    selectedDays: [] // 0:Sun, 1:Mon, ...
})

watch(() => taskStore.editingTask, (newVal) => {
  if (newVal) {
    localTask.value = JSON.parse(JSON.stringify(newVal))
    
    // ロックフラグの初期化
    if (localTask.value.is_locked === undefined) {
        localTask.value.is_locked = false
    }
    // 期間の初期化（未設定なら1日）
    if (!localTask.value.duration) {
        localTask.value.duration = 1
    }
    // チェックリストの初期化（未設定なら空配列）
    if (!localTask.value.checklist) {
        localTask.value.checklist = []
    }
    
    // 公開設定の初期化
    if (localTask.value.visibility === undefined) {
        localTask.value.visibility = null // nullならユーザー設定継承
    }

    if (!localTask.value.id && authStore.user) {
        if (!localTask.value.assignee_id) {
            localTask.value.assignee_id = authStore.user.user_id
            
            // 自分に割り当てた際、所属しているBaseの名前をデフォルトのグループとしてセット
            if (groupStore.myBase) {
                localTask.value.group = groupStore.myBase.name
            } else {
                const user = taskStore.users.find(u => u.user_id === authStore.user.user_id)
                if (user) localTask.value.group = user.department || ''
            }
        }
        // 新規作成時は定期タスク設定をリセット
        isRecurring.value = false
        const today = new Date().toISOString().split('T')[0]
        const nextMonth = new Date(); nextMonth.setMonth(nextMonth.getMonth() + 1);
        recurringConfig.start = today
        recurringConfig.end = nextMonth.toISOString().split('T')[0]
        recurringConfig.selectedDays = []
    }
    newDailyDate.value = new Date().toISOString().split('T')[0]
    
    // モーダルを開くたびに履歴パネルは閉じる
    showHistory.value = false
    historySearch.value = ''
  } else {
    localTask.value = null
  }
})

// 終了日を計算・設定するためのComputedプロパティ
const computedEndDate = computed({
    get() {
        if (!localTask.value?.start_date) return ''
        const start = new Date(localTask.value.start_date)
        if (isNaN(start.getTime())) return ''
        
        const duration = localTask.value.duration ? parseInt(localTask.value.duration) : 1
        start.setDate(start.getDate() + (duration - 1))
        
        return start.toISOString().split('T')[0]
    },
    set(val) {
        if (!val) return
        
        if (!localTask.value.start_date) {
            localTask.value.start_date = val
            localTask.value.duration = 1
            return
        }

        const start = new Date(localTask.value.start_date)
        const end = new Date(val)
        
        if (isNaN(start.getTime()) || isNaN(end.getTime())) return

        const diffTime = end - start
        const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24))
        
        if (diffDays < 0) {
            localTask.value.start_date = val
            localTask.value.duration = 1
        } else {
            localTask.value.duration = diffDays + 1
        }
    }
})

const onAssigneeChange = () => {
    if (localTask.value.assignee_id) {
        // 担当者変更時は、Baseなどの自動推測は行わず既存のままか、あるいはクリアする
        // 今回はユーザーリストから取得できるdepartment(所属)をフォールバックとして入れる
        const user = taskStore.users.find(u => u.user_id === localTask.value.assignee_id)
        if (user && !localTask.value.group) {
            localTask.value.group = user.department || ''
        }
    }
}

const sortedDailyHours = computed(() => {
    if(!localTask.value?.daily_hours) return []
    return localTask.value.daily_hours.sort((a,b) => new Date(b.date) - new Date(a.date))
})

const sortedComments = computed(() => {
    if(!localTask.value?.comments) return []
    return localTask.value.comments.sort((a,b) => new Date(b.date) - new Date(a.date))
})

const handleSubmit = async () => {
  // 定期タスクとしての登録処理
  if (!isEdit.value && isRecurring.value) {
      if (!recurringConfig.start || !recurringConfig.end || recurringConfig.selectedDays.length === 0) {
          alert('定期タスクの設定（期間・曜日）を正しく入力してください。')
          return
      }
      
      const newTasks = []
      const startDate = new Date(recurringConfig.start)
      const endDate = new Date(recurringConfig.end)
      const baseText = localTask.value.text
      
      // ループ処理でタスクを生成
      for (let d = new Date(startDate); d <= endDate; d.setDate(d.getDate() + 1)) {
          const dayIdx = d.getDay() // 0:Sun ... 6:Sat
          if (recurringConfig.selectedDays.includes(dayIdx)) {
              // 日付文字列生成 (YYYY-MM-DD)
              const dateStr = d.toISOString().split('T')[0]
              
              // タスクオブジェクトの複製と設定
              const taskCopy = JSON.parse(JSON.stringify(localTask.value))
              taskCopy.id = null // IDは batchCreateTasks で生成させる
              // 命名規則: タスク名_REG_実行日付
              taskCopy.text = `${baseText}_REG_${dateStr}`
              taskCopy.start_date = dateStr
              // 定期タスクの場合、durationは1日とする（必要なら変更可能）
              taskCopy.duration = 1
              taskCopy.is_locked = false // 個別ロックは解除
              
              newTasks.push(taskCopy)
          }
      }
      
      if (newTasks.length === 0) {
          alert('指定された期間・曜日ではタスクが1つも生成されません。')
          return
      }
      
      if (confirm(`${newTasks.length}件のタスクを一括作成します。よろしいですか？`)) {
          await taskStore.batchCreateTasks(newTasks)
      }
      return
  }

  // 通常の保存処理
  if(!localTask.value.id) localTask.value.id = Date.now()
  await taskStore.saveTask(localTask.value)
}

const handleDelete = async () => {
    if(confirm('このタスクを削除しますか？')) {
        await taskStore.deleteTask(localTask.value.id)
        taskStore.closeModal()
    }
}

const addDailyHour = () => {
    if(newDailyDate.value && newDailyHour.value > 0) {
        if(!localTask.value.daily_hours) localTask.value.daily_hours = []
        localTask.value.daily_hours.push({ date: newDailyDate.value, hours: parseFloat(newDailyHour.value) })
        newDailyHour.value = 0
    }
}
const removeDailyHour = (index) => { localTask.value.daily_hours.splice(index, 1) }

const addComment = () => {
    if(newCommentText.value.trim()) {
        const authorName = authStore.user ? authStore.user.display_name : '自分'
        if(!localTask.value.comments) localTask.value.comments = []
        localTask.value.comments.push({ id: Date.now(), text: newCommentText.value, date: new Date().toISOString(), author: authorName })
        newCommentText.value = ''
    }
}

// チェックリスト操作ロジック
const addChecklistItem = () => {
    if (newChecklistText.value.trim()) {
        if (!localTask.value.checklist) localTask.value.checklist = []
        localTask.value.checklist.push({
            text: newChecklistText.value.trim(),
            done: false
        })
        newChecklistText.value = ''
    }
}

const removeChecklistItem = (index) => {
    localTask.value.checklist.splice(index, 1)
}

// チェックリスト完了時の自動判定ロジック (カスタムダイアログ使用)
const checkCompletion = () => {
    if (!localTask.value || !localTask.value.checklist) return
    
    // アイテムが1つ以上あり、かつ全て完了しているかチェック
    const items = localTask.value.checklist
    if (items.length > 0 && items.every(item => item.done)) {
        // まだステータスがDONEでない場合のみ確認
        if (localTask.value.status !== 'done') {
            confirmDialogConfig.title = 'ステータス更新'
            confirmDialogConfig.message = '全てのチェックリストが完了しました。\nタスクの状態を「Done」に移動しますか？'
            confirmDialogConfig.confirmText = '完了にする'
            confirmDialogConfig.cancelText = 'そのまま'
            
            // 実行内容を設定
            confirmDialogConfig.onConfirm = () => {
                localTask.value.status = 'done'
            }
            
            showConfirmDialog.value = true
        }
    }
}

// ダイアログで「はい」が押されたときの処理
const handleConfirmDialog = () => {
    if (confirmDialogConfig.onConfirm) confirmDialogConfig.onConfirm()
    showConfirmDialog.value = false
}
</script>

<style scoped>
.cursor-pointer {
    cursor: pointer;
}
.btn-xs {
    padding: 0.1rem 0.4rem;
    font-size: 0.75rem;
}
.custom-scrollbar::-webkit-scrollbar { width: 4px; }
.custom-scrollbar::-webkit-scrollbar-thumb { background-color: rgba(0,0,0,0.2); border-radius: 2px; }

/* フェードインアニメーション */
.animate-fade-in {
    animation: fadeIn 0.3s ease-out;
}
@keyframes fadeIn {
    from { opacity: 0; transform: translateY(-5px); }
    to { opacity: 1; transform: translateY(0); }
}
.pointer-events-none {
    pointer-events: none;
}
.x-small {
    font-size: 0.75rem;
}
</style>
