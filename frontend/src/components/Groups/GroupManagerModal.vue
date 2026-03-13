<template>
  <div class="modal fade" id="groupManagerModal" tabindex="-1" aria-hidden="true" ref="modalRef">
    <div class="modal-dialog modal-xl modal-dialog-centered modal-dialog-scrollable">
      <div class="modal-content shadow-lg border-0" :class="{'bg-dark text-white': isDarkMode}">
        
        <div class="modal-header border-bottom-0 pb-0">
          <h5 class="modal-title fw-bold">
            <i class="bi bi-collection me-2 text-primary"></i>Group Manager
          </h5>
          <button type="button" class="btn-close" :class="{'btn-close-white': isDarkMode}" @click="hide"></button>
        </div>
        
        <div class="modal-body d-flex flex-column pt-2" style="min-height: 60vh;">
          
          <ul class="nav nav-tabs mb-3" v-show="!detailMode">
            <li class="nav-item">
              <button class="nav-link" :class="{ active: activeTab === 'my_groups' }" @click="activeTab = 'my_groups'">My Groups</button>
            </li>
            <li class="nav-item">
              <button class="nav-link" :class="{ active: activeTab === 'search' }" @click="activeTab = 'search'">Search</button>
            </li>
            <li class="nav-item">
              <button class="nav-link text-primary fw-bold" :class="{ active: activeTab === 'create' }" @click="activeTab = 'create'">
                <i class="bi bi-plus-circle me-1"></i>Create
              </button>
            </li>
          </ul>

          <div class="flex-grow-1 overflow-auto custom-scrollbar position-relative" style="min-height: 0;">
            
            <div v-if="!detailMode && activeTab === 'my_groups'" class="h-100 pb-3">
              <h6 class="text-muted small fw-bold mb-2 border-bottom pb-1"><i class="bi bi-building text-warning me-1"></i>Base (Main)</h6>
              <div v-if="groupStore.myBase" class="card mb-4 group-card shadow-sm cursor-pointer" @click="showDetail(groupStore.myBase.id)">
                <div class="card-body d-flex align-items-center gap-3">
                   <div class="group-icon-wrapper rounded flex-shrink-0" :style="{ backgroundImage: `url(${getIconUrl(groupStore.myBase.icon_path)})` }">
                       <i v-if="!groupStore.myBase.icon_path" class="bi bi-building fs-3 text-muted"></i>
                   </div>
                   <div class="flex-grow-1">
                       <h5 class="fw-bold mb-1">{{ groupStore.myBase.name }}</h5>
                       <p class="text-muted small mb-1 text-truncate" style="max-width: 500px;">{{ groupStore.myBase.description || '説明なし' }}</p>
                       <span class="badge bg-secondary">権限: {{ roleLabel(groupStore.myBase.role_level) }}</span>
                   </div>
                   <i class="bi bi-chevron-right text-muted opacity-50 fs-4"></i>
                </div>
              </div>
              <div v-else class="text-center py-4 mb-4 bg-light rounded text-muted small">
                  現在、所属しているBaseはありません。検索から参加申請を行うか、新しく作成してください。
              </div>

              <h6 class="text-muted small fw-bold mb-2 border-bottom pb-1"><i class="bi bi-tent text-info me-1"></i>Tents (Sub)</h6>
              <div class="row g-3">
                  <div class="col-md-6" v-for="tent in groupStore.myTents" :key="tent.id">
                      <div class="card h-100 group-card shadow-sm cursor-pointer" @click="showDetail(tent.id)">
                          <div class="card-body d-flex align-items-center gap-3 p-2">
                               <div class="group-icon-wrapper rounded-circle flex-shrink-0" style="width: 40px; height: 40px;" :style="{ backgroundImage: `url(${getIconUrl(tent.icon_path)})` }">
                                   <i v-if="!tent.icon_path" class="bi bi-tent fs-5 text-muted"></i>
                               </div>
                               <div class="flex-grow-1 overflow-hidden">
                                   <div class="fw-bold text-truncate">{{ tent.name }}</div>
                                   <div class="x-small text-muted text-truncate">{{ tent.custom_title || 'メンバー' }}</div>
                               </div>
                          </div>
                      </div>
                  </div>
                  <div v-if="groupStore.myTents.length === 0" class="col-12 text-center py-4 bg-light rounded text-muted small">
                      所属しているTentはありません。
                  </div>
              </div>
            </div>

            <div v-if="!detailMode && activeTab === 'search'" class="h-100 d-flex flex-column pb-3">
              <div class="input-group mb-3 flex-shrink-0">
                  <select class="form-select" v-model="searchType" style="max-width: 120px;">
                      <option value="">すべて</option>
                      <option value="base">Base</option>
                      <option value="tent">Tent</option>
                  </select>
                  <input type="text" class="form-control" v-model="searchQuery" @keyup.enter="handleSearch" placeholder="グループ名や説明で検索...">
                  <button class="btn btn-primary" @click="handleSearch" :disabled="groupStore.loading">検索</button>
              </div>

              <div class="flex-grow-1 overflow-auto custom-scrollbar">
                  <div class="row g-3">
                      <div class="col-md-6" v-for="grp in groupStore.searchResults" :key="grp.id">
                          <div class="card h-100 group-card shadow-sm cursor-pointer" @click="showDetail(grp.id)">
                              <div class="card-body d-flex align-items-center gap-3">
                                  <div class="group-icon-wrapper rounded flex-shrink-0" style="width: 50px; height: 50px;" :style="{ backgroundImage: `url(${getIconUrl(grp.icon_path)})` }">
                                      <i v-if="!grp.icon_path" class="bi fs-4 text-muted" :class="grp.group_type==='base'?'bi-building':'bi-tent'"></i>
                                  </div>
                                  <div class="flex-grow-1 overflow-hidden">
                                      <div class="d-flex align-items-center gap-2 mb-1">
                                          <span class="badge" :class="grp.group_type==='base'?'bg-warning text-dark':'bg-info text-dark'">{{ grp.group_type.toUpperCase() }}</span>
                                          <span class="fw-bold text-truncate">{{ grp.name }}</span>
                                      </div>
                                      <div class="x-small text-muted text-truncate">{{ grp.description || '説明なし' }}</div>
                                  </div>
                              </div>
                          </div>
                      </div>
                      <div v-if="searchPerformed && groupStore.searchResults.length === 0" class="col-12 text-center py-5 text-muted">
                          該当する公開グループは見つかりませんでした。
                      </div>
                  </div>
              </div>
            </div>

            <div v-if="!detailMode && activeTab === 'create'" class="h-100 pb-3">
              <div class="row">
                  <div class="col-md-8 mx-auto">
                      <div class="card shadow-sm">
                          <div class="card-body">
                              <form @submit.prevent="handleCreateGroup">
                                  <div class="mb-3">
                                      <label class="form-label fw-bold">グループ種別</label>
                                      <div class="d-flex gap-3">
                                          <div class="form-check">
                                              <input class="form-check-input" type="radio" v-model="form.group_type" value="base" id="typeBase" :disabled="groupStore.myBase">
                                              <label class="form-check-label" for="typeBase">
                                                  <strong>Base</strong> (主所属: 1ユーザー1つまで)
                                              </label>
                                          </div>
                                          <div class="form-check">
                                              <input class="form-check-input" type="radio" v-model="form.group_type" value="tent" id="typeTent">
                                              <label class="form-check-label" for="typeTent">
                                                  <strong>Tent</strong> (サブ: 複数所属可能)
                                              </label>
                                          </div>
                                      </div>
                                      <div v-if="groupStore.myBase && form.group_type === 'base'" class="text-danger x-small mt-1">※すでにBaseに所属しているため作成できません。</div>
                                  </div>
                                  
                                  <div class="mb-3">
                                      <label class="form-label fw-bold">グループ名 <span class="text-danger">*</span></label>
                                      <input type="text" class="form-control" v-model="form.name" required>
                                  </div>

                                  <div class="mb-3">
                                      <label class="form-label fw-bold">説明</label>
                                      <textarea class="form-control" rows="2" v-model="form.description"></textarea>
                                  </div>

                                  <div class="mb-3">
                                      <label class="form-label fw-bold">公開設定</label>
                                      <select class="form-select" v-model="form.visibility">
                                          <option value="public">Public (誰でも検索・詳細閲覧可能)</option>
                                          <option value="private">Private (検索・閲覧制限)</option>
                                      </select>
                                  </div>

                                  <div class="mb-4 p-3 bg-light rounded border">
                                      <label class="form-label fw-bold"><i class="bi bi-images me-1"></i>画像設定 (任意)</label>
                                      
                                      <div class="mb-3">
                                          <span class="d-block small mb-1">アイコン (正方形)</span>
                                          <input type="file" class="form-control form-control-sm mb-2" accept="image/*" @change="onIconChange">
                                          <div v-if="iconCropperSrc" class="cropper-wrapper icon-cropper border bg-dark">
                                              <Cropper ref="iconCropperRef" :src="iconCropperSrc" :stencil-props="{ aspectRatio: 1 }" />
                                              <div class="text-end p-1">
                                                  <button type="button" class="btn btn-xs btn-success" @click="applyCrop('icon')">適用</button>
                                              </div>
                                          </div>
                                          <div v-else-if="form.iconBlob" class="text-success small"><i class="bi bi-check-circle"></i> アイコン設定済み</div>
                                      </div>

                                      <div>
                                          <span class="d-block small mb-1">ヘッダー画像 (3:1)</span>
                                          <input type="file" class="form-control form-control-sm mb-2" accept="image/*" @change="onHeaderChange">
                                          <div v-if="headerCropperSrc" class="cropper-wrapper header-cropper border bg-dark">
                                              <Cropper ref="headerCropperRef" :src="headerCropperSrc" :stencil-props="{ aspectRatio: 3/1 }" />
                                              <div class="text-end p-1">
                                                  <button type="button" class="btn btn-xs btn-success" @click="applyCrop('header')">適用</button>
                                              </div>
                                          </div>
                                          <div v-else-if="form.headerBlob" class="text-success small"><i class="bi bi-check-circle"></i> ヘッダー設定済み</div>
                                      </div>
                                  </div>

                                  <div class="text-end">
                                      <button type="submit" class="btn btn-primary px-4" :disabled="groupStore.loading || (form.group_type === 'base' && groupStore.myBase)">
                                          <span v-if="groupStore.loading" class="spinner-border spinner-border-sm me-1"></span>
                                          グループ作成
                                      </button>
                                  </div>
                              </form>
                          </div>
                      </div>
                  </div>
              </div>
            </div>

            <div v-if="detailMode && groupStore.currentGroup" class="h-100 d-flex flex-column pb-3 animate-fade-in">
                <div class="mb-2">
                    <button class="btn btn-sm btn-outline-secondary" @click="detailMode = false">
                        <i class="bi bi-arrow-left me-1"></i>戻る
                    </button>
                </div>

                <div class="group-header-banner position-relative rounded mb-3 shadow-sm border"
                     :style="{ backgroundImage: groupStore.currentGroup.header_path ? `url(${getIconUrl(groupStore.currentGroup.header_path)})` : 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)' }">
                    
                    <div class="banner-overlay p-4 d-flex align-items-end h-100 w-100">
                        <div class="d-flex align-items-center gap-3 w-100 text-white">
                            <div class="group-icon-wrapper rounded shadow border border-2 border-white flex-shrink-0" style="width: 80px; height: 80px; background-color: white;"
                                 :style="{ backgroundImage: `url(${getIconUrl(groupStore.currentGroup.icon_path)})` }">
                                <i v-if="!groupStore.currentGroup.icon_path" class="bi fs-1 text-muted" :class="groupStore.currentGroup.group_type==='base'?'bi-building':'bi-tent'"></i>
                            </div>
                            <div class="flex-grow-1" style="text-shadow: 0 2px 4px rgba(0,0,0,0.8);">
                                <div class="d-flex align-items-center gap-2 mb-1">
                                    <span class="badge" :class="groupStore.currentGroup.group_type==='base'?'bg-warning text-dark':'bg-info text-dark'">{{ groupStore.currentGroup.group_type.toUpperCase() }}</span>
                                    <span class="badge bg-secondary" v-if="groupStore.currentGroup.visibility === 'private'"><i class="bi bi-lock-fill"></i> Private</span>
                                </div>
                                <h2 class="mb-0 fw-bold">{{ groupStore.currentGroup.name }}</h2>
                            </div>
                            
                            <div class="flex-shrink-0" v-if="!groupStore.currentGroup.is_member">
                                <button v-if="groupStore.currentGroup.group_type === 'tent'" class="btn btn-success fw-bold shadow" @click="handleJoinTent" :disabled="groupStore.loading">
                                    <i class="bi bi-box-arrow-in-right me-1"></i>参加する
                                </button>
                                <button v-else-if="groupStore.currentGroup.group_type === 'base'" class="btn btn-warning text-dark fw-bold shadow" @click="handleRequestBase" :disabled="groupStore.loading || groupStore.myBase">
                                    <i class="bi bi-envelope-paper me-1"></i>入会申請
                                </button>
                            </div>
                            <div v-else class="flex-shrink-0 text-end">
                                <span class="badge bg-success mb-1 d-block"><i class="bi bi-check-circle-fill me-1"></i>所属済み</span>
                                <span class="x-small">権限Lv: {{ groupStore.currentGroup.my_role_level }}</span>
                            </div>
                        </div>
                    </div>
                </div>

                <div class="row g-3 flex-grow-1" style="min-height: 0;">
                    <div class="col-md-4 d-flex flex-column gap-3">
                        <div class="card shadow-sm">
                            <div class="card-body">
                                <h6 class="fw-bold mb-2 text-muted small">概要</h6>
                                <p class="small mb-3" style="white-space: pre-wrap;">{{ groupStore.currentGroup.description || '説明なし' }}</p>
                                
                                <h6 class="fw-bold mb-2 text-muted small border-top pt-2">活動実績</h6>
                                <ul class="list-unstyled small mb-0">
                                    <li class="d-flex justify-content-between mb-1"><span>メンバー数:</span> <strong class="fs-5">{{ groupStore.currentGroup.member_count }} <span class="fs-6 fw-normal text-muted">人</span></strong></li>
                                    <li class="d-flex justify-content-between mb-1"><span>総稼働時間:</span> <strong class="fs-5">{{ groupStore.currentGroup.total_actual_hours }} <span class="fs-6 fw-normal text-muted">h</span></strong></li>
                                    <li class="d-flex justify-content-between"><span>平均稼働:</span> <strong>{{ groupStore.currentGroup.average_actual_hours }} h/人</strong></li>
                                </ul>
                            </div>
                        </div>
                        
                        <div class="card shadow-sm flex-grow-1" v-if="groupStore.currentGroup.is_member && groupStore.currentGroup.my_role_level >= 1 && groupStore.currentGroup.group_type === 'base'">
                            <div class="card-header bg-light small fw-bold d-flex justify-content-between align-items-center">
                                入会リクエスト
                                <span class="badge bg-danger rounded-pill" v-if="groupStore.currentRequests.length > 0">{{ groupStore.currentRequests.length }}</span>
                            </div>
                            <div class="card-body p-0 overflow-auto custom-scrollbar">
                                <div v-if="groupStore.currentRequests.length === 0" class="text-center text-muted small py-3">申請はありません</div>
                                <div class="list-group list-group-flush" v-else>
                                    <div v-for="req in groupStore.currentRequests" :key="req.id" class="list-group-item p-2">
                                        <div class="d-flex justify-content-between align-items-center mb-2">
                                            <span class="small fw-bold">{{ req.display_name }}</span>
                                            <span class="x-small text-muted">{{ req.requested_at.split(' ')[0] }}</span>
                                        </div>
                                        <div class="d-flex gap-1">
                                            <button class="btn btn-xs btn-success w-50" @click="handleRequestAction(req.id, 'approve')">承認</button>
                                            <button class="btn btn-xs btn-outline-danger w-50" @click="handleRequestAction(req.id, 'reject')">拒否</button>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <div v-if="groupStore.currentGroup.is_member" class="text-end">
                            <button v-if="groupStore.currentGroup.my_role_level === 3" class="btn btn-sm btn-outline-danger w-100" @click="handleDeleteGroup">
                                <i class="bi bi-exclamation-triangle-fill me-1"></i>グループを解散する
                            </button>
                            <button v-else class="btn btn-sm btn-outline-secondary w-100" @click="handleLeaveGroup">
                                <i class="bi bi-box-arrow-right me-1"></i>グループから退会
                            </button>
                        </div>
                    </div>

                    <div class="col-md-8 d-flex flex-column h-100">
                        <div class="card shadow-sm flex-grow-1 d-flex flex-column" style="min-height: 0;">
                            <div class="card-header bg-light d-flex justify-content-between align-items-center py-2">
                                <span class="fw-bold small"><i class="bi bi-people-fill me-1"></i>メンバーリスト</span>
                                <span class="badge bg-secondary">{{ groupStore.currentMembers.length }} 人</span>
                            </div>
                            <div class="card-body p-0 overflow-auto custom-scrollbar">
                                <table class="table table-hover align-middle mb-0 small">
                                    <thead class="table-light sticky-top">
                                        <tr>
                                            <th class="ps-3">ユーザー</th>
                                            <th>役職 (Role)</th>
                                            <th>権限Lv</th>
                                            <th class="text-end pe-3">操作</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        <tr v-for="member in groupStore.currentMembers" :key="member.user_id">
                                            <td class="ps-3">
                                                <div class="d-flex align-items-center gap-2">
                                                    <UserIcon :user="member" :size="32" />
                                                    <div class="d-flex flex-column">
                                                        <span class="fw-bold">{{ member.display_name }}</span>
                                                        <span class="x-small text-muted">{{ member.user_id }}</span>
                                                    </div>
                                                </div>
                                            </td>
                                            <td>
                                                <span v-if="editingMemberId !== member.user_id">{{ member.custom_title || '-' }}</span>
                                                <input v-else type="text" class="form-control form-control-sm" v-model="editForm.custom_title">
                                            </td>
                                            <td>
                                                <span v-if="editingMemberId !== member.user_id" class="badge" :class="'bg-' + getRoleColor(member.role_level)">Lv {{ member.role_level }}</span>
                                                <select v-else class="form-select form-select-sm" v-model.number="editForm.role_level">
                                                    <option :value="0">0: 一般</option>
                                                    <option :value="1">1: 招待可</option>
                                                    <option :value="2">2: 編集可</option>
                                                    <option :value="3" :disabled="groupStore.currentGroup.my_role_level < 3">3: 管理者</option>
                                                </select>
                                            </td>
                                            <td class="text-end pe-3">
                                                <template v-if="groupStore.currentGroup.my_role_level >= 2 && member.role_level <= groupStore.currentGroup.my_role_level">
                                                    <div v-if="editingMemberId !== member.user_id" class="btn-group btn-group-sm">
                                                        <button class="btn btn-outline-primary py-0 px-2" @click="startEditMember(member)"><i class="bi bi-pencil"></i></button>
                                                        <button v-if="member.role_level < 3 && member.user_id !== authStore.user?.user_id" class="btn btn-outline-danger py-0 px-2" @click="handleKickMember(member.user_id)" title="強制退会"><i class="bi bi-person-x-fill"></i></button>
                                                    </div>
                                                    <div v-else class="btn-group btn-group-sm">
                                                        <button class="btn btn-success py-0 px-2" @click="saveEditMember(member.user_id)">保存</button>
                                                        <button class="btn btn-secondary py-0 px-2" @click="editingMemberId = null">ｷｬﾝｾﾙ</button>
                                                    </div>
                                                </template>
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
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { Modal } from 'bootstrap'
import { useGroupStore } from '@/stores/groupStore'
import { useAuthStore } from '@/stores/authStore'
import UserIcon from '@/components/Common/UserIcon.vue'
import { Cropper } from 'vue-advanced-cropper'
import 'vue-advanced-cropper/dist/style.css'

const groupStore = useGroupStore()
const authStore = useAuthStore()

const modalRef = ref(null)
let modalInstance = null
const isDarkMode = ref(document.body.classList.contains('dark-mode'))

const activeTab = ref('my_groups')
const detailMode = ref(false)

// 検索用
const searchType = ref('')
const searchQuery = ref('')
const searchPerformed = ref(false)

// 作成用フォーム
const form = reactive({
    group_type: 'tent',
    name: '',
    description: '',
    visibility: 'public',
    iconBlob: null,
    headerBlob: null
})

// クロップ用
const iconCropperRef = ref(null)
const iconCropperSrc = ref(null)
const headerCropperRef = ref(null)
const headerCropperSrc = ref(null)

// メンバー編集用
const editingMemberId = ref(null)
const editForm = reactive({ role_level: 0, custom_title: '' })

const getIconUrl = (path) => path ? `/uploads/${path}` : ''
const roleLabel = (lvl) => {
    switch(lvl) {
        case 3: return '管理者 (Lv3)'
        case 2: return 'マネージャー (Lv2)'
        case 1: return 'モデレーター (Lv1)'
        default: return 'メンバー (Lv0)'
    }
}
const getRoleColor = (lvl) => {
    switch(lvl) {
        case 3: return 'danger'
        case 2: return 'warning text-dark'
        case 1: return 'info text-dark'
        default: return 'secondary'
    }
}

// --- Methods ---
const show = () => {
    activeTab.value = 'my_groups'
    detailMode.value = false
    groupStore.fetchMyGroups()
    if (!modalInstance) modalInstance = new Modal(modalRef.value)
    modalInstance.show()
}
const hide = () => { if (modalInstance) modalInstance.hide() }

// 外部から特定グループ詳細を開くためのメソッド
const showDetail = async (groupId) => {
    await groupStore.fetchGroupDetails(groupId)
    await groupStore.fetchMembers(groupId)
    if (groupStore.currentGroup?.my_role_level >= 1 && groupStore.currentGroup?.group_type === 'base') {
        await groupStore.fetchRequests(groupId)
    }
    detailMode.value = true
    
    // 【修正】すでにモーダルが生成されている場合でも show() を実行するように変更
    if (!modalInstance) {
        modalInstance = new Modal(modalRef.value)
    }
    modalInstance.show()
}

const handleSearch = async () => {
    await groupStore.searchGroups(searchQuery.value, searchType.value)
    searchPerformed.value = true
}

// --- 画像クロップ処理 ---
const onIconChange = (e) => {
    const file = e.target.files[0]
    if (file) { iconCropperSrc.value = URL.createObjectURL(file); form.iconBlob = null }
}
const onHeaderChange = (e) => {
    const file = e.target.files[0]
    if (file) { headerCropperSrc.value = URL.createObjectURL(file); form.headerBlob = null }
}
const applyCrop = (type) => {
    const cropperRef = type === 'icon' ? iconCropperRef.value : headerCropperRef.value
    const { canvas } = cropperRef.getResult()
    if (canvas) {
        const resizeCanvas = document.createElement('canvas')
        const ctx = resizeCanvas.getContext('2d')
        if (type === 'icon') { resizeCanvas.width = 240; resizeCanvas.height = 240 } 
        else { resizeCanvas.width = 1500; resizeCanvas.height = 500 }
        
        ctx.drawImage(canvas, 0, 0, resizeCanvas.width, resizeCanvas.height)
        resizeCanvas.toBlob((blob) => {
            if (type === 'icon') { form.iconBlob = blob; iconCropperSrc.value = null } 
            else { form.headerBlob = blob; headerCropperSrc.value = null }
        }, 'image/png', 0.9)
    }
}

const handleCreateGroup = async () => {
    const fd = new FormData()
    fd.append('name', form.name)
    fd.append('group_type', form.group_type)
    fd.append('description', form.description)
    fd.append('visibility', form.visibility)
    if (form.iconBlob) fd.append('icon', form.iconBlob, 'icon.png')
    if (form.headerBlob) fd.append('header', form.headerBlob, 'header.png')

    try {
        await groupStore.createGroup(fd)
        alert("グループを作成しました！")
        form.name = ''; form.description = ''; form.iconBlob = null; form.headerBlob = null
        activeTab.value = 'my_groups'
    } catch (e) { alert("作成に失敗しました: " + e.message) }
}

const handleJoinTent = async () => {
    if(!groupStore.currentGroup) return
    try {
        await groupStore.joinTent(groupStore.currentGroup.id)
        alert("参加しました！")
        await showDetail(groupStore.currentGroup.id)
    } catch (e) { alert("参加失敗: " + e.message) }
}

const handleRequestBase = async () => {
    if(!groupStore.currentGroup) return
    try {
        await groupStore.requestJoinBase(groupStore.currentGroup.id)
        alert("入会申請を送信しました！")
    } catch (e) { alert("申請失敗: " + e.message) }
}

const handleRequestAction = async (reqId, action) => {
    try {
        await groupStore.handleRequest(groupStore.currentGroup.id, reqId, action)
    } catch (e) { alert("処理失敗: " + e.message) }
}

// --- メンバー管理 ---
const startEditMember = (member) => {
    editingMemberId.value = member.user_id
    editForm.role_level = member.role_level
    editForm.custom_title = member.custom_title || ''
}
const saveEditMember = async (targetId) => {
    try {
        await groupStore.updateMemberRole(groupStore.currentGroup.id, targetId, editForm.role_level, editForm.custom_title)
        editingMemberId.value = null
    } catch (e) { alert("更新失敗: " + e.message) }
}
const handleKickMember = async (targetId) => {
    if(!confirm("本当に強制退会させますか？")) return
    try {
        await groupStore.removeMember(groupStore.currentGroup.id, targetId)
    } catch (e) { alert("退会処理失敗: " + e.message) }
}
const handleLeaveGroup = async () => {
    if(!confirm("グループから退会しますか？")) return
    try {
        await groupStore.removeMember(groupStore.currentGroup.id, authStore.user.user_id)
        detailMode.value = false
    } catch (e) { alert("退会失敗: " + e.message) }
}
const handleDeleteGroup = async () => {
    if(!confirm("本当にグループを解散(削除)しますか？この操作は元に戻せません。")) return
    try {
        await groupStore.deleteGroup(groupStore.currentGroup.id)
        detailMode.value = false
        activeTab.value = 'my_groups'
    } catch (e) { alert("削除失敗: " + e.message) }
}

defineExpose({ show, showDetail })
</script>

<style scoped>
.custom-scrollbar::-webkit-scrollbar { width: 6px; }
.custom-scrollbar::-webkit-scrollbar-thumb { background-color: rgba(0,0,0,0.2); border-radius: 3px; }
.x-small { font-size: 0.75rem; }
.cursor-pointer { cursor: pointer; }
.btn-xs { padding: 0.1rem 0.4rem; font-size: 0.75rem; }

.group-card { transition: transform 0.2s, box-shadow 0.2s; }
.group-card:hover { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(0,0,0,0.15) !important; }

.group-icon-wrapper {
    background-size: cover;
    background-position: center;
    background-color: #e9ecef;
    display: flex; align-items: center; justify-content: center;
}

.group-header-banner {
    height: 180px;
    background-size: cover;
    background-position: center;
    overflow: hidden;
}
.banner-overlay {
    background: linear-gradient(to top, rgba(0,0,0,0.8) 0%, rgba(0,0,0,0) 100%);
}

.cropper-wrapper { height: 250px; max-width: 100%; }

.animate-fade-in { animation: fadeIn 0.3s ease-out; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(5px); } to { opacity: 1; transform: translateY(0); } }
</style>
