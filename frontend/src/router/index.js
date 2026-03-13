import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/authStore'

import ProjectView from '../views/ProjectView.vue'
import KpiView from '../views/KpiView.vue'
import CalendarView from '../views/CalendarView.vue'
import ExpenditureView from '../views/ExpenditureView.vue'
import ToolsView from '../views/ToolsView.vue'
import LoginView from '../views/LoginView.vue'
import AdminUserView from '../views/AdminUserView.vue'
import FriendView from '../views/FriendView.vue'
import ChatView from '../views/ChatView.vue' // 【追加】チャット画面のインポート

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/login', name: 'login', component: LoginView },
    { 
      path: '/', 
      redirect: '/project',
      meta: { requiresAuth: true }
    },
    { 
      path: '/project', 
      name: 'project', 
      component: ProjectView,
      meta: { requiresAuth: true }
    },
    { 
      path: '/kpi', 
      name: 'kpi', 
      component: KpiView,
      meta: { requiresAuth: true }
    },
    { 
      path: '/calendar', 
      name: 'calendar', 
      component: CalendarView,
      meta: { requiresAuth: true }
    },
    { 
      path: '/expenditure', 
      name: 'expenditure', 
      component: ExpenditureView,
      meta: { requiresAuth: true }
    },
    { 
      path: '/tools', 
      name: 'tools', 
      component: ToolsView,
      meta: { requiresAuth: true }
    },
    { 
      path: '/friends', 
      name: 'friends', 
      component: FriendView,
      meta: { requiresAuth: true }
    },
    { 
      path: '/chat', 
      name: 'chat', 
      component: ChatView,
      meta: { requiresAuth: true } // 【追加】チャット画面のルート定義
    },
    { 
      path: '/admin/users', 
      name: 'admin-users', 
      component: AdminUserView,
      meta: { requiresAuth: true, requiresAdmin: true }
    }
  ]
})

// ナビゲーションガード
router.beforeEach((to, from, next) => {
  const authStore = useAuthStore()
  
  if (to.meta.requiresAuth && !authStore.user) {
    next('/login')
  } 
  else if (to.meta.requiresAdmin && !authStore.user?.is_admin) {
    alert("管理者権限が必要です")
    next('/')
  }
  else {
    next()
  }
})

export default router
