<template>
  <div class="kpi-container h-100 d-flex flex-column">
    <div class="view-header flex-shrink-0">
        <h1 class="view-title">
            <i class="bi bi-graph-up text-primary"></i> KPI ダッシュボード
        </h1>
        
        <div class="btn-group btn-group-sm mx-3" role="group">
            <input type="radio" class="btn-check" name="kpiMode" id="modeActual" value="actual" v-model="displayMode" autocomplete="off">
            <label class="btn btn-outline-primary" for="modeActual">実績</label>

            <input type="radio" class="btn-check" name="kpiMode" id="modePlan" value="plan" v-model="displayMode" autocomplete="off">
            <label class="btn btn-outline-primary" for="modePlan">予定</label>

            <input type="radio" class="btn-check" name="kpiMode" id="modeComp" value="comparison" v-model="displayMode" autocomplete="off">
            <label class="btn btn-outline-primary" for="modeComp">予実</label>

            <input type="radio" class="btn-check" name="kpiMode" id="modeRetro" value="retrospective" v-model="displayMode" autocomplete="off">
            <label class="btn btn-outline-primary" for="modeRetro"><i class="bi bi-journal-text me-1"></i>振り返り</label>
        </div>

        <div class="btn-group btn-group-sm ms-auto" v-if="displayMode !== 'retrospective'">
            <button class="btn btn-outline-secondary" @click="changeMonth(-1)"><i class="bi bi-chevron-left"></i></button>
            <button class="btn btn-outline-secondary disabled fw-bold" style="min-width: 100px;">{{ selectedDateStr }}</button>
            <button class="btn btn-outline-secondary" @click="changeMonth(1)"><i class="bi bi-chevron-right"></i></button>
        </div>
        
        <div class="ms-auto d-flex gap-2 align-items-center" v-else>
             <button v-if="retroTag" class="btn btn-sm btn-outline-secondary" @click="clearRetroSelection">
                <i class="bi bi-grid-fill me-1"></i>一覧に戻る
             </button>
             <div v-if="retroTag" class="fw-bold text-primary px-2 border-start border-end">
                {{ retroTag }}
             </div>
        </div>

        <button class="help-btn ms-2" @click="taskStore.openTutorial" title="ガイドを表示">
            <i class="bi bi-question-lg"></i>
        </button>
    </div>

    <div v-if="displayMode === 'retrospective'" class="flex-grow-1 overflow-hidden p-2 d-flex flex-column" style="min-height: 0;">
        <div v-if="!retroTag" class="h-100 d-flex flex-column">
            <div class="card mb-3 shadow-sm flex-shrink-0">
                <div class="card-body py-2">
                    <div class="row g-2 align-items-center">
                        <div class="col-md-3">
                            <div class="input-group input-group-sm">
                                <span class="input-group-text"><i class="bi bi-search"></i></span>
                                <input type="text" class="form-control" 
                                       v-model="retroSearchQuery" placeholder="案件名...">
                            </div>
                        </div>
                        <div class="col-md-2">
                            <input type="number" class="form-control form-control-sm" 
                                   v-model="retroSearchYear" placeholder="年 (YYYY)" min="2000" max="2100">
                        </div>
                        <div class="col-md-2">
                            <select class="form-select form-select-sm" v-model="retroSearchMonth">
                                <option value="">月 (全て)</option>
                                <option v-for="m in 12" :key="m" :value="m">{{ m }}月</option>
                            </select>
                        </div>
                        <div class="col-md-auto ms-auto d-flex align-items-center gap-2">
                            <span class="small text-muted">開始日:</span>
                            <div class="btn-group btn-group-sm">
                                <button type="button" class="btn btn-outline-secondary" 
                                        :class="{active: retroSortOrder === 'desc'}" 
                                        @click="retroSortOrder = 'desc'"
                                        title="新しい順 (降順)">
                                    <i class="bi bi-sort-numeric-up-alt"></i>
                                </button>
                                <button type="button" class="btn btn-outline-secondary" 
                                        :class="{active: retroSortOrder === 'asc'}" 
                                        @click="retroSortOrder = 'asc'"
                                        title="古い順 (昇順)">
                                    <i class="bi bi-sort-numeric-down"></i>
                                </button>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <div class="overflow-auto flex-grow-1 p-1">
                <div v-for="group in groupedProjects" :key="group.year" class="mb-4">
                    <div class="d-flex align-items-center mb-2">
                        <h5 class="mb-0 fw-bold text-secondary me-3">{{ group.year }}</h5>
                        <div class="flex-grow-1 border-bottom"></div>
                    </div>
                    <div class="row g-3">
                        <div class="col-md-6 col-lg-4 col-xl-3" v-for="proj in group.projects" :key="proj.tag">
                            <div class="card h-100 project-card shadow-sm cursor-pointer" @click="selectRetroTag(proj.tag)">
                                <div class="card-body">
                                    <div class="d-flex justify-content-between align-items-start mb-2">
                                        <h6 class="card-title fw-bold mb-0 text-truncate" :title="proj.tag">{{ proj.tag }}</h6>
                                        <span v-if="proj.isComplete" class="badge bg-success">完了</span>
                                        <span v-else class="badge bg-primary">進行中</span>
                                    </div>
                                    <div class="small text-muted mb-3">
                                        <div><i class="bi bi-calendar3 me-1"></i> {{ proj.startDate }} 〜 {{ proj.endDate || '未定' }}</div>
                                        <div><i class="bi bi-list-task me-1"></i> {{ proj.doneCount }} / {{ proj.totalCount }} タスク</div>
                                    </div>
                                    <div class="progress" style="height: 6px;">
                                        <div class="progress-bar" :class="proj.progress >= 100 ? 'bg-success' : 'bg-primary'"
                                             role="progressbar" 
                                             :style="{ width: proj.progress + '%' }"></div>
                                    </div>
                                    <div class="text-end mt-1" style="font-size: 0.75rem;">
                                        進捗: {{ Math.round(proj.progress) }}%
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
                <div v-if="groupedProjects.length === 0" class="text-center text-muted py-5">
                    条件に一致するプロジェクトが見つかりません
                </div>
            </div>
        </div>

        <div v-else class="h-100 d-flex flex-column gap-3 overflow-hidden">
            <div class="card p-3 shadow-sm flex-shrink-0">
                <div class="d-flex justify-content-between align-items-center mb-3">
                    <h6 class="section-title mb-0 d-flex align-items-center flex-wrap">
                        <i class="bi bi-bar-chart-fill me-2"></i>
                        <a href="#" class="text-decoration-none" 
                           :class="retroDrillLevel === 0 ? 'text-secondary pe-none fw-bold' : ''"
                           @click.prevent="setRetroLevel(0)">
                           全グループ
                        </a>
                        <template v-if="retroDrillLevel > 0">
                            <i class="bi bi-chevron-right mx-2 small text-muted"></i>
                            <a href="#" class="text-decoration-none" 
                               :class="retroDrillLevel === 1 ? 'text-secondary pe-none fw-bold' : ''"
                               @click.prevent="setRetroLevel(1)">
                               {{ retroFilterGroup || '未分類' }}
                            </a>
                        </template>
                        <template v-if="retroDrillLevel > 1">
                            <i class="bi bi-chevron-right mx-2 small text-muted"></i>
                            <span class="text-secondary fw-bold">
                                {{ retroFilterProcess || '未分類' }} (日次)
                            </span>
                        </template>
                    </h6>
                    <button v-if="retroDrillLevel > 0" class="btn btn-sm btn-outline-secondary" @click="goBackRetroDrill">
                        <i class="bi bi-arrow-return-left"></i> 戻る
                    </button>
                </div>
                <div class="row g-3">
                    <div class="col-md-3 d-flex flex-column gap-3 justify-content-center">
                        <div class="kpi-info-block border rounded p-2">
                            <div class="kpi-info-label">完了/全タスク</div>
                            <div class="kpi-info-value">{{ retroStats.doneTasks }} <span class="fs-6 text-muted">/ {{ retroStats.totalTasks }}</span></div>
                        </div>
                        <div class="kpi-info-block border rounded p-2">
                            <div class="kpi-info-label">遅延タスク</div>
                            <div class="kpi-info-value text-danger">{{ retroStats.delayedTasks }} <span class="fs-6 text-muted">件</span></div>
                        </div>
                        <div class="kpi-info-block border rounded p-2">
                            <div class="kpi-info-label">実績 / 予定工数</div>
                            <div class="kpi-info-value text-primary">
                                {{ retroStats.totalActual.toFixed(1) }} 
                                <span class="fs-6 text-muted">/ {{ retroStats.totalPlan.toFixed(1) }} h</span>
                            </div>
                        </div>
                    </div>
                    <div class="col-md-9" style="height: 250px; position: relative;">
                        <KpiChart 
                            :type="retroDrillLevel === 2 ? 'bar' : 'bar'" 
                            :data="retroChartData" 
                            :options="retroChartOptions" 
                            @chart-click="onRetroChartClick" 
                        />
                    </div>
                </div>
            </div>

            <div class="row g-3 flex-grow-1" style="min-height: 0;">
                <div class="col-md-6 h-100 d-flex flex-column">
                    <div class="card shadow-sm h-100 d-flex flex-column">
                        <div class="card-header bg-light d-flex justify-content-between align-items-center py-2">
                            <span class="fw-bold small"><i class="bi bi-clipboard-data-fill me-2"></i>プロジェクト総評 & KPT</span>
                            <button class="btn btn-primary btn-sm px-3" @click="saveOverallReview">
                                <i class="bi bi-save"></i> 一括保存
                            </button>
                        </div>
                        <div class="card-body d-flex flex-column p-2 gap-2 overflow-auto">
                            <div class="border rounded p-2 bg-light bg-opacity-25 flex-shrink-0">
                                <label class="form-label small fw-bold mb-1 text-primary">Summary</label>
                                <textarea class="form-control form-control-sm" rows="2" 
                                          v-model="reviewsData['__OVERALL__']" 
                                          placeholder="今回のプロジェクトの全体的な感想..."></textarea>
                            </div>
                            <div class="row g-2 flex-grow-1">
                                <div class="col-md-12 h-50 d-flex gap-2">
                                    <div class="flex-fill border rounded p-2 bg-white d-flex flex-column">
                                        <label class="form-label small fw-bold mb-1 text-success">Keep (良かったこと)</label>
                                        <textarea class="form-control form-control-sm flex-grow-1" 
                                                  v-model="reviewsData['__KPT_KEEP__']" 
                                                  placeholder="・継続したい点&#13;&#10;・上手くいった点"></textarea>
                                    </div>
                                    <div class="flex-fill border rounded p-2 bg-white d-flex flex-column">
                                        <label class="form-label small fw-bold mb-1 text-danger">Problem (悪かったこと)</label>
                                        <textarea class="form-control form-control-sm flex-grow-1" 
                                                  v-model="reviewsData['__KPT_PROBLEM__']" 
                                                  placeholder="・問題点&#13;&#10;・失敗した点"></textarea>
                                    </div>
                                </div>
                                <div class="col-md-12 h-50">
                                    <div class="h-100 border rounded p-2 bg-white d-flex flex-column">
                                        <label class="form-label small fw-bold mb-1 text-info">Try (次やること)</label>
                                        <textarea class="form-control form-control-sm flex-grow-1" 
                                                  v-model="reviewsData['__KPT_TRY__']" 
                                                  placeholder="・改善策&#13;&#10;・次回挑戦すること"></textarea>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
                <div class="col-md-6 h-100 d-flex flex-column">
                    <div class="card shadow-sm flex-grow-1 d-flex flex-column" style="min-height: 0;">
                        <div class="card-header bg-light fw-bold d-flex align-items-center py-2 small">
                            <i class="bi bi-list-check me-2"></i>工程別振り返り
                        </div>
                        <div class="card-body p-0 overflow-auto">
                            <table class="table table-hover mb-0 align-middle small">
                                <thead class="table-light sticky-top">
                                    <tr>
                                        <th style="width: 25%;">工程名</th>
                                        <th style="width: 20%;" class="text-center">予実(h)</th>
                                        <th>メモ</th>
                                        <th style="width: 40px;"></th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <tr v-for="proc in retroProcessList" :key="proc.name">
                                        <td class="fw-bold">
                                            {{ proc.name }}
                                            <div class="progress mt-1" style="height: 3px;">
                                                <div class="progress-bar" :style="{width: (proc.done/proc.total*100) + '%'}"></div>
                                            </div>
                                        </td>
                                        <td class="text-center">
                                            {{ proc.actual.toFixed(1) }} <span class="text-muted">/ {{ proc.plan.toFixed(1) }}</span>
                                        </td>
                                        <td>
                                            <textarea class="form-control form-control-sm" rows="1" 
                                                      v-model="reviewsData[proc.name]"
                                                      placeholder="コメント..."
                                                      style="resize: none;"></textarea>
                                        </td>
                                        <td>
                                            <button class="btn btn-link text-primary p-0" @click="saveReview(proc.name)">
                                                <i class="bi bi-save"></i>
                                            </button>
                                        </td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <div v-else class="flex-grow-1 d-flex flex-column gap-3 overflow-hidden pb-2" style="min-height: 0;">
        
        <div class="flex-grow-1" style="min-height: 0; flex-basis: 0;">
            <div class="card h-100 shadow-sm overflow-hidden" :class="{'bg-dark text-white': isDarkMode}">
                <div class="card-body p-0 d-flex">
                    
                    <div class="p-3 d-flex gap-3 align-items-center border-end" style="flex: 1; min-width: 0;">
                        <UserIcon :user="targetUser" :size="150" class="shadow-sm flex-shrink-0" />
                        
                        <div class="d-flex flex-column flex-grow-1" style="min-width: 0;">
                            <div class="d-flex flex-column align-items-end text-end mb-2">
                                <div class="fw-bold text-truncate display-6 mb-0" style="line-height: 1.2;">{{ targetUser.display_name }}</div>
                                <div class="text-secondary small fw-bold mb-1">{{ targetUser.user_id }}</div>
                                <div class="d-flex gap-1 align-items-center">
                                    <span class="badge bg-info text-dark border" title="Tier">Tier {{ targetUser.tier || 4 }}</span>
                                    <div class="badge bg-secondary fw-normal">{{ targetUser.base_name || '未所属' }}</div>
                                </div>
                            </div>
                            
                            <div class="text-muted text-break text-start pt-2 border-top" 
                                 style="line-height: 1.4; font-size: 0.9rem; white-space: pre-wrap;">
                                {{ targetUser.bio || '' }}
                            </div>
                        </div>
                    </div>

                    <div class="p-3 d-flex flex-column align-items-center justify-content-center border-end" style="flex: 1; min-width: 0;">
                        <div class="text-center mb-3">
                            <div class="text-muted mb-0 fs-6">累計作業時間</div>
                            <div class="fw-bold" style="font-family: 'Orbitron', monospace; font-size: 4rem; line-height: 1;">
                                {{ personalStats.totalHours }}<span class="fs-3 ms-2 text-muted">h</span>
                            </div>
                        </div>
                        
                        <div class="w-100 px-3" style="max-width: 350px;">
                            <div class="small text-muted mb-1 fw-bold border-bottom pb-1">
                                <i class="bi bi-trophy-fill text-warning me-1"></i>タグ別ランキング
                            </div>
                            <div v-for="(rank, idx) in personalStats.ranking" :key="rank.tag" class="d-flex justify-content-between align-items-center mb-1">
                                <div class="d-flex align-items-center text-truncate pe-2">
                                    <span class="badge rounded-pill me-2 fs-6" 
                                          :class="idx===0?'bg-warning text-dark':(idx===1?'bg-secondary':'bg-light text-dark border')"
                                          style="width: 20px; height: 20px; display: flex; align-items: center; justify-content: center; font-size: 0.7rem;">
                                        {{ idx + 1 }}
                                    </span>
                                    <span class="text-truncate small fw-bold" :title="rank.tag">{{ rank.tag }}</span>
                                </div>
                                <span class="fw-bold small text-nowrap">{{ rank.hours }} <span class="text-muted x-small">h</span></span>
                            </div>
                            <div v-if="personalStats.ranking.length === 0" class="text-muted x-small text-center">データなし</div>
                        </div>
                    </div>

                    <div class="p-3 d-flex flex-column" style="flex: 2; min-width: 0;">
                        <div class="small fw-bold text-muted mb-2 ps-2 border-start border-4 border-primary d-flex justify-content-between align-items-center">
                            <span>
                                {{ groupStore.myBase ? groupStore.myBase.name : '全社' }} メンバー稼働状況
                                <span class="badge bg-light text-dark border ms-2 cursor-pointer" @click="selectedUserId = authStore.user.user_id">自分に戻る</span>
                            </span>
                            <span class="badge bg-light text-dark border">{{ displayMode === 'plan' ? '予定' : '実績' }}</span>
                        </div>
                        <div class="flex-grow-1 overflow-auto custom-scrollbar px-1">
                            <div v-for="row in summaryTableData" :key="row.assignee_id" 
                                 class="d-flex justify-content-between align-items-center py-2 border-bottom border-light cursor-pointer member-row"
                                 :class="{'bg-primary bg-opacity-10': selectedUserId === row.assignee_id}"
                                 @click="selectUser(row.assignee_id)">
                                <div class="d-flex align-items-center gap-3 overflow-hidden">
                                    <UserIcon :user="getUserByName(row.assignee_name)" :size="32" :preview-image="null" class="flex-shrink-0" />
                                    <div class="d-flex flex-column overflow-hidden">
                                        <span class="fw-bold text-truncate">{{ row.assignee_name }}</span>
                                        <span class="x-small text-muted">Tier {{ row.tier || 4 }}</span>
                                    </div>
                                </div>
                                <div class="fw-bold fs-5 text-nowrap">
                                    {{ displayMode === 'plan' ? row.plan.toFixed(1) : row.actual.toFixed(1) }} 
                                    <span class="small text-muted" style="font-size: 0.7rem;">h</span>
                                </div>
                            </div>
                        </div>
                    </div>

                </div>
            </div>
        </div>

        <div class="row g-3 flex-grow-1" style="min-height: 0; flex-basis: 0;">
            <div class="col-md-4 h-100">
                <div class="kpi-card">
                    <h6 class="section-title mb-2 justify-content-center">{{ chartTitle }} (割合)</h6>
                    <div style="flex-grow: 1; position: relative; min-height: 0; overflow: hidden;">
                        <KpiChart type="doughnut" :data="chartDataMain" :options="doughnutOptions" @chart-click="onChartClick" />
                    </div>
                </div>
            </div>
            <div class="col-md-4 h-100">
                <div class="kpi-card">
                    <h6 class="section-title mb-2 justify-content-center">{{ chartTitle }} (時間)</h6>
                    <div style="flex-grow: 1; position: relative; min-height: 0; overflow: hidden;">
                        <KpiChart type="bar" :data="chartDataMain" :options="barOptions" @chart-click="onChartClick" />
                    </div>
                </div>
            </div>
            
            <div class="col-md-4 h-100">
                <div class="kpi-card p-4 d-flex flex-column gap-3">
                    <div class="drilldown-nav mb-2">
                        <nav aria-label="breadcrumb">
                            <ol class="breadcrumb mb-0 align-items-center justify-content-end">
                                <li class="breadcrumb-item">
                                    <a href="#" @click.prevent="resetDrilldown" :class="{'fw-bold text-decoration-none text-body': drilldownLevel === 0}">全案件</a>
                                </li>
                                <li v-if="drilldownLevel > 0" class="breadcrumb-item">
                                    <a href="#" v-if="drilldownLevel > 1" @click.prevent="drilldownLevel = 1">{{ filterTag }}</a>
                                    <span v-else class="fw-bold">{{ filterTag }}</span>
                                </li>
                                <li v-if="drilldownLevel === 2" class="breadcrumb-item active" aria-current="page">
                                    {{ filterProcess || '未分類' }}
                                </li>
                                <li v-if="drilldownLevel > 0" class="ms-2">
                                    <button class="btn btn-sm btn-outline-secondary py-0 px-2" @click="resetDrilldown" style="font-size: 0.7rem;">解除</button>
                                </li>
                            </ol>
                        </nav>
                    </div>

                    <div class="flex-grow-1 d-flex flex-column justify-content-around py-2">
                        <div class="kpi-info-block text-end px-2">
                            <div class="kpi-info-label mb-0 fs-6">今月</div>
                            <div class="kpi-info-value text-primary display-5 fw-bold" style="letter-spacing: -1px;">
                                <span v-if="displayMode === 'comparison'">
                                    {{ kpiStats.monthlyValue.plan.toFixed(1) }} <small class="fs-4 text-muted">/ {{ kpiStats.monthlyValue.actual.toFixed(1) }} h</small>
                                </span>
                                <span v-else>
                                    {{ kpiStats.monthlyValue.toFixed(1) }} <small class="fs-4 text-muted">h</small>
                                </span>
                            </div>
                        </div>
                        <div class="kpi-info-block text-end px-2 border-top border-light pt-3">
                            <div class="kpi-info-label mb-0 fs-6">今週</div>
                            <div class="kpi-info-value text-success display-5 fw-bold" style="letter-spacing: -1px;">
                                <span v-if="displayMode === 'comparison'">
                                    {{ kpiStats.weeklyValue.plan.toFixed(1) }} <small class="fs-4 text-muted">/ {{ kpiStats.weeklyValue.actual.toFixed(1) }} h</small>
                                </span>
                                <span v-else>
                                    {{ kpiStats.weeklyValue.toFixed(1) }} <small class="fs-4 text-muted">h</small>
                                </span>
                            </div>
                        </div>
                        <div class="kpi-info-block text-end px-2 border-top border-light pt-3">
                            <div class="kpi-info-label mb-0 fs-6">今日</div>
                            <div class="kpi-info-value text-info display-5 fw-bold" style="letter-spacing: -1px;">
                                <span v-if="displayMode === 'comparison'">
                                    {{ kpiStats.dailyValue.plan.toFixed(1) }} <small class="fs-4 text-muted">/ {{ kpiStats.dailyValue.actual.toFixed(1) }} h</small>
                                </span>
                                <span v-else>
                                    {{ kpiStats.dailyValue.toFixed(1) }} <small class="fs-4 text-muted">h</small>
                                </span>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>

        <div class="row g-3 flex-grow-1" style="min-height: 0; flex-basis: 0;">
            <div class="col-12 h-100">
                <div class="kpi-card">
                     <h6 class="section-title mb-2 justify-content-center">{{ selectedDateStr }} 日別実績</h6>
                     <div style="flex-grow: 1; position: relative; min-height: 0;">
                        <KpiChart type="bar" :data="chartDataDaily" :options="dailyChartOptions" />
                     </div>
                </div>
            </div>
        </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch, reactive } from 'vue'
import { useTaskStore } from '@/stores/taskStore'
import { useAuthStore } from '@/stores/authStore'
import { useGroupStore } from '@/stores/groupStore'
import KpiChart from '@/components/Kpi/KpiChart.vue'
import UserIcon from '@/components/Common/UserIcon.vue' 

const taskStore = useTaskStore()
const authStore = useAuthStore() 
const groupStore = useGroupStore()
const selectedMonth = ref(new Date())
const isDarkMode = ref(document.body.classList.contains('dark-mode'))

const drilldownLevel = ref(0)
const filterTag = ref('')
const filterProcess = ref('')

const displayMode = ref('actual')

// --- Retro (振り返り) Mode Variables ---
const retroTag = ref('')
const retroDrillLevel = ref(0) 
const retroFilterGroup = ref('')
const retroFilterProcess = ref('') 
const reviewsData = reactive({}) 

const retroSearchQuery = ref('')
const retroSearchYear = ref('')
const retroSearchMonth = ref('')
const retroSortOrder = ref('desc') 

// --- User Selection State ---
const selectedUserId = ref(authStore.user ? authStore.user.user_id : '')

// ユーザー切り替え時に初期化
watch(() => authStore.user, (u) => {
    if(u && !selectedUserId.value) selectedUserId.value = u.user_id
})

// 表示対象のユーザーオブジェクトを取得
const targetUser = computed(() => {
    if (!selectedUserId.value) return authStore.user || {}
    // taskStore.users には全ユーザー情報が入っている（APIレスポンスに含まれる）
    const found = taskStore.users.find(u => u.user_id === selectedUserId.value)
    return found || authStore.user || {}
})

// 選択ユーザーのタスクのみにフィルタリング
const targetUserTasks = computed(() => {
    if (!selectedUserId.value) return []
    // taskStore.tasks には、API経由で「自分が閲覧可能な全タスク」が入っている
    return taskStore.tasks.filter(t => t.assignee_id === selectedUserId.value)
})

const selectUser = (userId) => {
    selectedUserId.value = userId
}

// --- Personal Stats (プロフィールエリア用) ---
const personalStats = computed(() => {
    let total = 0
    const tagMap = {}
    
    // targetUserTasks を使用して集計
    targetUserTasks.value.forEach(t => {
        const actual = (t.daily_hours || []).reduce((sum, h) => sum + (parseFloat(h.hours) || 0), 0)
        total += actual
        
        if (actual > 0) {
            const tag = t.tags || '未分類'
            if (!tagMap[tag]) tagMap[tag] = 0
            tagMap[tag] += actual
        }
    })
    
    // ランキング生成 (降順)
    const ranking = Object.keys(tagMap)
        .map(tag => ({ tag, hours: Math.round(tagMap[tag] * 10) / 10 })) // 小数点1位まで丸め
        .sort((a, b) => b.hours - a.hours)
        .slice(0, 3) // TOP 3
        
    return {
        totalHours: Math.round(total),
        ranking
    }
})

// --- Retro Logic (省略せず維持) ---
const groupedProjects = computed(() => {
    const projMap = {}
    taskStore.tasks.forEach(t => {
        if (!t.tags) return
        const tag = t.tags
        if (!projMap[tag]) {
            projMap[tag] = {
                tag,
                totalCount: 0,
                doneCount: 0,
                startDate: null,
                endDate: null
            }
        }
        projMap[tag].totalCount++
        if (t.status === 'done') projMap[tag].doneCount++
        
        if (t.start_date) {
            if (!projMap[tag].startDate || t.start_date < projMap[tag].startDate) {
                projMap[tag].startDate = t.start_date
            }
            if (t.duration) {
                const start = new Date(t.start_date)
                const end = new Date(start)
                end.setDate(end.getDate() + (t.duration - 1))
                const endStr = end.toISOString().split('T')[0]
                if (!projMap[tag].endDate || endStr > projMap[tag].endDate) {
                    projMap[tag].endDate = endStr
                }
            }
        }
    })

    let list = Object.values(projMap).map(p => ({
        ...p,
        progress: p.totalCount > 0 ? (p.doneCount / p.totalCount) * 100 : 0,
        isComplete: p.totalCount > 0 && p.doneCount === p.totalCount
    }))

    if (retroSearchQuery.value) {
        const q = retroSearchQuery.value.toLowerCase()
        list = list.filter(p => p.tag.toLowerCase().includes(q))
    }
    if (retroSearchYear.value) {
        const y = String(retroSearchYear.value)
        list = list.filter(p => p.startDate && p.startDate.startsWith(y))
    }
    if (retroSearchMonth.value) {
        const m = String(retroSearchMonth.value).padStart(2, '0')
        list = list.filter(p => p.startDate && p.startDate.substring(5, 7) === m)
    }

    list.sort((a, b) => {
        const dateA = a.startDate || '0000-00-00' 
        const dateB = b.startDate || '0000-00-00'
        return retroSortOrder.value === 'asc' ? dateA.localeCompare(dateB) : dateB.localeCompare(dateA)
    })

    const groups = {}
    list.forEach(p => {
        const year = p.startDate ? p.startDate.substring(0, 4) : '未設定'
        if (!groups[year]) groups[year] = []
        groups[year].push(p)
    })

    let groupKeys = Object.keys(groups).sort()
    if (retroSortOrder.value === 'desc') groupKeys.reverse()

    return groupKeys.map(year => ({ year, projects: groups[year] }))
})

const selectRetroTag = (tag) => { retroTag.value = tag }
const clearRetroSelection = () => { retroTag.value = ''; resetRetroDrill() }

watch(retroTag, async (newTag) => {
    resetRetroDrill()
    if (newTag) {
        await taskStore.fetchReviews(newTag)
        Object.keys(reviewsData).forEach(k => delete reviewsData[k])
        taskStore.currentReviews.forEach(r => { reviewsData[r.process_name] = r.content })
    }
})

const resetRetroDrill = () => { retroDrillLevel.value = 0; retroFilterGroup.value = ''; retroFilterProcess.value = '' }
const goBackRetroDrill = () => {
    if (retroDrillLevel.value === 2) { retroDrillLevel.value = 1; retroFilterProcess.value = '' } 
    else if (retroDrillLevel.value === 1) { retroDrillLevel.value = 0; retroFilterGroup.value = '' }
}
const setRetroLevel = (level) => {
    if (level === 0) resetRetroDrill()
    else if (level === 1 && retroDrillLevel.value > 1) { retroDrillLevel.value = 1; retroFilterProcess.value = '' }
}

const saveReview = async (processName) => {
    if (!retroTag.value) return
    const content = reviewsData[processName] || ''
    try { await taskStore.saveReview(retroTag.value, processName, content) } catch (e) { alert('保存に失敗しました') }
}
const saveOverallReview = async () => {
    if (!retroTag.value) return
    const targets = ['__OVERALL__', '__KPT_KEEP__', '__KPT_PROBLEM__', '__KPT_TRY__']
    try {
        await Promise.all(targets.map(key => taskStore.saveReview(retroTag.value, key, reviewsData[key] || '')))
        alert('総評・KPTを保存しました')
    } catch (e) { alert('一部の保存に失敗しました') }
}

const targetTasksForRetro = computed(() => {
    if (!retroTag.value) return []
    let tasks = taskStore.tasks.filter(t => t.tags === retroTag.value)
    if (retroDrillLevel.value >= 1 && retroFilterGroup.value) tasks = tasks.filter(t => (t.group || '未分類') === retroFilterGroup.value)
    if (retroDrillLevel.value >= 2 && retroFilterProcess.value) tasks = tasks.filter(t => (t.process_name || '未分類') === retroFilterProcess.value)
    return tasks
})

const retroStats = computed(() => {
    const tasks = targetTasksForRetro.value
    const totalTasks = tasks.length
    const doneTasks = tasks.filter(t => t.status === 'done').length
    const today = new Date().toISOString().split('T')[0]
    let delayedTasks = 0, totalActual = 0, totalPlan = 0
    
    tasks.forEach(t => {
        (t.daily_hours || []).forEach(h => { totalActual += (parseFloat(h.hours) || 0) });
        totalPlan += (t.estimated_hours || 0)
        if (t.status !== 'done' && t.start_date && t.duration) {
            const start = new Date(t.start_date); const end = new Date(start)
            end.setDate(end.getDate() + (t.duration - 1))
            if (end.toISOString().split('T')[0] < today) delayedTasks++
        }
    })
    return { totalTasks, doneTasks, delayedTasks, totalActual, totalPlan }
})

const retroProcessList = computed(() => {
    const tasks = targetTasksForRetro.value
    const map = {}
    tasks.forEach(t => {
        const pname = t.process_name || '未分類'
        if (!map[pname]) map[pname] = { name: pname, actual: 0, plan: 0, total: 0, done: 0, order: t.process_order || 999 }
        map[pname].total++; if (t.status === 'done') map[pname].done++
        map[pname].plan += (t.estimated_hours || 0);
        (t.daily_hours || []).forEach(h => { map[pname].actual += (parseFloat(h.hours) || 0) })
    })
    return Object.values(map).sort((a,b) => a.order - b.order)
})

const retroChartData = computed(() => {
    if (!retroTag.value) return { labels: [], datasets: [] }
    
    // Retroチャートデータロジック (省略せず維持)
    const datasets = []
    let labels = []
    
    if (retroDrillLevel.value === 0) {
        const groupsMap = {}; const tasks = taskStore.tasks.filter(t => t.tags === retroTag.value) 
        tasks.forEach(t => {
            const gName = t.group || '未分類'
            if (!groupsMap[gName]) groupsMap[gName] = { actual: 0, plan: 0 }
            groupsMap[gName].plan += (t.estimated_hours || 0);
            (t.daily_hours || []).forEach(h => { groupsMap[gName].actual += (parseFloat(h.hours) || 0) })
        })
        labels = Object.keys(groupsMap).sort()
        datasets.push({ label: '予定', data: labels.map(l => groupsMap[l].plan), backgroundColor: 'rgba(54, 162, 235, 0.5)' })
        datasets.push({ label: '実績', data: labels.map(l => groupsMap[l].actual), backgroundColor: 'rgba(54, 162, 235, 1)' })
    } else if (retroDrillLevel.value === 1) {
        const tasks = targetTasksForRetro.value; const processMap = {}
        tasks.forEach(t => {
            const pName = t.process_name || '未分類'
            if (!processMap[pName]) processMap[pName] = { actual: 0, plan: 0, order: t.process_order || 999 }
            processMap[pName].plan += (t.estimated_hours || 0);
            (t.daily_hours || []).forEach(h => { processMap[pName].actual += (parseFloat(h.hours) || 0) })
        })
        labels = Object.keys(processMap).sort((a,b) => processMap[a].order - processMap[b].order)
        datasets.push({ label: '予定', data: labels.map(k => processMap[k].plan), backgroundColor: 'rgba(54, 162, 235, 0.5)' })
        datasets.push({ label: '実績', data: labels.map(k => processMap[k].actual), backgroundColor: 'rgba(54, 162, 235, 1)' })
    } else {
        const tasks = targetTasksForRetro.value; const dailyMap = {}
        tasks.forEach(t => {
            (t.daily_hours || []).forEach(h => { if (!dailyMap[h.date]) dailyMap[h.date] = { actual: 0, plan: 0 }; dailyMap[h.date].actual += (parseFloat(h.hours) || 0) })
            if (t.start_date && t.duration && t.estimated_hours) {
                const hPerDay = t.estimated_hours / t.duration; const start = new Date(t.start_date)
                for(let i=0; i<t.duration; i++) {
                    const d = new Date(start); d.setDate(d.getDate() + i); const dStr = d.toISOString().split('T')[0]
                    if (!dailyMap[dStr]) dailyMap[dStr] = { actual: 0, plan: 0 }; dailyMap[dStr].plan += hPerDay
                }
            }
        })
        labels = Object.keys(dailyMap).sort()
        datasets.push({ label: '予定', data: labels.map(d => dailyMap[d].plan), type: 'line', borderColor: 'rgba(54, 162, 235, 0.5)', backgroundColor: 'rgba(54, 162, 235, 0.5)', tension: 0.1, pointRadius: 0 })
        datasets.push({ label: '実績', data: labels.map(d => dailyMap[d].actual), backgroundColor: 'rgba(54, 162, 235, 1)' })
    }
    return { labels, datasets }
})

const retroChartOptions = computed(() => {
    // 既存オプション維持
    return {
        maintainAspectRatio: false,
        scales: {
            x: { ticks: { color: chartTextColor.value }, grid: { color: chartGridColor.value }, stacked: false },
            y: { ticks: { color: chartTextColor.value }, grid: { color: chartGridColor.value }, beginAtZero: true }
        },
        plugins: {
            legend: { labels: { color: chartTextColor.value } },
            tooltip: { callbacks: { label: (ctx) => `${ctx.dataset.label}: ${ctx.parsed.y.toFixed(1)} h` } }
        },
        onHover: (event, chartElement) => {
            if (retroDrillLevel.value < 2) event.native.target.style.cursor = chartElement[0] ? 'pointer' : 'default';
            else event.native.target.style.cursor = 'default';
        }
    }
})

const onRetroChartClick = ({ chart, elements }) => {
    if (elements.length > 0) {
        const index = elements[0].index; const clickedLabel = chart.data.labels[index]
        if (clickedLabel) {
            if (retroDrillLevel.value === 0) { retroFilterGroup.value = clickedLabel; retroDrillLevel.value = 1 } 
            else if (retroDrillLevel.value === 1) { retroFilterProcess.value = clickedLabel; retroDrillLevel.value = 2 }
        }
    }
}

// --- Main KPI Logic ---
let observer = null;
onMounted(async () => {
    // Baseのメンバー一覧を取得しておく（KPIのメンバー一覧で使用）
    if (groupStore.myBase) {
        await groupStore.fetchMembers(groupStore.myBase.id)
    }

    observer = new MutationObserver((mutations) => {
        mutations.forEach((mutation) => { if (mutation.attributeName === 'class') isDarkMode.value = document.body.classList.contains('dark-mode') });
    });
    observer.observe(document.body, { attributes: true });
});

onUnmounted(() => { if(observer) observer.disconnect(); });

const chartTextColor = computed(() => isDarkMode.value ? '#c0caf5' : '#666');
const chartGridColor = computed(() => isDarkMode.value ? '#414868' : '#e0e0e0');

const getCommonOptions = () => ({
    maintainAspectRatio: false,
    color: chartTextColor.value,
    plugins: {
        legend: { labels: { color: chartTextColor.value, boxWidth: 12, font: { size: 11 } } },
        title: { color: chartTextColor.value }
    },
    scales: {
        x: { ticks: { color: chartTextColor.value }, grid: { color: chartGridColor.value } },
        y: { ticks: { color: chartTextColor.value }, grid: { color: chartGridColor.value } }
    },
    onClick: null
})

const doughnutOptions = computed(() => ({
    maintainAspectRatio: false,
    layout: { padding: 10 },
    plugins: { 
        legend: { position: 'top', labels: { color: chartTextColor.value, boxWidth: 12, font: { size: 11 } } },
        tooltip: { callbacks: { label: (ctx) => {
            let label = ctx.dataset.label || '';
            if (label) label += ': ';
            if (ctx.parsed !== null) label += ctx.parsed + ' h';
            return label;
        } } }
    },
    color: chartTextColor.value,
    onHover: (event, chartElement) => {
        event.native.target.style.cursor = chartElement[0] ? 'pointer' : 'default';
    }
}))

const barOptions = computed(() => {
    const opts = getCommonOptions()
    opts.indexAxis = 'y'
    opts.plugins.legend.display = displayMode.value === 'comparison'
    opts.layout = { padding: { right: 20 } }
    opts.scales.x.stacked = false 
    opts.scales.y.stacked = false
    opts.onHover = (event, chartElement) => {
        event.native.target.style.cursor = chartElement[0] ? 'pointer' : 'default';
    }
    return opts
})

const dailyChartOptions = computed(() => {
    const opts = getCommonOptions()
    opts.scales.x.stacked = displayMode.value !== 'comparison'
    opts.scales.y.stacked = displayMode.value !== 'comparison'
    return opts
})

const changeMonth = (delta) => {
    const newDate = new Date(selectedMonth.value)
    newDate.setMonth(newDate.getMonth() + delta)
    selectedMonth.value = newDate
}

const selectedDateStr = computed(() => {
    return `${selectedMonth.value.getFullYear()}年 ${selectedMonth.value.getMonth() + 1}月`
})

const chartTitle = computed(() => {
    let prefix = 'タグ(案件)'
    if (drilldownLevel.value === 1) prefix = `[${filterTag.value}] 工程`
    if (drilldownLevel.value === 2) prefix = `[${filterProcess.value || '未分類'}] タスク`
    const modeLabel = displayMode.value === 'plan' ? '予定' : (displayMode.value === 'comparison' ? '予実' : '実績')
    return `${targetUser.value.display_name || 'ユーザー'} : ${prefix}別${modeLabel}`
})

// targetTasks を selectedUserId でフィルタリング
const targetTasks = computed(() => {
    let tasks = targetUserTasks.value
    if (drilldownLevel.value >= 1) {
        tasks = tasks.filter(t => t.tags === filterTag.value)
    }
    if (drilldownLevel.value >= 2) {
        tasks = tasks.filter(t => (t.process_name || '未分類') === filterProcess.value)
    }
    return tasks
})

const getActualHours = (task, start, end) => {
    return (task.daily_hours || [])
        .filter(h => {
            const d = new Date(h.date)
            return d >= start && d <= end
        })
        .reduce((sum, h) => sum + (parseFloat(h.hours) || 0), 0)
}

const getPlannedHours = (task, rangeStart, rangeEnd) => {
    if (!task.start_date || !task.duration || !task.estimated_hours) return 0
    const taskStart = new Date(task.start_date)
    const taskEnd = new Date(taskStart)
    taskEnd.setDate(taskEnd.getDate() + (task.duration - 1))
    const overlapStart = taskStart < rangeStart ? rangeStart : taskStart
    const overlapEnd = taskEnd > rangeEnd ? rangeEnd : taskEnd
    if (overlapStart > overlapEnd) return 0
    const overlapDays = Math.floor((overlapEnd - overlapStart) / (1000 * 60 * 60 * 24)) + 1
    const hoursPerDay = task.estimated_hours / task.duration
    return overlapDays * hoursPerDay
}

const getHoursInRange = (task, start, end, type) => {
    const actualEnd = new Date(end)
    actualEnd.setHours(23, 59, 59, 999)
    if (type === 'plan') {
        return getPlannedHours(task, start, actualEnd)
    } else {
        return getActualHours(task, start, actualEnd)
    }
}

const getHoursInMonth = (task, year, month, type) => {
    const start = new Date(year, month, 1)
    const end = new Date(year, month + 1, 0)
    return getHoursInRange(task, start, end, type)
}

// ユーザー名からユーザー情報を取得するヘルパー
const getUserByName = (name) => {
    if (!name) return null
    return taskStore.users.find(u => u.display_name === name) || { display_name: name }
}

// 所属グループメンバーリスト生成用
const summaryTableData = computed(() => {
    const summary = {}
    const y = selectedMonth.value.getFullYear()
    const m = selectedMonth.value.getMonth()

    const isAdmin = authStore.user?.is_admin
    const myBaseName = authStore.user?.base_name
    
    // 表示するユーザーリストの決定
    let targetUsers = []
    if (isAdmin) {
        targetUsers = taskStore.users
    } else if (groupStore.currentMembers && groupStore.currentMembers.length > 0) {
        // currentMembers には {user_id, display_name, icon_path, ...} が入っている
        targetUsers = groupStore.currentMembers
    } else if (myBaseName) {
        // 同じBaseに所属しているユーザーをtaskStore.usersから抽出
        targetUsers = taskStore.users.filter(u => u.base_name === myBaseName)
    } else {
        // Base未所属などの場合、自分だけを表示
        targetUsers = [authStore.user].filter(Boolean)
    }

    // ユーザーごとに初期データを作成
    targetUsers.forEach(u => {
        summary[u.user_id] = { 
            assignee_id: u.user_id,
            assignee_name: u.display_name,
            group: u.base_name || '未分類', 
            actual: 0, 
            plan: 0, 
            totalHours: 0,
            tier: u.tier
        }
    })

    // 全タスクを走査して時間を集計
    taskStore.tasks.forEach(task => {
        if (!task.assignee_id || !summary[task.assignee_id]) return

        const actual = getHoursInMonth(task, y, m, 'actual')
        const plan = getHoursInMonth(task, y, m, 'plan')
        
        summary[task.assignee_id].actual += actual
        summary[task.assignee_id].plan += plan
        summary[task.assignee_id].totalHours += (displayMode.value === 'plan' ? plan : actual)
    })
    
    return Object.values(summary).sort((a,b) => b.totalHours - a.totalHours)
})

const kpiStats = computed(() => {
    const y = selectedMonth.value.getFullYear()
    const m = selectedMonth.value.getMonth()
    const now = new Date()
    const isCurrent = (y === now.getFullYear() && m === now.getMonth())

    const calcTotal = (rangeStart, rangeEnd) => {
        let aTotal = 0, pTotal = 0
        targetTasks.value.forEach(task => {
            aTotal += getHoursInRange(task, rangeStart, rangeEnd, 'actual')
            pTotal += getHoursInRange(task, rangeStart, rangeEnd, 'plan')
        })
        return { actual: aTotal, plan: pTotal }
    }

    if (isCurrent) {
        const monthStart = new Date(y, m, 1)
        const monthEnd = new Date(y, m + 1, 0)
        const mVal = calcTotal(monthStart, monthEnd)
        const startOfWeek = new Date(now)
        const day = startOfWeek.getDay() || 7 
        if (day !== 1) startOfWeek.setHours(-24 * (day - 1));
        startOfWeek.setHours(0,0,0,0)
        const endOfWeek = new Date(startOfWeek); endOfWeek.setDate(endOfWeek.getDate() + 6);
        const wVal = calcTotal(startOfWeek, endOfWeek)
        const todayStart = new Date(now); todayStart.setHours(0,0,0,0);
        const todayEnd = new Date(now); todayEnd.setHours(23,59,59,999);
        const dVal = calcTotal(todayStart, todayEnd)
        const isComp = displayMode.value === 'comparison'
        const mode = displayMode.value
        return {
            monthlyValue: isComp ? mVal : (mode === 'plan' ? mVal.plan : mVal.actual),
            weeklyValue: isComp ? wVal : (mode === 'plan' ? wVal.plan : wVal.actual),
            dailyValue: isComp ? dVal : (mode === 'plan' ? dVal.plan : dVal.actual)
        }
    } else {
        const monthStart = new Date(y, m, 1)
        const monthEnd = new Date(y, m + 1, 0)
        const mVal = calcTotal(monthStart, monthEnd)
        const daysInMonth = monthEnd.getDate()
        const isComp = displayMode.value === 'comparison'
        const mode = displayMode.value
        const avg = (val, div) => div > 0 ? val / div : 0
        const mDisp = isComp ? mVal : (mode === 'plan' ? mVal.plan : mVal.actual)
        let wDisp, dDisp
        if (isComp) {
            wDisp = { actual: avg(mVal.actual, daysInMonth/7), plan: avg(mVal.plan, daysInMonth/7) }
            dDisp = { actual: avg(mVal.actual, daysInMonth), plan: avg(mVal.plan, daysInMonth) }
        } else {
            const base = mode === 'plan' ? mVal.plan : mVal.actual
            wDisp = avg(base, daysInMonth/7)
            dDisp = avg(base, daysInMonth)
        }
        return {
            monthlyValue: mDisp,
            weeklyValue: wDisp,
            dailyValue: dDisp
        }
    }
})

const chartDataMain = computed(() => {
    const dataMap = {}
    const y = selectedMonth.value.getFullYear()
    const m = selectedMonth.value.getMonth()

    targetTasks.value.forEach(task => {
        const actual = getHoursInMonth(task, y, m, 'actual')
        const plan = getHoursInMonth(task, y, m, 'plan')
        if(actual > 0 || plan > 0) {
            let key = ''
            if (drilldownLevel.value === 0) key = task.tags || '未分類'
            else if (drilldownLevel.value === 1) key = task.process_name || '未分類'
            else key = task.text
            if (!dataMap[key]) dataMap[key] = { actual: 0, plan: 0 }
            dataMap[key].actual += actual
            dataMap[key].plan += plan
        }
    })
    const sortedEntries = Object.entries(dataMap).sort((a, b) => {
        const valA = displayMode.value === 'plan' ? a[1].plan : a[1].actual
        const valB = displayMode.value === 'plan' ? b[1].plan : b[1].actual
        if (displayMode.value === 'comparison') return (b[1].actual + b[1].plan) - (a[1].actual + a[1].plan)
        return valB - valA
    });
    const labels = sortedEntries.map(e => e[0]);
    const actualData = sortedEntries.map(e => e[1].actual);
    const planData = sortedEntries.map(e => e[1].plan);
    const bgColorsActual = ['#5A87C5', '#66C2A5', '#FC8D62', '#8DA0CB', '#E78AC3', '#A6D854', '#FFD92F', '#E5C494', '#B3B3B3', '#4E79A7'];
    const bgColorsPlan = bgColorsActual.map(c => c + 'AA');
    const datasets = []
    if (displayMode.value === 'comparison') {
        datasets.push({ label: '予定', data: planData, backgroundColor: bgColorsPlan, borderWidth: 1, borderColor: '#fff' })
        datasets.push({ label: '実績', data: actualData, backgroundColor: bgColorsActual, borderWidth: 1, borderColor: '#fff' })
    } else if (displayMode.value === 'plan') {
        datasets.push({ label: '予定', data: planData, backgroundColor: bgColorsPlan })
    } else {
        datasets.push({ label: '実績', data: actualData, backgroundColor: bgColorsActual })
    }
    return { labels, datasets }
})

const chartDataDaily = computed(() => {
    const y = selectedMonth.value.getFullYear()
    const m = selectedMonth.value.getMonth()
    const daysInMonth = new Date(y, m + 1, 0).getDate()
    const labels = Array.from({length: daysInMonth}, (_, i) => i + 1)
    const datasets = []
    const bgColors = ['#5A87C5', '#66C2A5', '#FC8D62', '#8DA0CB', '#E78AC3', '#A6D854', '#FFD92F', '#E5C494', '#B3B3B3'];

    if (displayMode.value === 'comparison') {
        const totalActual = Array(daysInMonth).fill(0)
        const totalPlan = Array(daysInMonth).fill(0)
        targetTasks.value.forEach(task => {
            (task.daily_hours || []).forEach(h => {
                const d = new Date(h.date)
                if(d.getFullYear() === y && d.getMonth() === m) {
                    totalActual[d.getDate() - 1] += (parseFloat(h.hours) || 0)
                }
            })
            if (task.start_date && task.duration && task.estimated_hours) {
                const hPerDay = task.estimated_hours / task.duration
                const start = new Date(task.start_date)
                for(let i=0; i<task.duration; i++) {
                    const d = new Date(start)
                    d.setDate(d.getDate() + i)
                    if(d.getFullYear() === y && d.getMonth() === m) {
                        totalPlan[d.getDate() - 1] += hPerDay
                    }
                }
            }
        })
        datasets.push({ label: '予定', data: totalPlan, backgroundColor: 'rgba(54, 162, 235, 0.5)' })
        datasets.push({ label: '実績', data: totalActual, backgroundColor: 'rgba(54, 162, 235, 1)' })
    } else {
        const datasetsMap = {}
        const isPlan = displayMode.value === 'plan'
        targetTasks.value.forEach(task => {
            let key = ''
            if (drilldownLevel.value === 0) key = task.tags || '未分類'
            else if (drilldownLevel.value === 1) key = task.process_name || '未分類'
            else key = task.text
            if(!datasetsMap[key]) datasetsMap[key] = Array(daysInMonth).fill(0);
            if (isPlan) {
                if (task.start_date && task.duration && task.estimated_hours) {
                    const hPerDay = task.estimated_hours / task.duration
                    const start = new Date(task.start_date)
                    for(let i=0; i<task.duration; i++) {
                        const d = new Date(start)
                        d.setDate(d.getDate() + i)
                        if(d.getFullYear() === y && d.getMonth() === m) {
                            datasetsMap[key][d.getDate() - 1] += hPerDay
                        }
                    }
                }
            } else {
                (task.daily_hours || []).forEach(h => {
                    const d = new Date(h.date)
                    if(d.getFullYear() === y && d.getMonth() === m) {
                        datasetsMap[key][d.getDate() - 1] += (parseFloat(h.hours) || 0)
                    }
                })
            }
        })
        let colorIdx = 0
        Object.keys(datasetsMap).forEach(key => {
            datasets.push({
                label: key,
                data: datasetsMap[key],
                backgroundColor: bgColors[colorIdx++ % bgColors.length]
            })
        })
    }
    return { labels, datasets }
})

const onChartClick = ({ chart, elements }) => {
    if (elements.length > 0) {
        const index = elements[0].index;
        const clickedLabel = chart.data.labels[index];
        if (clickedLabel) {
            if (drilldownLevel.value === 0) {
                filterTag.value = clickedLabel;
                drilldownLevel.value = 1;
            } else if (drilldownLevel.value === 1) {
                filterProcess.value = clickedLabel;
                drilldownLevel.value = 2;
            }
        }
    }
}

const resetDrilldown = () => {
    drilldownLevel.value = 0;
    filterTag.value = '';
    filterProcess.value = '';
}
</script>

<style scoped>
.cursor-pointer {
    cursor: pointer;
    transition: transform 0.2s, box-shadow 0.2s;
}
.cursor-pointer:hover {
    transform: translateY(-3px);
    box-shadow: 0 0.5rem 1rem rgba(0,0,0,0.15) !important;
}
.member-row {
    transition: background-color 0.2s;
}
.member-row:hover {
    background-color: rgba(0,0,0,0.05);
}
.custom-scrollbar::-webkit-scrollbar { width: 4px; }
.custom-scrollbar::-webkit-scrollbar-thumb { background-color: rgba(0,0,0,0.2); border-radius: 2px; }
.x-small { font-size: 0.75rem; }
.text-justify { text-align: justify; }
.border-light { border-color: #dee2e6 !important; }
</style>
