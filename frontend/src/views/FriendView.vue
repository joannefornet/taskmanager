<template>
  <div class="container-fluid py-4 h-100 d-flex flex-column">
    <div class="view-header mb-3 d-flex justify-content-between align-items-center">
        <h1 class="view-title m-0">
            <i class="bi bi-people-fill text-primary"></i> コミュニティ
        </h1>
        <div class="d-flex gap-2 align-items-center">
            <button class="btn btn-primary btn-sm shadow-sm" @click="openGroupManager">
                <i class="bi bi-collection-fill me-1"></i> グループ管理・検索
            </button>
            <button class="help-btn" title="ガイドを表示" @click="showHelp = !showHelp">
                <i class="bi bi-question-lg"></i>
            </button>
        </div>
    </div>

    <div v-if="showHelp" class="alert alert-info small mb-3 shadow-sm border-0">
        <i class="bi bi-info-circle-fill me-2"></i>
        <strong>コミュニティ機能について:</strong><br>
        フレンドやグループ（Base/Tent）を通じて他のユーザーと繋がりましょう。<br>
        1. <strong>フレンド:</strong> ユーザーIDで検索して申請を送ります。フレンド限定のタスクを共有できます。<br>
        2. <strong>グループ (Base):</strong> 主に所属する部署やメインチームです（1人1つまで）。<br>
        3. <strong>グループ (Tent):</strong> サブプロジェクトや趣味のコミュニティです（複数所属可能）。<br>
        右上の「グループ管理・検索」ボタンから、新しいグループの作成や参加申請が可能です。
    </div>

    <div class="row g-4 flex-grow-1" style="min-height: 0;">
        <div class="col-xl-4 col-lg-5 d-flex flex-column gap-3 h-100">
            
            <div class="card shadow-sm border-0 flex-shrink-0">
                <div class="card-header bg-white border-bottom-0 pt-3 pb-0 fw-bold">
                    <i class="bi bi-search text-primary me-1"></i> ユーザーを探す
                </div>
                <div class="card-body">
                    <div class="input-group input-group-sm mb-3 shadow-sm rounded">
                        <input type="text" class="form-control border-0 bg-light" v-model="searchQuery" @keyup.enter="handleSearch" placeholder="ユーザーIDで検索...">
                        <button class="btn btn-primary px-3" @click="handleSearch" :disabled="friendStore.loading">
                            <span v-if="friendStore.loading" class="spinner-border spinner-border-sm"></span>
                            <span v-else>検索</span>
                        </button>
                    </div>

                    <div v-if="friendStore.searchResults.length > 0" class="list-group custom-scrollbar border-0 shadow-sm" style="max-height: 180px; overflow-y: auto;">
                        <div v-for="user in friendStore.searchResults" :key="user.user_id" class="list-group-item border-start-0 border-end-0 d-flex justify-content-between align-items-center py-2">
                            <div class="d-flex align-items-center gap-2 overflow-hidden">
                                <UserIcon :user="user" :size="32" class="flex-shrink-0" />
                                <div class="overflow-hidden">
                                    <div class="fw-bold small text-truncate">{{ user.display_name }}</div>
                                    <div class="text-muted x-small text-truncate">
                                        {{ user.base_name || '未所属' }} <span class="mx-1">|</span> ID: {{ user.user_id }}
                                    </div>
                                </div>
                            </div>
                            
                            <button v-if="user.friend_status === 'none'" class="btn btn-sm btn-outline-primary py-0 px-2 rounded-pill flex-shrink-0" @click="handleSendRequest(user.user_id)">
                                申請
                            </button>
                            <span v-else-if="user.friend_status === 'sent'" class="badge bg-secondary rounded-pill flex-shrink-0">申請中</span>
                            <span v-else-if="user.friend_status === 'received'" class="badge bg-warning text-dark rounded-pill flex-shrink-0">承認待ち</span>
                            <span v-else-if="user.friend_status === 'accepted'" class="badge bg-success rounded-pill flex-shrink-0">フレンド</span>
                        </div>
                    </div>
                    <div v-else-if="searchPerformed" class="text-center text-muted small py-3 bg-light rounded">
                        見つかりませんでした
                    </div>
                </div>
            </div>

            <div class="card shadow-sm border-0 flex-grow-1 d-flex flex-column" style="min-height: 0;">
                <div class="card-header bg-white border-bottom pt-3 pb-2 d-flex justify-content-between align-items-center">
                    <ul class="nav nav-pills card-header-pills custom-nav-pills w-100" style="font-size: 0.85rem;">
                        <li class="nav-item flex-grow-1 text-center">
                            <a class="nav-link py-1" :class="{active: requestTab === 'incoming'}" href="#" @click.prevent="requestTab = 'incoming'">
                                受信した申請 <span class="badge bg-danger rounded-pill ms-1" v-if="friendStore.requests.length > 0">{{ friendStore.requests.length }}</span>
                            </a>
                        </li>
                        <li class="nav-item flex-grow-1 text-center">
                            <a class="nav-link py-1" :class="{active: requestTab === 'outgoing'}" href="#" @click.prevent="requestTab = 'outgoing'">
                                送信済み <span class="badge bg-secondary rounded-pill ms-1" v-if="friendStore.outgoingRequests?.length > 0">{{ friendStore.outgoingRequests.length }}</span>
                            </a>
                        </li>
                    </ul>
                </div>
                <div class="card-body p-0 overflow-auto custom-scrollbar bg-light">
                    <div v-if="requestTab === 'incoming'">
                        <div v-if="friendStore.requests.length === 0" class="text-center text-muted small py-5 d-flex flex-column align-items-center">
                            <i class="bi bi-envelope-paper fs-1 text-secondary opacity-50 mb-2"></i>
                            新しいリクエストはありません
                        </div>
                        <div v-else class="list-group list-group-flush">
                            <div v-for="req in friendStore.requests" :key="req.user_id" class="list-group-item bg-transparent border-bottom p-3">
                                <div class="d-flex justify-content-between align-items-start mb-2">
                                    <div class="d-flex align-items-center gap-2">
                                        <UserIcon :user="req" :size="40" class="shadow-sm border border-white" />
                                        <div>
                                            <div class="fw-bold">{{ req.display_name }}</div>
                                            <div class="text-muted small">ID: {{ req.user_id }}</div>
                                        </div>
                                    </div>
                                    <span class="text-muted x-small bg-white px-2 py-1 rounded shadow-sm">{{ new Date(req.created_at).toLocaleDateString() }}</span>
                                </div>
                                <div class="d-grid mt-2">
                                    <button class="btn btn-success btn-sm shadow-sm rounded-pill" @click="handleAccept(req.user_id)">
                                        <i class="bi bi-person-check-fill me-1"></i> 承認する
                                    </button>
                                </div>
                            </div>
                        </div>
                    </div>
                    <div v-if="requestTab === 'outgoing'">
                        <div v-if="!friendStore.outgoingRequests || friendStore.outgoingRequests.length === 0" class="text-center text-muted small py-5 d-flex flex-column align-items-center">
                            <i class="bi bi-send fs-1 text-secondary opacity-50 mb-2"></i>
                            送信中のリクエストはありません
                        </div>
                        <div v-else class="list-group list-group-flush">
                            <div v-for="req in friendStore.outgoingRequests" :key="req.user_id" class="list-group-item bg-transparent border-bottom p-3 d-flex justify-content-between align-items-center">
                                <div class="d-flex align-items-center gap-2">
                                    <UserIcon :user="req" :size="32" class="opacity-75" />
                                    <div>
                                        <div class="fw-bold small">{{ req.display_name }}</div>
                                        <div class="text-muted x-small">ID: {{ req.user_id }}</div>
                                    </div>
                                </div>
                                <div class="text-end">
                                    <span class="badge bg-secondary mb-1">承認待ち</span>
                                    <div class="text-muted" style="font-size: 0.65rem;">{{ new Date(req.created_at).toLocaleDateString() }} 送信</div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>

        <div class="col-xl-8 col-lg-7 d-flex flex-column gap-3 h-100">
            
            <div class="row g-3 flex-shrink-0">
                <div class="col-md-6">
                    <div class="card shadow-sm border-0 h-100 group-info-card position-relative overflow-hidden" 
                         :class="{'bg-light text-muted': !groupStore.myBase}">
                        <div class="card-body p-3">
                            <div class="d-flex justify-content-between align-items-start mb-2">
                                <span class="badge bg-warning text-dark px-2 py-1 shadow-sm"><i class="bi bi-building me-1"></i> 所属 Base</span>
                                <button v-if="groupStore.myBase" class="btn btn-sm btn-link text-decoration-none p-0 fw-bold" @click="openGroupDetail(groupStore.myBase.id)">
                                    詳細 <i class="bi bi-arrow-right-short"></i>
                                </button>
                            </div>
                            
                            <div v-if="groupStore.myBase" class="d-flex align-items-center gap-3 mt-2">
                                <div class="group-icon-thumb rounded shadow-sm flex-shrink-0" :style="{ backgroundImage: `url(${getIconUrl(groupStore.myBase.icon_path)})` }">
                                    <i v-if="!groupStore.myBase.icon_path" class="bi bi-building fs-3 opacity-50"></i>
                                </div>
                                <div class="overflow-hidden">
                                    <h5 class="fw-bold mb-1 text-truncate">{{ groupStore.myBase.name }}</h5>
                                    <div class="small text-muted d-flex align-items-center gap-2">
                                        <span class="badge bg-primary bg-opacity-10 text-primary border border-primary border-opacity-25">権限: Lv{{ groupStore.myBase.role_level }}</span>
                                    </div>
                                </div>
                            </div>
                            <div v-else class="text-center py-3 small opacity-75">
                                現在Baseに所属していません。<br>グループ検索から参加申請を行ってください。
                            </div>
                        </div>
                    </div>
                </div>

                <div class="col-md-6">
                    <div class="card shadow-sm border-0 h-100 group-info-card">
                        <div class="card-body p-3 d-flex flex-column">
                            <span class="badge bg-info text-dark px-2 py-1 shadow-sm align-self-start mb-2"><i class="bi bi-tent me-1"></i> 所属 Tents</span>
                            
                            <div v-if="groupStore.myTents && groupStore.myTents.length > 0" class="d-flex flex-wrap gap-2 overflow-auto custom-scrollbar flex-grow-1 pb-1">
                                <div v-for="tent in groupStore.myTents" :key="tent.id" 
                                     class="tent-badge d-flex align-items-center gap-2 p-1 pe-2 bg-light border rounded-pill shadow-sm cursor-pointer"
                                     @click="openGroupDetail(tent.id)" title="詳細を開く">
                                    <img v-if="tent.icon_path" :src="getIconUrl(tent.icon_path)" class="rounded-circle" style="width: 24px; height: 24px; object-fit: cover;">
                                    <div v-else class="bg-secondary rounded-circle d-flex align-items-center justify-content-center text-white" style="width: 24px; height: 24px; font-size: 0.7rem;">
                                        <i class="bi bi-tent"></i>
                                    </div>
                                    <span class="small fw-bold text-truncate" style="max-width: 100px;">{{ tent.name }}</span>
                                </div>
                            </div>
                            <div v-else class="text-center py-3 small text-muted opacity-75 flex-grow-1 d-flex align-items-center justify-content-center">
                                所属しているTentはありません
                            </div>
                            
                            <div v-if="groupStore.myBase && groupStore.myBase.role_level >= 1 && groupStore.currentRequests.length > 0" 
                                 class="mt-2 p-2 bg-danger bg-opacity-10 border border-danger border-opacity-25 rounded d-flex justify-content-between align-items-center cursor-pointer"
                                 @click="openGroupDetail(groupStore.myBase.id)">
                                <span class="text-danger small fw-bold"><i class="bi bi-bell-fill me-1"></i> Baseへの入会申請が届いています</span>
                                <span class="badge bg-danger rounded-pill">{{ groupStore.currentRequests.length }}</span>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <div class="card shadow-sm border-0 flex-grow-1 d-flex flex-column" style="min-height: 0;">
                <div class="card-header bg-white border-bottom fw-bold d-flex justify-content-between align-items-center py-3">
                    <span class="fs-5"><i class="bi bi-person-lines-fill text-success me-2"></i> フレンドリスト</span>
                    <span class="badge bg-success bg-opacity-10 text-success border border-success px-3 py-2 rounded-pill">{{ friendStore.friends.length }} 人</span>
                </div>
                <div class="card-body p-2 overflow-auto custom-scrollbar bg-light">
                    <div v-if="friendStore.friends.length === 0" class="text-center text-muted py-5 h-100 d-flex flex-column justify-content-center align-items-center">
                        <div class="display-1 mb-3 opacity-25">🤝</div>
                        <h5 class="fw-bold">まだフレンドがいません</h5>
                        <p class="small">左の検索からユーザーを探して、繋がりを広げましょう！</p>
                    </div>
                    <div v-else class="row g-2">
                        <div class="col-xl-6 col-md-12" v-for="friend in friendStore.friends" :key="friend.user_id">
                            <div class="friend-card border-0 rounded-3 p-3 d-flex gap-3 align-items-center bg-white h-100 shadow-sm cursor-pointer position-relative overflow-hidden" 
                                 @click="openProfile(friend)">
                                <div class="position-absolute top-0 end-0 h-100 w-25 bg-success opacity-10" style="clip-path: polygon(20% 0, 100% 0, 100% 100%, 0% 100%);"></div>
                                
                                <UserIcon :user="friend" :size="56" class="flex-shrink-0 shadow-sm border border-2 border-white" />
                                <div class="flex-grow-1 overflow-hidden z-index-1">
                                    <div class="fw-bold fs-6 text-truncate mb-1">{{ friend.display_name }}</div>
                                    <div class="d-flex align-items-center gap-2 mb-1">
                                        <span class="badge bg-secondary fw-normal x-small text-truncate" style="max-width: 120px;">
                                            <i class="bi bi-building me-1"></i>{{ friend.base_name || '未所属' }}
                                        </span>
                                    </div>
                                    <div class="x-small text-muted text-truncate" :title="friend.bio">
                                        {{ friend.bio || '自己紹介はありません' }}
                                    </div>
                                </div>
                                <div class="text-success opacity-50 z-index-1 flex-shrink-0">
                                    <i class="bi bi-chevron-right fs-4"></i>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <Teleport to="body">
        <div v-if="showProfileModal && selectedFriend" class="modal-backdrop-custom" @click.self="closeProfile">
            <div class="profile-modal-content animate-pop-in card shadow-lg border-0 overflow-hidden">
                <div class="card-header bg-success text-white d-flex justify-content-between align-items-center py-3 border-0">
                    <h5 class="m-0 fw-bold"><i class="bi bi-person-badge-fill me-2"></i>Profile</h5>
                    <button class="btn-close btn-close-white" @click="closeProfile"></button>
                </div>
                
                <div class="card-body p-0 d-flex flex-column">
                    <div class="p-4 d-flex gap-4 align-items-center border-bottom bg-light">
                        <UserIcon :user="selectedFriend" :size="90" class="shadow rounded-circle border border-4 border-white flex-shrink-0" />
                        <div class="flex-grow-1 overflow-hidden">
                            <div class="d-flex align-items-center gap-2 mb-1">
                                <h3 class="fw-bold m-0 text-truncate">{{ selectedFriend.display_name }}</h3>
                                <span class="badge bg-dark rounded-pill">Tier {{ selectedFriend.tier || 4 }}</span>
                            </div>
                            <div class="text-secondary small fw-bold mb-2">ID: {{ selectedFriend.user_id }}</div>
                            <div class="d-inline-block badge bg-secondary mb-2 fs-6 fw-normal"><i class="bi bi-building me-1"></i> {{ selectedFriend.base_name || 'Base未所属' }}</div>
                        </div>
                    </div>

                    <div class="p-4 bg-white flex-grow-1">
                        <div class="mb-4">
                            <h6 class="text-muted fw-bold x-small mb-2 text-uppercase letter-spacing-1">Biography</h6>
                            <div class="p-3 bg-light rounded border text-dark small" style="white-space: pre-wrap; min-height: 60px; line-height: 1.6;">{{ selectedFriend.bio || '自己紹介はありません。' }}</div>
                        </div>

                        <h6 class="text-muted fw-bold x-small mb-3 text-uppercase letter-spacing-1"><i class="bi bi-graph-up-arrow me-1"></i> Activity Stats</h6>
                        
                        <div class="row g-3 text-center">
                            <div class="col-6 col-md-3">
                                <div class="stat-box p-3 rounded bg-light border transition-hover shadow-sm">
                                    <div class="stat-label text-muted x-small fw-bold mb-1">累計</div>
                                    <div class="stat-value fs-3 fw-bold text-dark">{{ friendStats.total }}<span class="x-small ms-1 text-muted">h</span></div>
                                </div>
                            </div>
                            <div class="col-6 col-md-3">
                                <div class="stat-box p-3 rounded bg-primary bg-opacity-10 border border-primary border-opacity-25 transition-hover shadow-sm">
                                    <div class="stat-label text-primary x-small fw-bold mb-1">今月</div>
                                    <div class="stat-value fs-3 fw-bold text-primary">{{ friendStats.month }}<span class="x-small ms-1">h</span></div>
                                </div>
                            </div>
                            <div class="col-6 col-md-3">
                                <div class="stat-box p-3 rounded bg-success bg-opacity-10 border border-success border-opacity-25 transition-hover shadow-sm">
                                    <div class="stat-label text-success x-small fw-bold mb-1">今週</div>
                                    <div class="stat-value fs-3 fw-bold text-success">{{ friendStats.week }}<span class="x-small ms-1">h</span></div>
                                </div>
                            </div>
                            <div class="col-6 col-md-3">
                                <div class="stat-box p-3 rounded bg-info bg-opacity-10 border border-info border-opacity-25 transition-hover shadow-sm">
                                    <div class="stat-label text-info x-small fw-bold mb-1">今日</div>
                                    <div class="stat-value fs-3 fw-bold text-info">{{ friendStats.day }}<span class="x-small ms-1">h</span></div>
                                </div>
                            </div>
                        </div>

                        <div class="mt-4 text-end">
                            <p class="x-small text-muted mb-0">
                                <i class="bi bi-info-circle me-1"></i>フレンド公開設定のタスク実績が集計されています。
                            </p>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </Teleport>

    <GroupManagerModal ref="groupManagerModalRef" />
  </div>
</template>

<script setup>
import { ref, onMounted, computed, watch } from 'vue'
import { useFriendStore } from '@/stores/friendStore'
import { useTaskStore } from '@/stores/taskStore'
import { useGroupStore } from '@/stores/groupStore'
import UserIcon from '@/components/Common/UserIcon.vue'
import GroupManagerModal from '@/components/Groups/GroupManagerModal.vue'

const friendStore = useFriendStore()
const taskStore = useTaskStore()
const groupStore = useGroupStore()

const searchQuery = ref('')
const searchPerformed = ref(false)
const showHelp = ref(false)

// リクエストタブ管理 ('incoming' | 'outgoing')
const requestTab = ref('incoming')

// モーダル制御
const showProfileModal = ref(false)
const selectedFriend = ref(null)

const groupManagerModalRef = ref(null)

const openGroupManager = () => {
    if (groupManagerModalRef.value) {
        groupManagerModalRef.value.show()
    }
}

// 特定のグループ詳細を開くためのショートカット
const openGroupDetail = (groupId) => {
    if (groupManagerModalRef.value) {
        groupManagerModalRef.value.showDetail(groupId)
    }
}

// アイコンURLの生成
const getIconUrl = (path) => path ? `/uploads/${path}` : ''

const handleSearch = async () => {
    if (!searchQuery.value.trim()) return
    await friendStore.searchUsers(searchQuery.value)
    searchPerformed.value = true
}

const handleSendRequest = async (targetId) => {
    try {
        await friendStore.sendRequest(targetId)
        // 申請送信後、送信済みリストを更新
        if (friendStore.fetchOutgoingRequests) {
            await friendStore.fetchOutgoingRequests()
        }
        alert('申請を送信しました')
    } catch (e) {
        alert('送信に失敗しました: ' + e.message)
    }
}

const handleAccept = async (requesterId) => {
    try {
        await friendStore.acceptRequest(requesterId)
        alert('フレンドになりました！')
    } catch (e) {
        alert('承認に失敗しました: ' + e.message)
    }
}

const openProfile = (friend) => {
    selectedFriend.value = friend
    showProfileModal.value = true
}

const closeProfile = () => {
    showProfileModal.value = false
    selectedFriend.value = null
}

// 統計情報の算出ロジック
const friendStats = computed(() => {
    if (!selectedFriend.value) return { total: 0, month: 0, week: 0, day: 0 }
    
    const uid = selectedFriend.value.user_id
    const tasks = taskStore.tasks.filter(t => t.assignee_id === uid)
    
    let total = 0, month = 0, week = 0, day = 0
    
    const now = new Date()
    const currentYear = now.getFullYear()
    const currentMonth = now.getMonth()
    const todayStr = now.toISOString().split('T')[0]
    
    const startOfWeek = new Date(now)
    const dayOfWeek = startOfWeek.getDay() // 0:Sun
    startOfWeek.setHours(0,0,0,0)
    startOfWeek.setDate(startOfWeek.getDate() - dayOfWeek)
    const endOfWeek = new Date(startOfWeek)
    endOfWeek.setDate(endOfWeek.getDate() + 6)
    endOfWeek.setHours(23,59,59,999)

    tasks.forEach(t => {
        if (t.daily_hours && Array.isArray(t.daily_hours)) {
            t.daily_hours.forEach(h => {
                const hVal = parseFloat(h.hours) || 0
                if (hVal > 0) {
                    total += hVal
                    
                    const d = new Date(h.date)
                    if (d.getFullYear() === currentYear && d.getMonth() === currentMonth) {
                        month += hVal
                    }
                    if (d >= startOfWeek && d <= endOfWeek) {
                        week += hVal
                    }
                    if (h.date === todayStr) {
                        day += hVal
                    }
                }
            })
        }
    })
    
    return {
        total: Math.round(total * 10) / 10,
        month: Math.round(month * 10) / 10,
        week: Math.round(week * 10) / 10,
        day: Math.round(day * 10) / 10
    }
})

onMounted(async () => {
    // 必要なデータをすべて取得
    friendStore.fetchFriends()
    friendStore.fetchRequests()
    
    if (friendStore.fetchOutgoingRequests) {
        friendStore.fetchOutgoingRequests()
    }

    await groupStore.fetchMyGroups()
    // 管理者（role_level >= 1）なら入会リクエストを取得しておく
    if (groupStore.myBase && groupStore.myBase.role_level >= 1) {
        groupStore.fetchRequests(groupStore.myBase.id)
    }
})
</script>

<style scoped>
.x-small { font-size: 0.75rem; }
.letter-spacing-1 { letter-spacing: 1px; }
.z-index-1 { z-index: 1; }

.custom-scrollbar::-webkit-scrollbar { width: 6px; }
.custom-scrollbar::-webkit-scrollbar-thumb { background-color: rgba(0,0,0,0.15); border-radius: 3px; }

/* ナビゲーションタブのカスタマイズ */
.custom-nav-pills .nav-link {
    color: #6c757d;
    font-weight: bold;
    border-radius: 20px;
    transition: all 0.2s;
}
.custom-nav-pills .nav-link:hover {
    background-color: #f8f9fa;
}
.custom-nav-pills .nav-link.active {
    background-color: var(--bs-primary);
    color: white;
}

/* グループカード関連 */
.group-info-card {
    transition: transform 0.2s;
    border: 1px solid rgba(0,0,0,0.05) !important;
}
.group-icon-thumb {
    width: 48px; 
    height: 48px; 
    background-size: cover; 
    background-position: center; 
    background-color: #e9ecef; 
    display: flex; 
    align-items: center; 
    justify-content: center;
}
.tent-badge {
    transition: all 0.2s;
}
.tent-badge:hover {
    background-color: #e2e3e5 !important;
    transform: translateY(-2px);
}

/* フレンドカード関連 */
.friend-card {
    transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1);
}
.friend-card:hover {
    transform: translateY(-3px);
    box-shadow: 0 8px 16px rgba(0,0,0,0.1) !important;
}
.friend-card:hover .bi-chevron-right {
    opacity: 1 !important;
    transform: translateX(3px);
    transition: all 0.2s;
}
.cursor-pointer { cursor: pointer; }

/* モーダル関連 */
.modal-backdrop-custom {
    position: fixed; top: 0; left: 0; width: 100vw; height: 100vh;
    background: rgba(0, 0, 0, 0.6); z-index: 2000; 
    display: flex; align-items: center; justify-content: center;
    backdrop-filter: blur(4px);
}

.profile-modal-content {
    width: 550px;
    max-width: 95%;
    max-height: 90vh;
    background: white;
    border-radius: 20px;
    display: flex;
    flex-direction: column;
}

.animate-pop-in { animation: popIn 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275); }
@keyframes popIn { 
    0% { transform: scale(0.9); opacity: 0; } 
    100% { transform: scale(1); opacity: 1; } 
}

.stat-value {
    line-height: 1;
    letter-spacing: -1px;
}
.transition-hover {
    transition: all 0.2s;
}
.transition-hover:hover {
    transform: translateY(-2px);
}
</style>
