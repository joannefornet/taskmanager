<template>
  <div class="h-100 d-flex flex-column">
    <div class="view-header flex-shrink-0 d-flex justify-content-between align-items-center">
        <h1 class="view-title">
            <i class="bi bi-cash-coin text-primary"></i> 支出管理台帳
        </h1>
        <div class="d-flex align-items-center gap-2">
            <button class="btn btn-sm btn-outline-success" @click="openImportModal">
                <i class="bi bi-file-earmark-spreadsheet"></i> CSV取込
            </button>
            
            <button class="help-btn" @click="taskStore.openTutorial" title="ガイドを表示">
                <i class="bi bi-question-lg"></i>
            </button>
        </div>
    </div>

    <div class="row g-3 flex-grow-1 overflow-hidden" style="min-height: 0;">
        <div class="col-md-5 d-flex flex-column h-100" style="min-height: 0;">
            
            <div class="card mb-3 flex-shrink-0">
                <div class="card-header py-2 fw-bold small bg-light">新規登録</div>
                <div class="card-body">
                    <form @submit.prevent="handleSubmit" class="row g-2">
                        <div class="col-md-4">
                            <label class="form-label small mb-1">種別</label>
                            <select class="form-select form-select-sm" v-model="form.type" required>
                                <option value="expense">支出</option>
                                <option value="income">収入</option>
                                <option value="other">その他</option>
                            </select>
                        </div>
                        <div class="col-md-4">
                            <label class="form-label small mb-1">日付</label>
                            <input type="date" class="form-control form-select-sm" v-model="form.date" required>
                        </div>
                        <div class="col-md-4">
                            <label class="form-label small mb-1">金額</label>
                            <input type="number" class="form-control form-select-sm" v-model.number="form.amount" required min="0">
                        </div>
                        
                        <div class="col-md-6">
                            <label class="form-label small mb-1">名称 (何に使った？)</label>
                            <input type="text" class="form-control form-select-sm" v-model="form.description" required>
                        </div>
                        <div class="col-md-6">
                            <label class="form-label small mb-1">タグ</label>
                            <input type="text" class="form-control form-select-sm" list="tagList" v-model="form.tags" placeholder="食費, 交通費...">
                            <datalist id="tagList">
                                <option v-for="tag in expStore.allTags" :key="tag" :value="tag"></option>
                            </datalist>
                        </div>

                        <div v-if="form.type === 'expense'" class="col-12 border-top pt-2 mt-2">
                            <div class="d-flex align-items-center gap-3">
                                <div class="form-check">
                                    <input class="form-check-input" type="checkbox" id="isDeductible" v-model="form.is_deductible">
                                    <label class="form-check-label small" for="isDeductible">経費にする</label>
                                </div>
                                <div class="flex-grow-1" v-if="form.is_deductible">
                                    <select class="form-select form-select-sm" v-model="form.expense_category">
                                        <option value="">経費の種類を選択...</option>
                                        <option value="transportation">交通費</option>
                                        <option value="supplies">消耗品費</option>
                                        <option value="entertainment">交際費</option>
                                        <option value="other">その他</option>
                                    </select>
                                </div>
                            </div>
                        </div>

                        <div class="col-12 mt-3 text-end">
                            <button type="submit" class="btn btn-primary btn-sm px-4">
                                <i class="bi bi-plus-lg"></i> 登録
                            </button>
                        </div>
                    </form>
                </div>
            </div>

            <div class="card flex-grow-1 d-flex flex-column overflow-hidden" style="min-height: 0;">
                <div class="card-header py-2 fw-bold small bg-light d-flex justify-content-between">
                    <span>履歴</span>
                    <span class="badge bg-secondary">{{ expStore.expenditures.length }} 件</span>
                </div>
                <div class="card-body p-0 overflow-auto">
                    <table class="table table-sm table-hover table-striped mb-0 small align-middle">
                        <thead class="sticky-top bg-card">
                            <tr>
                                <th>日付</th>
                                <th>種別</th>
                                <th>名称</th>
                                <th class="text-end">金額</th>
                                <th class="text-center" width="40"></th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr v-for="item in expStore.expenditures" :key="item.id">
                                <td>{{ item.date }}</td>
                                <td>
                                    <span class="badge" 
                                        :class="{
                                            'bg-danger': item.type === 'expense',
                                            'bg-success': item.type === 'income',
                                            'bg-secondary': item.type === 'other'
                                        }">
                                        {{ typeLabels[item.type] }}
                                    </span>
                                    <span v-if="item.is_deductible" class="badge bg-warning text-dark ms-1" style="font-size: 0.6rem;">経費</span>
                                </td>
                                <td>
                                    <div>{{ item.description }}</div>
                                    <div class="text-muted" style="font-size: 0.7rem;" v-if="item.tags">{{ item.tags }}</div>
                                </td>
                                <td class="text-end" :class="{'text-danger': item.type === 'expense', 'text-success': item.type === 'income'}">
                                    {{ item.type === 'expense' ? '-' : '+' }}{{ item.amount.toLocaleString() }}
                                </td>
                                <td class="text-center">
                                    <button class="btn btn-link text-danger p-0" @click="deleteItem(item.id)">
                                        <i class="bi bi-trash"></i>
                                    </button>
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        </div>

        <div class="col-md-7 d-flex flex-column h-100 gap-3" style="min-height: 0;">
            <div class="card flex-grow-1 overflow-hidden">
                <div class="card-header py-2 fw-bold small">資産推移 (累積)</div>
                <div class="card-body p-2 position-relative" style="min-height: 0;">
                    <KpiChart type="line" :data="savingsChartData" :options="lineChartOptions" />
                </div>
            </div>

            <div class="card flex-grow-1 overflow-hidden">
                <div class="card-header py-2 fw-bold small">月次収支バランス</div>
                <div class="card-body p-2 position-relative" style="min-height: 0;">
                    <KpiChart type="bar" :data="monthlyChartData" :options="barChartOptions" />
                </div>
            </div>
        </div>
    </div>

    <div class="modal fade" id="csvImportModal" tabindex="-1" ref="importModalRef">
        <div class="modal-dialog modal-lg">
            <div class="modal-content">
                <div class="modal-header">
                    <h5 class="modal-title">CSV 一括登録</h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                </div>
                <div class="modal-body">
                    <div class="mb-4">
                        <label class="form-label small fw-bold">1. サービス選択</label>
                        <select class="form-select mb-2" v-model="importServiceId">
                            <option v-for="svc in SERVICES" :key="svc.id" :value="svc.id">
                                {{ svc.name }}
                            </option>
                        </select>
                        
                        <label class="form-label small fw-bold">2. ファイル選択</label>
                        <input type="file" class="form-control" accept=".csv" @change="onFileChange">
                        <div class="form-text small" v-if="selectedService">
                            想定エンコード: {{ selectedService.encoding }} 
                            (※文字化けする場合はテキストエディタでUTF-8に変換してください)
                        </div>
                    </div>

                    <div v-if="previewData.length > 0">
                        <h6 class="border-bottom pb-2 mb-2">プレビュー ({{ previewData.length }}件)</h6>
                        <div class="table-responsive" style="max-height: 300px;">
                            <table class="table table-sm table-striped small">
                                <thead>
                                    <tr>
                                        <th>日付</th>
                                        <th>種別</th>
                                        <th>金額</th>
                                        <th>内容</th>
                                        <th>タグ</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <tr v-for="(row, i) in previewData" :key="i">
                                        <td>{{ row.date }}</td>
                                        <td>
                                            <span :class="row.type==='expense'?'text-danger':'text-success'">
                                                {{ row.type==='expense'?'支出':'収入' }}
                                            </span>
                                        </td>
                                        <td>{{ row.amount.toLocaleString() }}</td>
                                        <td>{{ row.description }}</td>
                                        <td>{{ row.tags }}</td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">キャンセル</button>
                    <button type="button" class="btn btn-primary" 
                            :disabled="previewData.length === 0 || isImporting"
                            @click="executeImport">
                        <span v-if="isImporting" class="spinner-border spinner-border-sm me-1"></span>
                        {{ previewData.length }}件を登録
                    </button>
                </div>
            </div>
        </div>
    </div>

  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { Modal } from 'bootstrap'
import { useExpenditureStore } from '@/stores/expenditureStore'
import { useTaskStore } from '@/stores/taskStore' 
import KpiChart from '@/components/Kpi/KpiChart.vue'
import { SERVICES, parseCSV } from '@/utils/csvParser'

const expStore = useExpenditureStore()
const taskStore = useTaskStore() 
const typeLabels = { expense: '支出', income: '収入', other: 'その他' }

const form = ref({
    type: 'expense',
    date: new Date().toISOString().split('T')[0],
    amount: 0,
    description: '',
    tags: '',
    is_deductible: false,
    expense_category: ''
})

const handleSubmit = async () => {
    try {
        await expStore.add({
            id: Date.now(),
            ...form.value
        })
        const currentDate = form.value.date
        form.value = {
            type: 'expense',
            date: currentDate,
            amount: 0,
            description: '',
            tags: '',
            is_deductible: false,
            expense_category: ''
        }
    } catch (e) {
        alert("登録エラー: " + e)
    }
}

const deleteItem = async (id) => {
    if (confirm("削除しますか？")) {
        await expStore.remove(id)
    }
}

const importModalRef = ref(null)
let importModalInstance = null
const importServiceId = ref('paypay')
const previewData = ref([])
const isImporting = ref(false)

const selectedService = computed(() => SERVICES.find(s => s.id === importServiceId.value))

const openImportModal = () => {
    previewData.value = []
    if (!importModalInstance) importModalInstance = new Modal(importModalRef.value)
    importModalInstance.show()
}

const onFileChange = (e) => {
    const file = e.target.files[0]
    if (!file) return;

    const encoding = selectedService.value?.encoding || 'UTF-8';
    const reader = new FileReader();
    
    reader.onload = (evt) => {
        try {
            const text = evt.target.result;
            previewData.value = parseCSV(importServiceId.value, text);
            if (previewData.value.length === 0) {
                alert("有効なデータが見つかりませんでした。フォーマットを確認してください。");
            }
        } catch (err) {
            alert("解析エラー: " + err.message);
        }
    };
    
    reader.readAsText(file, encoding);
}

const executeImport = async () => {
    if (!confirm(`${previewData.value.length}件のデータを登録しますか？`)) return;
    
    isImporting.value = true;
    try {
        for (const item of previewData.value) {
            await expStore.add({
                id: Date.now() + Math.floor(Math.random() * 1000), 
                ...item
            });
        }
        alert("登録が完了しました");
        importModalInstance.hide();
        previewData.value = [];
    } catch (e) {
        alert("一部のデータ登録に失敗しました: " + e);
    } finally {
        isImporting.value = false;
    }
}

const savingsChartData = computed(() => {
    const sorted = [...expStore.expenditures].sort((a, b) => new Date(a.date) - new Date(b.date))
    const dailyMap = {}
    sorted.forEach(item => {
        if (!dailyMap[item.date]) dailyMap[item.date] = 0
        if (item.type === 'income') dailyMap[item.date] += item.amount
        if (item.type === 'expense') dailyMap[item.date] -= item.amount
    })
    const labels = Object.keys(dailyMap).sort()
    const data = []
    let currentTotal = 0
    labels.forEach(date => {
        currentTotal += dailyMap[date]
        data.push(currentTotal)
    })
    return {
        labels,
        datasets: [{
            label: '貯蓄残高推移',
            data: data,
            borderColor: '#4bc0c0',
            backgroundColor: 'rgba(75, 192, 192, 0.2)',
            fill: true,
            tension: 0.1
        }]
    }
})

const monthlyChartData = computed(() => {
    const monthlyMap = {} 
    expStore.expenditures.forEach(item => {
        const month = item.date.substring(0, 7)
        if (!monthlyMap[month]) monthlyMap[month] = { income: 0, expense: 0 }
        if (item.type === 'income') monthlyMap[month].income += item.amount
        if (item.type === 'expense') monthlyMap[month].expense += item.amount
    })
    const labels = Object.keys(monthlyMap).sort()
    const incomeData = labels.map(m => monthlyMap[m].income)
    const expenseData = labels.map(m => monthlyMap[m].expense)
    return {
        labels,
        datasets: [
            { label: '収入', data: incomeData, backgroundColor: 'rgba(75, 192, 192, 0.6)' },
            { label: '支出', data: expenseData, backgroundColor: 'rgba(255, 99, 132, 0.6)' }
        ]
    }
})

const isDarkMode = computed(() => document.body.classList.contains('dark-mode'))
const textColor = computed(() => isDarkMode.value ? '#c0caf5' : '#666')
const gridColor = computed(() => isDarkMode.value ? '#414868' : '#e0e0e0')

const commonOptions = computed(() => ({
    maintainAspectRatio: false,
    plugins: {
        legend: { labels: { color: textColor.value } },
        tooltip: {
            callbacks: { label: (ctx) => `${ctx.dataset.label}: ${ctx.parsed.y.toLocaleString()} 円` }
        }
    },
    scales: {
        x: { ticks: { color: textColor.value }, grid: { color: gridColor.value } },
        y: { ticks: { color: textColor.value }, grid: { color: gridColor.value } }
    }
}))

const lineChartOptions = computed(() => ({ ...commonOptions.value, interaction: { mode: 'index', intersect: false } }))
const barChartOptions = computed(() => ({ ...commonOptions.value }))

onMounted(() => {
    expStore.fetchExpenditures()
})
</script>

<style scoped>
.bg-card { background-color: var(--bg-card); color: var(--text-main); }
</style>
