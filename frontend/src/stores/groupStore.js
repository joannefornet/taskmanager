import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { apiClient } from '@/api'

export const useGroupStore = defineStore('group', () => {
  // --- State ---
  const myGroups = ref([])
  const searchResults = ref([])
  const currentGroup = ref(null)      // 詳細表示中のグループ情報
  const currentMembers = ref([])      // 詳細表示中のグループメンバー
  const currentRequests = ref([])     // 詳細表示中のグループへの入会申請
  
  const loading = ref(false)

  // --- Getters ---
  const myBase = computed(() => {
      return myGroups.value.find(g => g.group_type === 'base') || null
  })
  
  const myTents = computed(() => {
      return myGroups.value.filter(g => g.group_type === 'tent')
  })

  // --- Actions ---
  const fetchMyGroups = async () => {
      loading.value = true
      try {
          myGroups.value = await apiClient.getMyGroups()
      } catch (e) {
          console.error("Fetch my groups error:", e)
      } finally {
          loading.value = false
      }
  }

  const createGroup = async (formData) => {
      loading.value = true
      try {
          await apiClient.createGroup(formData)
          await fetchMyGroups()
      } catch (e) {
          console.error("Create group error:", e)
          throw e
      } finally {
          loading.value = false
      }
  }

  const updateGroup = async (groupId, formData) => {
      loading.value = true
      try {
          await apiClient.updateGroup(groupId, formData)
          await fetchMyGroups()
          // 開いているグループがあれば再取得
          if (currentGroup.value && currentGroup.value.id === groupId) {
              await fetchGroupDetails(groupId)
          }
      } catch (e) {
          console.error("Update group error:", e)
          throw e
      } finally {
          loading.value = false
      }
  }

  const deleteGroup = async (groupId) => {
      loading.value = true
      try {
          await apiClient.deleteGroup(groupId)
          await fetchMyGroups()
          currentGroup.value = null
      } catch (e) {
          console.error("Delete group error:", e)
          throw e
      } finally {
          loading.value = false
      }
  }

  const searchGroups = async (query, type = '') => {
      loading.value = true
      try {
          searchResults.value = await apiClient.searchGroups(query, type)
      } catch (e) {
          console.error("Search groups error:", e)
      } finally {
          loading.value = false
      }
  }

  const fetchGroupDetails = async (groupId) => {
      loading.value = true
      try {
          currentGroup.value = await apiClient.getGroup(groupId)
      } catch (e) {
          console.error("Fetch group details error:", e)
      } finally {
          loading.value = false
      }
  }

  const fetchMembers = async (groupId) => {
      try {
          currentMembers.value = await apiClient.getGroupMembers(groupId)
      } catch (e) {
          console.error("Fetch group members error:", e)
      }
  }

  const joinTent = async (groupId) => {
      loading.value = true
      try {
          await apiClient.joinTent(groupId)
          await fetchMyGroups()
      } catch (e) {
          console.error("Join tent error:", e)
          throw e
      } finally {
          loading.value = false
      }
  }

  const requestJoinBase = async (groupId) => {
      loading.value = true
      try {
          await apiClient.requestJoinBase(groupId)
      } catch (e) {
          console.error("Request join base error:", e)
          throw e
      } finally {
          loading.value = false
      }
  }

  const removeMember = async (groupId, targetUserId) => {
      try {
          await apiClient.removeMember(groupId, targetUserId)
          await fetchMembers(groupId)
          await fetchMyGroups() // 自分が退会した場合の更新
      } catch (e) {
          console.error("Remove member error:", e)
          throw e
      }
  }

  const updateMemberRole = async (groupId, targetUserId, roleLevel, customTitle) => {
      try {
          await apiClient.updateMemberRole(groupId, targetUserId, roleLevel, customTitle)
          await fetchMembers(groupId)
      } catch (e) {
          console.error("Update member role error:", e)
          throw e
      }
  }

  const fetchRequests = async (groupId) => {
      try {
          currentRequests.value = await apiClient.getGroupRequests(groupId)
      } catch (e) {
          console.error("Fetch group requests error:", e)
      }
  }

  const handleRequest = async (groupId, requestId, action) => {
      try {
          await apiClient.handleGroupRequest(groupId, requestId, action)
          await fetchRequests(groupId)
          await fetchMembers(groupId) // 承認した場合はメンバーリストも更新
      } catch (e) {
          console.error("Handle group request error:", e)
          throw e
      }
  }

  return {
      myGroups,
      searchResults,
      currentGroup,
      currentMembers,
      currentRequests,
      loading,
      myBase,
      myTents,
      fetchMyGroups,
      createGroup,
      updateGroup,
      deleteGroup,
      searchGroups,
      fetchGroupDetails,
      fetchMembers,
      joinTent,
      requestJoinBase,
      removeMember,
      updateMemberRole,
      fetchRequests,
      handleRequest
  }
})
