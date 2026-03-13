<template>
  <div class="container py-4">
    <h2>ユーザー管理</h2>
    
    <div class="card mb-4 mt-3">
      <div class="card-header bg-secondary text-white">新規ユーザー登録</div>
      <div class="card-body">
        <form @submit.prevent="registerUser" class="row g-3 align-items-end">
          <div class="col-md-2">
            <label class="form-label small">ユーザーID</label>
            <input type="text" class="form-control" v-model="newUser.user_id" required placeholder="半角英数推奨">
          </div>
          <div class="col-md-2">
            <label class="form-label small">表示名</label>
            <input type="text" class="form-control" v-model="newUser.display_name" required placeholder="氏名など">
          </div>
          <div class="col-md-2">
            <label class="form-label small">所属 (Base)</label>
            <input type="text" class="form-control" v-model="newUser.base_name" placeholder="Base名を入力">
          </div>
          <div class="col-md-2">
            <label class="form-label small">パスワード</label>
            <input type="text" class="form-control" v-model="newUser.password" required>
          </div>
          <div class="col-md-2">
            <label class="form-label small">Tier</label>
            <select class="form-select" v-model.number="newUser.tier">
                <option :value="1">1 (Top)</option>
                <option :value="2">2</option>
                <option :value="3">3</option>
                <option :value="4">4 (Member)</option>
            </select>
          </div>
          <div class="col-md-2">
            <button type="submit" class="btn btn-success w-100">追加</button>
          </div>
        </form>
      </div>
    </div>

    <div class="card">
        <div class="card-header">登録済みユーザー一覧</div>
        <div class="card-body p-0">
            <table class="table table-striped mb-0 align-middle">
                <thead>
                    <tr>
                        <th>ユーザーID</th>
                        <th>表示名</th>
                        <th>所属 (Base)</th>
                        <th>Tier</th>
                        <th>公開設定</th>
                        <th width="150">操作</th>
                    </tr>
                </thead>
                <tbody>
                    <tr v-for="u in users" :key="u.user_id">
                        <td class="fw-bold">{{ u.user_id }}</td>
                        <td>
                            {{ u.display_name }}
                            <span v-if="u.user_id === 'admin'" class="badge bg-danger ms-2">Admin</span>
                        </td>
                        <td>
                            <span v-if="u.base_name" class="badge bg-warning text-dark"><i class="bi bi-building me-1"></i>{{ u.base_name }}</span>
                            <span v-else class="text-muted small">未所属</span>
                        </td>
                        <td><span class="badge bg-info text-dark">Tier {{ u.tier || 4 }}</span></td>
                        <td>
                            <span class="badge bg-secondary">{{ u.visibility || 'public' }}</span>
                        </td>
                        <td>
                            <div v-if="u.user_id !== 'admin'" class="btn-group btn-group-sm">
                                <button class="btn btn-outline-primary" @click="openEditModal(u)">編集</button>
                                <button class="btn btn-outline-danger" @click="handleDeleteUser(u.user_id)">削除</button>
                            </div>
                        </td>
                    </tr>
                </tbody>
            </table>
        </div>
    </div>

    <div class="modal fade" id="editUserModal" tabindex="-1" ref="editModalRef">
        <div class="modal-dialog">
            <div class="modal-content">
                <div class="modal-header">
                    <h5 class="modal-title">ユーザー編集: {{ editingUser.user_id }}</h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                </div>
                <div class="modal-body">
                    <div class="mb-3">
                        <label class="form-label">Tier (階層)</label>
                        <select class="form-select" v-model.number="editingUser.tier">
                            <option :value="1">1 (管理者層)</option>
                            <option :value="2">2</option>
                            <option :value="3">3</option>
                            <option :value="4">4 (一般メンバー)</option>
                        </select>
                        <div class="form-text small">数値が小さいほど権限が強いです。</div>
                    </div>
                    <div class="mb-3">
                        <label class="form-label">所属 (Base)</label>
                        <input type="text" class="form-control" v-model="editingUser.base_name" placeholder="Base名を入力">
                        <div class="form-text small text-primary">存在しないBase名を入力すると、自動的に新規作成されて所属します。空欄にするとBaseを脱退します。</div>
                    </div>
                    <div class="mb-3">
                        <label class="form-label">公開設定</label>
                        <select class="form-select" v-model="editingUser.visibility">
                            <option value="public">Public</option>
                            <option value="internal">Internal</option>
                            <option value="private">Private</option>
                        </select>
                    </div>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">キャンセル</button>
                    <button type="button" class="btn btn-primary" @click="updateUser">更新</button>
                </div>
            </div>
        </div>
    </div>

  </div>
</template>

<script setup>
import { ref, onMounted, reactive } from 'vue'
import { apiClient } from '@/api' 
import { Modal } from 'bootstrap'

const users = ref([])
const newUser = ref({ user_id: '', display_name: '', base_name: '', password: '', tier: 4 })

const editModalRef = ref(null)
let editModalInstance = null
const editingUser = reactive({ user_id: '', tier: 4, visibility: 'public', base_name: '' })

const fetchUsers = async () => {
    try {
        users.value = await apiClient.getUsers()
    } catch (e) {
        console.error(e)
    }
}

const registerUser = async () => {
    try {
        await apiClient.addUser(newUser.value)
        newUser.value = { user_id: '', display_name: '', base_name: '', password: '', tier: 4 }
        fetchUsers()
        alert("登録しました")
    } catch (e) {
        alert("登録失敗: " + e.message)
    }
}

const handleDeleteUser = async (id) => {
    if(!confirm("本当に削除しますか？")) return
    try {
        await apiClient.deleteUser(id)
        fetchUsers()
    } catch (e) {
        alert("削除失敗: " + e.message)
    }
}

const openEditModal = (u) => {
    Object.assign(editingUser, { 
        user_id: u.user_id, 
        tier: u.tier || 4, 
        visibility: u.visibility || 'public',
        base_name: u.base_name || ''
    })
    if(!editModalInstance) editModalInstance = new Modal(editModalRef.value)
    editModalInstance.show()
}

const updateUser = async () => {
    try {
        // API呼び出し (PUT /api/users/:id)
        await fetch(`/api/users/${editingUser.user_id}`, {
            method: 'PUT',
            headers: { 
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${localStorage.getItem('task_manager_token')}`
            },
            body: JSON.stringify({
                tier: editingUser.tier,
                visibility: editingUser.visibility,
                base_name: editingUser.base_name
            })
        })
        
        if(editModalInstance) editModalInstance.hide()
        fetchUsers()
        alert("更新しました")
    } catch (e) {
        alert("更新失敗: " + e.message)
    }
}

onMounted(fetchUsers)
</script>
