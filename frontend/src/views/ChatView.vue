<template>
  <div class="h-100 d-flex overflow-hidden">
    
    <div class="chat-sidebar d-flex flex-column border-end bg-light" style="width: 280px; min-width: 280px;">
        <div class="p-3 border-bottom bg-white">
            <div class="d-flex justify-content-between align-items-center mb-2">
                <h5 class="mb-0 fw-bold"><i class="bi bi-chat-dots-fill text-primary me-2"></i>Chats</h5>
                <div class="d-flex gap-1">
                    <button class="btn btn-sm btn-outline-primary" @click="openUserSearchModal" title="DMを開始 (ユーザー検索)">
                        <i class="bi bi-person-plus-fill"></i>
                    </button>
                    <button class="btn btn-sm btn-outline-secondary" @click="openGroupModal" title="グループ作成">
                        <i class="bi bi-people-fill"></i>
                    </button>
                </div>
            </div>
        </div>

        <div class="flex-grow-1 overflow-auto custom-scrollbar p-2">
            <div class="mb-3">
                <div class="text-uppercase text-muted x-small fw-bold px-2 mb-1 d-flex justify-content-between align-items-center">
                    <span>Direct Messages</span>
                    <span class="badge bg-secondary rounded-pill" v-if="mergedDmList.length > 0">{{ mergedDmList.length }}</span>
                </div>
                
                <div v-for="item in mergedDmList" :key="item.uniqueKey" 
                     class="channel-item p-2 rounded d-flex align-items-center gap-2 cursor-pointer"
                     :class="{ 'active': item.isChannel && chatStore.activeChannelId === item.id, 'fw-bold': (item.unread_count || 0) > 0 }"
                     @click="handleDmClick(item)">
                    
                    <div class="position-relative">
                        <UserIcon :user="item.user" :size="32" />
                        <span v-if="!item.isChannel" class="position-absolute bottom-0 end-0 bg-success border border-white rounded-circle" style="width: 10px; height: 10px;" title="フレンド (未会話)"></span>
                    </div>
                    
                    <div class="flex-grow-1 overflow-hidden">
                        <div class="d-flex justify-content-between align-items-center">
                            <span class="text-truncate">{{ item.name }}</span>
                            <span v-if="item.unread_count > 0" class="badge bg-danger rounded-pill">{{ item.unread_count }}</span>
                        </div>
                        <div class="text-muted x-small text-truncate">
                            <span v-if="!item.isChannel" class="text-primary opacity-75">
                                <i class="bi bi-stars"></i> 会話を始めよう
                            </span>
                            <span v-else>
                                {{ item.last_message || '画像/スタンプ' }}
                            </span>
                        </div>
                    </div>
                </div>
                
                <div v-if="mergedDmList.length === 0" class="text-center text-muted small py-4">
                    <p class="mb-1">まだ履歴がありません</p>
                    <button class="btn btn-sm btn-link" @click="router.push('/friends')">フレンドを探す</button>
                </div>
            </div>

            <div class="mb-3">
                <div class="text-uppercase text-muted x-small fw-bold px-2 mb-1">Groups</div>
                <div v-for="ch in groupChannels" :key="ch.id" 
                     class="channel-item p-2 rounded d-flex align-items-center gap-2 cursor-pointer"
                     :class="{ 'active': chatStore.activeChannelId === ch.id, 'fw-bold': ch.unread_count > 0 }"
                     @click="chatStore.setActiveChannel(ch.id)">
                    
                    <div class="group-icon bg-secondary text-white rounded-circle d-flex align-items-center justify-content-center" style="width: 32px; height: 32px;">
                        <i class="bi bi-people-fill"></i>
                    </div>
                    
                    <div class="flex-grow-1 overflow-hidden">
                        <div class="d-flex justify-content-between align-items-center">
                            <span class="text-truncate"># {{ ch.name }}</span>
                            <span v-if="ch.unread_count > 0" class="badge bg-danger rounded-pill">{{ ch.unread_count }}</span>
                        </div>
                        <div class="text-muted x-small text-truncate">
                            {{ ch.last_message || 'まだメッセージはありません' }}
                        </div>
                    </div>
                </div>
            </div>
        </div>
        
        <div class="p-2 border-top bg-white text-center">
            <button class="btn btn-outline-secondary btn-sm w-100" @click="router.push('/friends')">
                <i class="bi bi-person-plus me-1"></i>フレンド管理
            </button>
        </div>
    </div>

    <div class="flex-grow-1 d-flex flex-column bg-white position-relative" style="min-width: 0;">
        <template v-if="chatStore.activeChannelId">
            <div class="chat-header p-3 border-bottom d-flex align-items-center shadow-sm z-index-10 bg-white">
                <div class="fw-bold fs-5 text-truncate d-flex align-items-center">
                    <span v-if="activeChannelInfo?.type === 'group'" class="badge bg-secondary me-2">Group</span>
                    <span v-else class="badge bg-primary me-2">DM</span>
                    {{ activeChannelInfo?.name }}
                </div>
            </div>

            <div class="chat-timeline flex-grow-1 overflow-auto p-3 d-flex flex-column gap-3 custom-scrollbar" ref="timelineRef">
                <div v-for="(msg, index) in chatStore.messages" :key="msg.id" 
                     class="message-row d-flex gap-3 animate-fade-in"
                     :class="{ 'my-message flex-row-reverse': isMe(msg.user_id) }">
                    
                    <UserIcon v-if="!isMe(msg.user_id)" :user="{ icon_path: msg.icon_path, display_name: msg.display_name }" :size="40" class="flex-shrink-0 mt-1" />
                    
                    <div class="message-content d-flex flex-column" :class="{ 'align-items-end': isMe(msg.user_id) }">
                        <div class="d-flex align-items-baseline gap-2 mb-1">
                            <span class="fw-bold small" v-if="!isMe(msg.user_id)">{{ msg.display_name }}</span>
                            <span class="text-muted x-small">{{ formatTime(msg.created_at) }}</span>
                        </div>
                        
                        <div class="message-bubble p-2 rounded shadow-sm text-break" 
                             :class="isMe(msg.user_id) ? 'bg-primary text-white my-bubble' : 'bg-light border other-bubble'">
                            {{ msg.content }}
                        </div>
                    </div>
                </div>
                <div v-if="chatStore.messages.length === 0" class="text-center text-muted py-5">
                    <i class="bi bi-chat-dots fs-1 d-block mb-2"></i>
                    メッセージを送って会話を始めましょう
                </div>
            </div>

            <div class="chat-input-area p-3 border-top bg-light">
                <div class="input-group">
                    <textarea 
                        class="form-control" 
                        rows="1" 
                        placeholder="メッセージを送信..." 
                        v-model="inputContent"
                        @keydown.enter.exact.prevent="handleSend"
                        style="resize: none; min-height: 40px;"
                    ></textarea>
                    <button class="btn btn-primary px-4" @click="handleSend" :disabled="!inputContent.trim()">
                        <i class="bi bi-send-fill"></i>
                    </button>
                </div>
                <div class="text-muted x-small mt-1 ms-1">
                    Enterで送信 / Shift+Enterで改行
                </div>
            </div>
        </template>

        <template v-else>
            <div class="h-100 d-flex flex-column align-items-center justify-content-center text-muted bg-light">
                <div class="text-center p-4">
                    <i class="bi bi-chat-left-text display-1 mb-3 opacity-25 text-primary"></i>
                    <h4>Welcome to Chat</h4>
                    <p>左のリストからチャンネルを選択するか、<br>新しい会話を始めましょう。</p>
                    <button class="btn btn-primary mt-3" @click="openUserSearchModal">
                        <i class="bi bi-search me-1"></i>ユーザーを探してDMする
                    </button>
                </div>
            </div>
        </template>
    </div>

    <div class="modal fade" id="groupCreateModal" tabindex="-1" ref="groupModalRef">
        <div class="modal-dialog modal-dialog-centered">
            <div class="modal-content">
                <div class="modal-header">
                    <h5 class="modal-title">グループ作成</h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                </div>
                <div class="modal-body">
                    <div class="mb-3">
                        <label class="form-label">グループ名</label>
                        <input type="text" class="form-control" v-model="newGroupName" placeholder="例: 開発チームA">
                    </div>
                    <div class="mb-3">
                        <label class="form-label">メンバー選択</label>
                        <div class="border rounded p-2 overflow-auto custom-scrollbar" style="max-height: 200px;">
                            <div v-for="friend in friendStore.friends" :key="friend.user_id" class="form-check">
                                <input class="form-check-input" type="checkbox" :value="friend.user_id" v-model="selectedMembers" :id="'m-'+friend.user_id">
                                <label class="form-check-label d-flex align-items-center gap-2" :for="'m-'+friend.user_id">
                                    <UserIcon :user="friend" :size="24" />
                                    <span>{{ friend.display_name }}</span>
                                </label>
                            </div>
                            <div v-if="friendStore.friends.length === 0" class="text-muted small p-2">
                                フレンドがいません
                            </div>
                        </div>
                    </div>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">キャンセル</button>
                    <button type="button" class="btn btn-primary" @click="createGroup" :disabled="!newGroupName || selectedMembers.length === 0">作成</button>
                </div>
            </div>
        </div>
    </div>

    <div class="modal fade" id="userSearchModal" tabindex="-1" ref="userSearchModalRef">
        <div class="modal-dialog modal-dialog-centered">
            <div class="modal-content">
                <div class="modal-header">
                    <h5 class="modal-title"><i class="bi bi-search me-2"></i>DMを送るユーザーを探す</h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                </div>
                <div class="modal-body">
                    <div class="input-group mb-3">
                        <input type="text" class="form-control" v-model="userSearchQuery" @keyup.enter="executeUserSearch" placeholder="ユーザーID または 名前 (知人のみ)">
                        <button class="btn btn-primary" @click="executeUserSearch" :disabled="isSearching">
                            <span v-if="isSearching" class="spinner-border spinner-border-sm"></span>
                            <span v-else>検索</span>
                        </button>
                    </div>
                    <div class="form-text small mb-2">
                        ※ 知人（フレンド・同じグループ）は部分一致、それ以外はID完全一致で検索されます。
                    </div>

                    <div class="list-group custom-scrollbar" style="max-height: 300px; overflow-y: auto;">
                        <div v-for="user in searchResults" :key="user.user_id" 
                             class="list-group-item list-group-item-action d-flex align-items-center justify-content-between">
                            <div class="d-flex align-items-center gap-2">
                                <UserIcon :user="user" :size="36" />
                                <div>
                                    <div class="fw-bold">{{ user.display_name }}</div>
                                    <div class="text-muted x-small">
                                        {{ user.department || '未所属' }} 
                                        <span v-if="user.is_known" class="badge bg-info text-dark ms-1" style="font-size: 0.6rem;">知人</span>
                                    </div>
                                </div>
                            </div>
                            <button class="btn btn-sm btn-outline-primary" @click="startDmFromSearch(user)">
                                <i class="bi bi-chat-text-fill"></i>
                            </button>
                        </div>
                        <div v-if="searchPerformed && searchResults.length === 0" class="text-center text-muted py-3">
                            該当するユーザーが見つかりませんでした
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>

  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, nextTick, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useChatStore } from '@/stores/chatStore'
import { useAuthStore } from '@/stores/authStore'
import { useFriendStore } from '@/stores/friendStore'
import UserIcon from '@/components/Common/UserIcon.vue'
import { Modal } from 'bootstrap'

const router = useRouter()
const chatStore = useChatStore()
const authStore = useAuthStore()
const friendStore = useFriendStore()

const timelineRef = ref(null)
const inputContent = ref('')

// モーダル関連
const groupModalRef = ref(null)
const userSearchModalRef = ref(null)
let groupModalInstance = null
let userSearchModalInstance = null

const newGroupName = ref('')
const selectedMembers = ref([])

// ユーザー検索関連
const userSearchQuery = ref('')
const searchResults = ref([])
const isSearching = ref(false)
const searchPerformed = ref(false)

// --- Computed ---

// グループチャンネルのみ抽出
const groupChannels = computed(() => chatStore.channels.filter(c => c.type !== 'dm'))

// DMリストの統合ロジック
// (既存のDMチャンネル + 未会話のフレンド)
const mergedDmList = computed(() => {
    const dms = chatStore.channels.filter(c => c.type === 'dm')
    const friends = friendStore.friends
    const myId = authStore.user?.user_id

    // 既存DMの相手ユーザーIDセットを作成
    // DMチャンネルのメンバー情報から相手を探す
    const existingDmUserIds = new Set()
    
    // DMオブジェクトに相手ユーザー情報を付与して整形
    const formattedDms = dms.map(dm => {
        // chatStore.js の実装により、dm.members にメンバー情報が含まれている前提
        // もしメンバー情報がなければ、dm.name 等をフォールバック使用
        let targetUser = null
        if (dm.members && dm.members.length > 0) {
            targetUser = dm.members.find(m => m.user_id !== myId)
        }
        
        // 相手が見つかった場合、そのIDを記録
        if (targetUser) {
            existingDmUserIds.add(targetUser.user_id)
        }

        return {
            id: dm.id,
            uniqueKey: `channel-${dm.id}`,
            name: dm.name,
            last_message: dm.last_message,
            updated_at: dm.updated_at,
            unread_count: dm.unread_count,
            isChannel: true, // 既にチャンネルがある
            user: targetUser || { display_name: dm.name, icon_path: dm.icon_path } // UserIcon用
        }
    })

    // チャンネルが存在しないフレンドをリスト化
    const friendDms = friends
        .filter(f => !existingDmUserIds.has(f.user_id))
        .map(f => ({
            id: null, // チャンネルIDはまだない
            target_id: f.user_id, // クリック時に使用
            uniqueKey: `friend-${f.user_id}`,
            name: f.display_name,
            last_message: null,
            updated_at: '1970-01-01', // ソート順を下にするため古い日付
            unread_count: 0,
            isChannel: false,
            user: f
        }))

    // 統合してソート
    // 1. 最新メッセージ日時順 (新しい順)
    // 2. チャンネルがないものは名前順
    return [...formattedDms, ...friendDms].sort((a, b) => {
        // 両方チャンネルありなら日付比較
        if (a.isChannel && b.isChannel) {
            return new Date(b.updated_at) - new Date(a.updated_at)
        }
        // チャンネルありを優先
        if (a.isChannel && !b.isChannel) return -1
        if (!a.isChannel && b.isChannel) return 1
        
        // 両方チャンネルなしなら名前順
        return a.name.localeCompare(b.name)
    })
})

const activeChannelInfo = computed(() => chatStore.channels.find(c => c.id === chatStore.activeChannelId))

const isMe = (userId) => authStore.user && authStore.user.user_id === userId

const formatTime = (dateStr) => {
    const d = new Date(dateStr)
    const now = new Date()
    const isToday = d.toDateString() === now.toDateString()
    
    const timeStr = d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    if (isToday) return timeStr
    return `${d.getMonth()+1}/${d.getDate()} ${timeStr}`
}

// --- Methods ---
const scrollToBottom = () => {
    nextTick(() => {
        if (timelineRef.value) {
            timelineRef.value.scrollTop = timelineRef.value.scrollHeight
        }
    })
}

const handleSend = async () => {
    const text = inputContent.value
    if (!text.trim()) return
    
    inputContent.value = '' 
    await chatStore.sendMessage(text)
    scrollToBottom()
}

// DMリストクリック時の処理
const handleDmClick = async (item) => {
    if (item.isChannel) {
        // 既存チャンネルへ移動
        chatStore.setActiveChannel(item.id)
    } else {
        // 未会話フレンド：チャンネル作成(取得)して移動
        const channelId = await chatStore.startDirectMessage(item.target_id)
        if (channelId) {
            chatStore.setActiveChannel(channelId)
        }
    }
}

// ユーザー検索モーダル
const openUserSearchModal = () => {
    userSearchQuery.value = ''
    searchResults.value = []
    searchPerformed.value = false
    if (!userSearchModalInstance) userSearchModalInstance = new Modal(userSearchModalRef.value)
    userSearchModalInstance.show()
}

const executeUserSearch = async () => {
    if (!userSearchQuery.value.trim()) return
    isSearching.value = true
    searchPerformed.value = false
    try {
        searchResults.value = await chatStore.searchUsers(userSearchQuery.value)
    } finally {
        isSearching.value = false
        searchPerformed.value = true
    }
}

const startDmFromSearch = async (user) => {
    // 自分自身には送れない
    if (isMe(user.user_id)) {
        alert("自分自身とはチャットできません")
        return
    }
    
    const channelId = await chatStore.startDirectMessage(user.user_id)
    if (channelId) {
        if (userSearchModalInstance) userSearchModalInstance.hide()
        chatStore.setActiveChannel(channelId)
    } else {
        alert("チャットの開始に失敗しました")
    }
}

// グループ作成モーダル
const openGroupModal = async () => {
    await friendStore.fetchFriends()
    newGroupName.value = ''
    selectedMembers.value = []
    if (!groupModalInstance) groupModalInstance = new Modal(groupModalRef.value)
    groupModalInstance.show()
}

const createGroup = async () => {
    if (!newGroupName.value || selectedMembers.value.length === 0) return
    
    const success = await chatStore.createGroupChannel(newGroupName.value, selectedMembers.value)
    if (success) {
        groupModalInstance.hide()
    } else {
        alert("グループ作成に失敗しました")
    }
}

// --- Lifecycle ---
onMounted(async () => {
    // 並列でデータ取得
    await Promise.all([
        chatStore.fetchChannels(),
        friendStore.fetchFriends() // フレンド情報を取得してDMリストに統合
    ])
    
    chatStore.startPolling()
})

onUnmounted(() => {
    chatStore.stopPolling()
})

watch(() => chatStore.messages.length, () => {
    scrollToBottom()
})

watch(() => chatStore.activeChannelId, () => {
    scrollToBottom()
})
</script>

<style scoped>
.channel-item {
    transition: background-color 0.2s;
}
.channel-item:hover {
    background-color: #e9ecef;
}
.channel-item.active {
    background-color: #e3f2fd;
}

.x-small { font-size: 0.75rem; }
.custom-scrollbar::-webkit-scrollbar { width: 6px; }
.custom-scrollbar::-webkit-scrollbar-thumb { background-color: rgba(0,0,0,0.2); border-radius: 3px; }

.message-bubble {
    max-width: 600px;
    position: relative;
    line-height: 1.5;
}
.my-bubble {
    border-bottom-right-radius: 2px !important;
}
.other-bubble {
    border-bottom-left-radius: 2px !important;
}

.chat-input-area textarea {
    font-size: 0.95rem;
}
.z-index-10 { z-index: 10; }

.animate-fade-in {
    animation: fadeIn 0.3s ease-out;
}
@keyframes fadeIn {
    from { opacity: 0; transform: translateY(5px); }
    to { opacity: 1; transform: translateY(0); }
}
</style>
