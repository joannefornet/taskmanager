import { defineStore } from 'pinia'
import { ref } from 'vue'
import { apiClient } from '@/api'

export const useAuthStore = defineStore('auth', () => {
  // ローカルストレージからユーザー情報とトークンを復元
  const savedUser = localStorage.getItem('task_manager_user')
  const savedToken = localStorage.getItem('task_manager_token')

  const user = ref(savedUser ? JSON.parse(savedUser) : null)
  const token = ref(savedToken || null)

  const login = async (user_id, password) => {
    try {
      const res = await fetch('/api/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id, password })
      })
      
      if (res.ok) {
        const data = await res.json()
        
        // ユーザー情報とトークンをStateにセット
        user.value = data.user
        token.value = data.token
        
        // ローカルストレージに保存
        localStorage.setItem('task_manager_user', JSON.stringify(data.user))
        localStorage.setItem('task_manager_token', data.token)
        return true
      }
    } catch (e) {
      console.error("Login error:", e)
    }
    return false
  }

  const logout = () => {
    user.value = null
    token.value = null
    localStorage.removeItem('task_manager_user')
    localStorage.removeItem('task_manager_token')
  }

  // プロフィール更新アクション
  const updateProfile = async (formData) => {
    try {
        const res = await apiClient.updateProfile(formData)
        if (res.status === 'success' && res.user) {
            // ストアのユーザー情報を更新
            // (is_adminなどの権限情報は上書きされないよう注意してマージ)
            user.value = { ...user.value, ...res.user }
            // ローカルストレージも更新
            localStorage.setItem('task_manager_user', JSON.stringify(user.value))
            return true
        }
    } catch (e) {
        console.error("Update profile error:", e)
        throw e
    }
    return false
  }

  // 最新のユーザー情報を再取得するアクション（初期化時などに使用）
  const fetchProfile = async () => {
      try {
          const res = await apiClient.getProfile()
          if (res) {
              user.value = { ...user.value, ...res }
              localStorage.setItem('task_manager_user', JSON.stringify(user.value))
          }
      } catch (e) {
          console.error("Fetch profile error:", e)
      }
  }

  return { user, token, login, logout, updateProfile, fetchProfile }
})
