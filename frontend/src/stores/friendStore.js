import { defineStore } from 'pinia'
import { ref } from 'vue'
import { apiClient } from '@/api'

export const useFriendStore = defineStore('friend', () => {
  const friends = ref([])
  const requests = ref([])          // 受信したリクエスト
  const outgoingRequests = ref([])  // 送信したリクエスト（申請中）
  const searchResults = ref([])
  const loading = ref(false)

  // 承認済みフレンド一覧の取得
  const fetchFriends = async () => {
    loading.value = true
    try {
      friends.value = await apiClient.getFriends()
    } catch (e) {
      console.error("Fetch friends error:", e)
    } finally {
      loading.value = false
    }
  }

  // 自分宛の未承認リクエスト一覧の取得
  const fetchRequests = async () => {
    loading.value = true
    try {
      requests.value = await apiClient.getFriendRequests()
    } catch (e) {
      console.error("Fetch friend requests error:", e)
    } finally {
      loading.value = false
    }
  }

  // 自分が送信して未承認のリクエスト一覧の取得
  const fetchOutgoingRequests = async () => {
    loading.value = true
    try {
      // apiClient.getOutgoingRequests() が未実装の場合はフォールバックする
      if (apiClient.getOutgoingRequests) {
         outgoingRequests.value = await apiClient.getOutgoingRequests()
      } else {
         const res = await fetch('/api/friends/requests/outgoing', {
            headers: { 'Authorization': `Bearer ${localStorage.getItem('task_manager_token')}` }
         })
         if (res.ok) {
            outgoingRequests.value = await res.json()
         }
      }
    } catch (e) {
      console.error("Fetch outgoing requests error:", e)
    } finally {
      loading.value = false
    }
  }

  // ユーザー検索
  const searchUsers = async (query) => {
    if (!query) return
    loading.value = true
    try {
      searchResults.value = await apiClient.searchUsers(query)
    } catch (e) {
      console.error("Search users error:", e)
    } finally {
      loading.value = false
    }
  }

  // フレンド申請送信
  const sendRequest = async (targetId) => {
    try {
      await apiClient.sendFriendRequest(targetId)
      // 検索結果のステータスを更新して、UIに即座に反映させる
      const target = searchResults.value.find(u => u.user_id === targetId)
      if (target) {
        target.friend_status = 'sent'
      }
      // 送信済みリストを再取得
      await fetchOutgoingRequests()
    } catch (e) {
      console.error("Send request error:", e)
      throw e
    }
  }

  // フレンド申請承認
  const acceptRequest = async (requesterId) => {
    try {
      await apiClient.acceptFriendRequest(requesterId)
      // リクエスト一覧から削除し、フレンド一覧を再取得
      requests.value = requests.value.filter(r => r.user_id !== requesterId)
      await fetchFriends()
    } catch (e) {
      console.error("Accept request error:", e)
      throw e
    }
  }

  return {
    friends,
    requests,
    outgoingRequests,
    searchResults,
    loading,
    fetchFriends,
    fetchRequests,
    fetchOutgoingRequests,
    searchUsers,
    sendRequest,
    acceptRequest
  }
})
