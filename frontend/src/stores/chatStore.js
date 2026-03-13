import { defineStore } from 'pinia'
import { ref } from 'vue'
import { apiClient } from '@/api' // apiClientをインポートするように修正

export const useChatStore = defineStore('chat', () => {
  // --- State ---
  const channels = ref([])
  const activeChannelId = ref(null)
  const messages = ref([])
  const loading = ref(false)
  
  // ポーリング制御用
  let pollingInterval = null
  const isPolling = ref(false)

  // --- Actions ---

  /** 参加中のチャンネル一覧を取得 */
  const fetchChannels = async () => {
    try {
        const data = await apiClient.fetchChannels ? apiClient.fetchChannels() : fetch('/api/chat/list', { 
            headers: { 
                'Authorization': `Bearer ${localStorage.getItem('task_manager_token')}` 
            }
        }).then(r => r.json())
        
        // apiClient実装済みと仮定してapiClientを利用する形が理想ですが、
        // 既存コードとの互換性のため直接fetchフォールバックも考慮しつつ、
        // 今回はapiClient.index.jsに追加したメソッドを利用する前提で実装します。
        // ※backend/chat.pyの修正に合わせてエンドポイントを利用
    } catch (e) {
        console.error("Fetch channels error:", e)
    }
  }
  
  // APIクライアント経由での実装に統一
  const loadChannels = async () => {
      try {
          // api/index.js に fetchChatChannels が未実装の場合は直接 fetch
          const res = await fetch('/api/chat/list', {
              headers: {
                  'Authorization': `Bearer ${localStorage.getItem('task_manager_token')}`
              }
          })
          if (res.ok) {
              channels.value = await res.json()
          }
      } catch (e) {
          console.error("Load channels error", e)
      }
  }

  /** DMチャンネルを作成または既存取得して移動 */
  const startDirectMessage = async (targetId) => {
    try {
        const res = await fetch('/api/chat/create/dm', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${localStorage.getItem('task_manager_token')}`
            },
            body: JSON.stringify({ target_id: targetId })
        })
        if (res.ok) {
            const data = await res.json()
            await loadChannels()
            await setActiveChannel(data.channel_id)
            return data.channel_id
        }
    } catch (e) {
        console.error("Start DM error:", e)
    }
    return null
  }

  /** グループチャンネルを作成 */
  const createGroupChannel = async (name, memberIds) => {
    try {
        const res = await fetch('/api/chat/create/group', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${localStorage.getItem('task_manager_token')}`
            },
            body: JSON.stringify({ name, members: memberIds })
        })
        if (res.ok) {
            const data = await res.json()
            await loadChannels()
            await setActiveChannel(data.channel_id)
            return true
        }
    } catch (e) {
        console.error("Create group error:", e)
        throw e
    }
    return false
  }

  /** アクティブなチャンネルを設定し、メッセージを読み込む */
  const setActiveChannel = async (channelId) => {
    // 同じチャンネルならリロードしない（ただし未読がある場合は更新してもよいが今回はスキップ）
    if (activeChannelId.value === channelId) return
    
    activeChannelId.value = channelId
    messages.value = [] // 切り替え時に一旦クリア
    
    // 既読にする
    markAsRead(channelId)
    
    // 初回ロード
    await fetchMessages()
    
    // ポーリング開始（もし停止していたら）
    if (!isPolling.value) startPolling()
  }

  /** メッセージ取得 (差分更新対応) */
  const fetchMessages = async () => {
    if (!activeChannelId.value) return

    // 最新のメッセージIDを取得して、それ以降を取得する
    const lastId = messages.value.length > 0 ? messages.value[messages.value.length - 1].id : null
    
    const params = new URLSearchParams({ channel_id: activeChannelId.value })
    if (lastId) params.append('after_id', lastId)

    try {
        const res = await fetch(`/api/chat/messages?${params}`, {
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('task_manager_token')}`
            }
        })
        if (res.ok) {
            const newMessages = await res.json()
            if (newMessages.length > 0) {
                // 重複排除して追加 (念のため)
                const existingIds = new Set(messages.value.map(m => m.id))
                const uniqueNew = newMessages.filter(m => !existingIds.has(m.id))
                messages.value = [...messages.value, ...uniqueNew]
                
                // 新着があれば既読更新
                markAsRead(activeChannelId.value)
            }
        }
    } catch (e) {
        console.error("Fetch messages error:", e)
    }
  }

  /** メッセージ送信 */
  const sendMessage = async (content) => {
    if (!activeChannelId.value || !content.trim()) return

    try {
        const res = await fetch('/api/chat/send', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${localStorage.getItem('task_manager_token')}`
            },
            body: JSON.stringify({
                channel_id: activeChannelId.value,
                content: content
            })
        })
        if (res.ok) {
            await fetchMessages() // 即座に反映
            await loadChannels() // リスト側の並び順やプレビューも更新
        }
    } catch (e) {
        console.error("Send message error:", e)
    }
  }

  /** 既読APIを叩く */
  const markAsRead = async (channelId) => {
    try {
        await fetch('/api/chat/read', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${localStorage.getItem('task_manager_token')}`
            },
            body: JSON.stringify({ channel_id: channelId })
        })
        const ch = channels.value.find(c => c.id === channelId)
        if (ch) ch.unread_count = 0
    } catch (e) {}
  }

  // 【追加】チャット用ユーザー検索
  const searchUsers = async (query) => {
      try {
          // apiClientに追加したメソッドを使用
          return await apiClient.searchChatUsers(query)
      } catch (e) {
          console.error("Search chat users error:", e)
          return []
      }
  }

  // --- Polling Control ---
  const startPolling = () => {
    stopPolling()
    isPolling.value = true
    // 3秒ごとに新着チェック
    pollingInterval = setInterval(async () => {
        if (activeChannelId.value) {
            await fetchMessages()
        }
        // チャンネルリスト更新（新着バッジ用）
        // 頻度を下げても良いが、DM着信に気づくためにここでも実施
        await loadChannels()
    }, 3000)
  }

  const stopPolling = () => {
    if (pollingInterval) {
        clearInterval(pollingInterval)
        pollingInterval = null
    }
    isPolling.value = false
  }

  return {
    channels,
    activeChannelId,
    messages,
    loading,
    fetchChannels: loadChannels, // エイリアス
    startDirectMessage,
    createGroupChannel,
    setActiveChannel,
    sendMessage,
    stopPolling,
    startPolling,
    searchUsers // 追加
  }
})
