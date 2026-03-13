<template>
  <div class="d-flex align-items-center justify-content-center vh-100 bg-dark">
    <div class="card p-4 shadow" style="width: 350px;">
      <h3 class="text-center mb-4">Task Manager</h3>
      <form @submit.prevent="handleLogin">
        <div class="mb-3">
          <label class="form-label">ユーザーID</label>
          <input type="text" class="form-control" v-model="user_id" required placeholder="例: admin" autocomplete="username">
        </div>
        <div class="mb-3">
          <label class="form-label">パスワード</label>
          <input type="password" class="form-control" v-model="password" required autocomplete="current-password">
        </div>
        <div v-if="error" class="alert alert-danger py-2 small">{{ error }}</div>
        <button type="submit" class="btn btn-primary w-100">ログイン</button>
      </form>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/authStore'

const user_id = ref('')
const password = ref('')
const error = ref('')
const router = useRouter()
const authStore = useAuthStore()

const handleLogin = async () => {
  const success = await authStore.login(user_id.value, password.value)
  if (success) {
    router.push('/')
  } else {
    error.value = 'IDまたはパスワードが違います'
  }
}
</script>
