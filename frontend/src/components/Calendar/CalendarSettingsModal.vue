<template>
  <div 
    class="modal fade" 
    id="calendarSettingsModal" 
    tabindex="-1" 
    aria-hidden="true" 
    ref="modalRef"
  >
    <div class="modal-dialog modal-lg modal-dialog-centered">
      <div class="modal-content bg-card">
        <div class="modal-header border-bottom-0">
          <h5 class="modal-title">スケジュール設定・再計算</h5>
          <button type="button" class="btn-close" :class="{'btn-close-white': isDarkMode}" data-bs-dismiss="modal" aria-label="Close"></button>
        </div>
        <div class="modal-body overflow-auto" style="max-height: 80vh;">
          
          <div class="card mb-3">
            <div class="card-body">
                <div v-if="errors.date_range" class="alert alert-danger py-2 small mb-3">
                    <i class="bi bi-exclamation-triangle-fill me-2"></i>開始日は締切日より前の日付にしてください。
                </div>

                <div class="row g-3 mb-3">
                    <div class="col-md-12">
                        <label class="form-label small fw-bold">対象タグ (案件名) <span class="text-danger">*</span></label>
                        <input type="text" 
                               class="form-control" 
                               :class="{'is-invalid': errors.tag}"
                               v-model="localSettings.tag" 
                               list="tagList" 
                               placeholder="例: C107原稿"
                               @input="errors.tag = false">
                        <datalist id="tagList">
                            <option v-for="t in allTags" :key="t" :value="t"></option>
                        </datalist>
                        <div class="invalid-feedback">タグを入力してください</div>
                        <div v-if="loadedFromCache" class="text-success x-small mt-1">
                            <i class="bi bi-check-circle-fill"></i> 前回保存した設定を読み込みました
                        </div>
                    </div>
                </div>

                <div class="row g-3 mb-3">
                    <div class="col-md-3">
                        <label class="form-label small fw-bold">開始日 <span class="text-danger">*</span></label>
                        <input type="date" 
                               class="form-control" 
                               :class="{'is-invalid': errors.target_start_date || errors.date_range}"
                               v-model="localSettings.target_start_date"
                               @input="clearDateErrors">
                        <div class="invalid-feedback" v-if="errors.target_start_date">開始日を選択してください</div>
                    </div>
                    <div class="col-md-3">
                        <label class="form-label small fw-bold">締切日</label>
                        <input type="date" 
                               class="form-control" 
                               :class="{'is-invalid': errors.date_range}"
                               v-model="localSettings.target_end_date"
                               @input="clearDateErrors">
                    </div>
                    <div class="col-md-3">
                        <label class="form-label small fw-bold">平日稼働(h)</label>
                        <input type="number" class="form-control" v-model.number="localSettings.work_hours_weekday">
                    </div>
                    <div class="col-md-3">
                        <label class="form-label small fw-bold">休日稼働(h)</label>
                        <input type="number" class="form-control" v-model.number="localSettings.work_hours_holiday">
                    </div>
                </div>

                <div class="row g-3">
                    <div class="col-md-6">
                        <label class="form-label small fw-bold"><i class="bi bi-calendar-x me-1"></i>タスクを休む日 (この案件のみ)</label>
                        <div class="input-group input-group-sm mb-2">
                            <input type="date" class="form-control" v-model="tempRestDay">
                            <button class="btn btn-outline-primary" type="button" @click="addDay('rest')">追加</button>
                        </div>
                        <div class="d-flex flex-wrap gap-1 border rounded p-2 bg-light bg-opacity-10" style="min-height: 40px;">
                            <span v-for="d in restDayList" :key="d" class="badge bg-secondary d-flex align-items-center gap-1">
                                {{ d }} <i class="bi bi-x-circle cursor-pointer" @click="removeDay('rest', d)"></i>
                            </span>
                            <span v-if="restDayList.length === 0" class="text-muted x-small">未設定</span>
                        </div>
                    </div>
                    <div class="col-md-6">
                        <label class="form-label small fw-bold"><i class="bi bi-briefcase me-1"></i>仕事が休みの日 (全案件共通)</label>
                        <div class="input-group input-group-sm mb-2">
                            <input type="date" class="form-control" v-model="tempJobRestDay">
                            <button class="btn btn-outline-danger" type="button" @click="addDay('job')">追加</button>
                        </div>
                        <div class="d-flex flex-wrap gap-1 border rounded p-2 bg-light bg-opacity-10" style="min-height: 40px;">
                            <span v-for="d in jobRestDayList" :key="d" class="badge bg-danger d-flex align-items-center gap-1">
                                {{ d }} <i class="bi bi-x-circle cursor-pointer" @click="removeDay('job', d)"></i>
                            </span>
                            <span v-if="jobRestDayList.length === 0" class="text-muted x-small">未設定</span>
                        </div>
                    </div>
                </div>
            </div>
          </div>

          <div class="card">
            <div class="card-header d-flex justify-content-between align-items-center py-2">
                <span class="small fw-bold">工程定義 (タスク生成ルール)</span>
                <button class="btn btn-sm btn-outline-primary" @click="addProcess"><i class="bi bi-plus-lg"></i> 追加</button>
            </div>
            <div class="card-body p-0" style="max-height: 300px; overflow-y: auto;">
                <table class="table table-sm table-striped mb-0 text-center align-middle">
                    <thead class="sticky-top bg-card">
                        <tr>
                            <th width="50">順序</th>
                            <th>工程名</th>
                            <th width="80">個数</th>
                            <th width="80">工数(h)</th>
                            <th width="50"></th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr v-for="(proc, idx) in localProcesses" :key="idx">
                            <td><input type="number" class="form-control form-control-sm text-center px-1" v-model.number="proc.order"></td>
                            <td><input type="text" class="form-control form-control-sm" v-model="proc.name"></td>
                            <td><input type="number" class="form-control form-control-sm text-center px-1" v-model.number="proc.count"></td>
                            <td><input type="number" class="form-control form-control-sm text-center px-1" v-model.number="proc.hours"></td>
                            <td><button class="btn btn-link text-danger btn-sm p-0" @click="removeProcess(idx)"><i class="bi bi-x-lg"></i></button></td>
                        </tr>
                    </tbody>
                </table>
            </div>
          </div>

        </div>
        <div class="modal-footer border-top-0">
          <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">キャンセル</button>
          <button type="button" class="btn btn-primary" @click="handleRecalculate" :disabled="loading">
            <span v-if="loading" class="spinner-border spinner-border-sm me-1"></span>
            保存して再計算
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, defineExpose, defineProps, watch } from 'vue'
import { Modal } from 'bootstrap'

const props = defineProps(['allTags', 'initialSettings', 'isDarkMode'])
const emit = defineEmits(['recalculate'])

const modalRef = ref(null)
let modalInstance = null

const loading = ref(false)
const localSettings = ref({})
const localProcesses = ref([])
const errors = ref({})
const loadedFromCache = ref(false)

// 休日管理用
const tempRestDay = ref('')
const tempJobRestDay = ref('')
const restDayList = ref([])
const jobRestDayList = ref([])

// --- 保存・復元ロジック ---
const STORAGE_PREFIX = 'task_manager_calc_settings_'

const loadSettingsFromCache = (tag) => {
    if (!tag) return false
    const key = STORAGE_PREFIX + tag
    const cached = localStorage.getItem(key)
    if (cached) {
        try {
            const data = JSON.parse(cached)
            // 設定を上書き（ただしIDなどは上書きしないように注意）
            // target_start_date 等はキャッシュにあればそれを使う
            localSettings.value = { ...localSettings.value, ...data.settings }
            localProcesses.value = data.processes || []
            
            // 休日リストの復元
            restDayList.value = localSettings.value.rest_days ? localSettings.value.rest_days.split(',').map(d => d.trim()).filter(Boolean) : []
            jobRestDayList.value = localSettings.value.job_rest_days ? localSettings.value.job_rest_days.split(',').map(d => d.trim()).filter(Boolean) : []
            
            return true
        } catch (e) {
            console.error("Cache load error", e)
        }
    }
    return false
}

const saveSettingsToCache = (tag, settings, processes) => {
    if (!tag) return
    const key = STORAGE_PREFIX + tag
    const data = {
        settings: settings,
        processes: processes
    }
    localStorage.setItem(key, JSON.stringify(data))
}

// タグ変更を監視してキャッシュをロード
watch(() => localSettings.value.tag, (newTag) => {
    if (newTag) {
        loadedFromCache.value = loadSettingsFromCache(newTag)
    } else {
        loadedFromCache.value = false
    }
})

// 親から開くメソッド
const show = (settings, processes) => {
    errors.value = {}
    loadedFromCache.value = false
    
    localSettings.value = JSON.parse(JSON.stringify(settings || {}))
    
    // 文字列から配列へ変換
    restDayList.value = localSettings.value.rest_days ? localSettings.value.rest_days.split(',').map(d => d.trim()).filter(Boolean) : []
    jobRestDayList.value = localSettings.value.job_rest_days ? localSettings.value.job_rest_days.split(',').map(d => d.trim()).filter(Boolean) : []
    
    if (!localSettings.value.target_start_date) {
        localSettings.value.target_start_date = new Date().toISOString().split('T')[0]
    }
    
    localProcesses.value = JSON.parse(JSON.stringify(processes || []))
    
    // 初期表示時にプロセスが空の場合、かつキャッシュがあればロードを試みる
    if (localProcesses.value.length === 0 && localSettings.value.tag) {
        loadedFromCache.value = loadSettingsFromCache(localSettings.value.tag)
    }
    
    // それでも空ならデフォルト値をセット
    if (localProcesses.value.length === 0) {
        localProcesses.value = [
            { order: 1, name: 'ネーム', count: 20, hours: 0.5 },
            { order: 2, name: '下書き', count: 20, hours: 2 }
        ]
    }

    if (modalInstance) modalInstance.show()
}

const hide = () => {
    if (modalInstance) modalInstance.hide()
}

const addDay = (type) => {
    if (type === 'rest' && tempRestDay.value) {
        if (!restDayList.value.includes(tempRestDay.value)) {
            restDayList.value.push(tempRestDay.value)
            restDayList.value.sort()
        }
        tempRestDay.value = ''
    } else if (type === 'job' && tempJobRestDay.value) {
        if (!jobRestDayList.value.includes(tempJobRestDay.value)) {
            jobRestDayList.value.push(tempJobRestDay.value)
            jobRestDayList.value.sort()
        }
        tempJobRestDay.value = ''
    }
}

const removeDay = (type, day) => {
    if (type === 'rest') {
        restDayList.value = restDayList.value.filter(d => d !== day)
    } else {
        jobRestDayList.value = jobRestDayList.value.filter(d => d !== day)
    }
}

const addProcess = () => {
    localProcesses.value.push({ order: localProcesses.value.length + 1, name: '', count: 0, hours: 0 })
}
const removeProcess = (idx) => {
    localProcesses.value.splice(idx, 1)
}

const clearDateErrors = () => {
    errors.value.target_start_date = false
    errors.value.date_range = false
}

const validate = () => {
    errors.value = {}
    let isValid = true

    if (!localSettings.value.tag || !localSettings.value.tag.trim()) {
        errors.value.tag = true
        isValid = false
    }

    if (!localSettings.value.target_start_date) {
        errors.value.target_start_date = true
        isValid = false
    }

    if (localSettings.value.target_start_date && localSettings.value.target_end_date) {
        if (localSettings.value.target_start_date > localSettings.value.target_end_date) {
            errors.value.date_range = true
            isValid = false
        }
    }

    return isValid
}

const handleRecalculate = async () => {
    if (!validate()) return

    loading.value = true
    try {
        // 配列をカンマ区切り文字列に戻して保存
        localSettings.value.rest_days = restDayList.value.join(',')
        localSettings.value.job_rest_days = jobRestDayList.value.join(',')

        // ローカルストレージに保存 (次回自動ロード用)
        saveSettingsToCache(localSettings.value.tag, localSettings.value, localProcesses.value)

        await emit('recalculate', {
            settings: localSettings.value,
            processes: localProcesses.value
        })
        hide()
    } catch (e) {
        console.error(e)
        alert("処理中にエラーが発生しました: " + e.message)
    } finally {
        loading.value = false
    }
}

onMounted(() => {
    modalInstance = new Modal(modalRef.value)
})

defineExpose({ show, hide })
</script>

<style scoped>
.bg-card { background-color: var(--bg-card); color: var(--text-main); }
.x-small { font-size: 0.75rem; }
.cursor-pointer { cursor: pointer; }
.cursor-pointer:hover { opacity: 0.7; }
</style>
