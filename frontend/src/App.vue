<template>
  <div class="app-wrapper">
    <nav id="sidebar" v-if="authStore.user">
      <div class="sidebar-header">
        <i class="bi bi-kanban"></i> Task Manager
      </div>
      
      <div class="sidebar-nav flex-grow-1">
        <div class="px-3 py-2 mb-3 text-light small border-bottom border-secondary">
            <div class="fw-bold">{{ authStore.user.display_name }}</div>
            <div class="text-muted">{{ authStore.user.user_id }}</div>
        </div>
        
        <RouterLink v-if="userSettings.visibleViews.project" to="/project" class="nav-link" active-class="active"><i class="bi bi-columns-gap"></i> プロジェクトボード</RouterLink>
        <RouterLink v-if="userSettings.visibleViews.kpi" to="/kpi" class="nav-link" active-class="active"><i class="bi bi-graph-up"></i> KPI</RouterLink>
        <RouterLink v-if="userSettings.visibleViews.calendar" to="/calendar" class="nav-link" active-class="active"><i class="bi bi-calendar3"></i> カレンダー</RouterLink>
        <RouterLink v-if="userSettings.visibleViews.expenditure" to="/expenditure" class="nav-link" active-class="active"><i class="bi bi-cash-coin"></i> 支出管理台帳</RouterLink>
        <RouterLink v-if="userSettings.visibleViews.tools" to="/tools" class="nav-link" active-class="active"><i class="bi bi-tools"></i> ツール集</RouterLink>
        
        <RouterLink to="/friends" class="nav-link" active-class="active"><i class="bi bi-people-fill"></i> コミュニティ</RouterLink>
        <RouterLink to="/chat" class="nav-link" active-class="active"><i class="bi bi-chat-dots-fill"></i> チャット</RouterLink>

        <RouterLink v-if="authStore.user.is_admin && userSettings.visibleViews.admin" to="/admin/users" class="nav-link text-warning" active-class="active"><i class="bi bi-person-lines-fill"></i> ユーザー管理</RouterLink>
      </div>

      <div class="sidebar-footer">
        <div class="d-flex justify-content-between align-items-center mb-3">
            <button class="btn btn-sm btn-link text-secondary text-decoration-none p-0 d-flex align-items-center gap-1" @click="openSettings">
                <i class="bi bi-gear-fill fs-5"></i> 設定
            </button>
            
            <div class="d-flex align-items-center">
                <EncyclopediaLauncher />
                <AssistantLauncher />
            </div>
        </div>

        <div class="form-check form-switch mb-2">
          <input class="form-check-input" type="checkbox" role="switch" id="theme-toggle" v-model="isDarkMode" @change="toggleThemeFromSwitch">
          <label class="form-check-label" for="theme-toggle">Dark Mode</label>
        </div>
        <button class="btn btn-outline-secondary w-100 btn-sm" @click="handleLogout">
            <i class="bi bi-box-arrow-left"></i> ログアウト
        </button>
      </div>
    </nav>

    <main id="main-content">
      <RouterView v-slot="{ Component }">
        <KeepAlive :exclude="['login', 'admin-users', 'chat']">
          <component :is="Component" />
        </KeepAlive>
      </RouterView>
    </main>

    <TaskModal v-if="authStore.user" />
    <SettingsModal ref="settingsModal" :current-settings="userSettings" :is-dark-mode="isDarkMode" :is-admin="authStore.user?.is_admin" @save="handleSaveSettings" />
    <AssistantWindow v-if="authStore.user" />
    <EncyclopediaWindow />
    
    <OnboardingModal 
        :is-visible="taskStore.isTutorialOpen" 
        @close="taskStore.closeTutorial" 
    />

    <div id="laser-pointer" :style="{ transform: `translate(${pointerX}px, ${pointerY}px)` }"></div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch } from 'vue'
import { RouterLink, RouterView, useRouter } from 'vue-router'
import { useTaskStore } from '@/stores/taskStore'
import { useAuthStore } from '@/stores/authStore'
import { useAssistantStore } from '@/stores/assistantStore'
import { useGroupStore } from '@/stores/groupStore'

import TaskModal from '@/components/Common/TaskModal.vue'
import SettingsModal from '@/components/Common/SettingsModal.vue'
import AssistantLauncher from '@/components/Assistant/AssistantLauncher.vue'
import AssistantWindow from '@/components/Assistant/AssistantWindow.vue'
import EncyclopediaLauncher from '@/components/Assistant/EncyclopediaLauncher.vue'
import EncyclopediaWindow from '@/components/Assistant/EncyclopediaWindow.vue'
import OnboardingModal from '@/components/Common/OnboardingModal.vue'

const taskStore = useTaskStore()
const authStore = useAuthStore()
const assistStore = useAssistantStore()
const groupStore = useGroupStore()
const router = useRouter()

const isDarkMode = ref(false)
const settingsModal = ref(null)

const defaultSettings = { visibleViews: { project: true, kpi: true, calendar: true, expenditure: true, tools: true, admin: true }, language: 'ja', theme: 'light' }
const userSettings = ref(JSON.parse(JSON.stringify(defaultSettings)))

const applyTheme = (isDark) => {
  if (isDark) document.body.classList.add('dark-mode')
  else document.body.classList.remove('dark-mode')
}
const toggleThemeFromSwitch = () => {
  userSettings.value.theme = isDarkMode.value ? 'dark' : 'light'
  saveSettingsToStorage()
  applyTheme(isDarkMode.value)
}
const openSettings = () => { settingsModal.value.show() }
const handleSaveSettings = (newSettings) => {
    userSettings.value = newSettings
    isDarkMode.value = newSettings.theme === 'dark'
    applyTheme(isDarkMode.value)
    saveSettingsToStorage()
}
const saveSettingsToStorage = () => {
    if (authStore.user) {
        const key = `task_manager_settings_${authStore.user.user_id}`
        localStorage.setItem(key, JSON.stringify(userSettings.value))
    }
}
const loadSettings = () => {
    if (authStore.user) {
        const key = `task_manager_settings_${authStore.user.user_id}`
        const saved = localStorage.getItem(key)
        if (saved) {
            try {
                const parsed = JSON.parse(saved)
                userSettings.value = { ...defaultSettings, ...parsed, visibleViews: { ...defaultSettings.visibleViews, ...(parsed.visibleViews || {}) } }
            } catch (e) { console.error("Settings load error", e) }
        } else {
            userSettings.value = JSON.parse(JSON.stringify(defaultSettings))
        }
        isDarkMode.value = userSettings.value.theme === 'dark'
        applyTheme(isDarkMode.value)
    }
}

const handleLogout = () => {
    authStore.logout()
    router.push('/login')
}
const pointerX = ref(-100)
const pointerY = ref(-100)
const updatePointer = (e) => { pointerX.value = e.clientX; pointerY.value = e.clientY }

watch(() => authStore.user, async (newUser) => {
    if (newUser) {
        loadSettings()
        await groupStore.fetchMyGroups() // アプリ起動時に取得しておく（TaskModal等で使うため）
        taskStore.fetchData()
        assistStore.initialize()
    }
})

onMounted(async () => {
  if (authStore.user) {
      loadSettings()
      await groupStore.fetchMyGroups() // アプリ起動時に取得しておく
      await taskStore.fetchData()
      assistStore.initialize()
  }
  window.addEventListener('mousemove', updatePointer)
})

onUnmounted(() => { window.removeEventListener('mousemove', updatePointer) })
</script>
