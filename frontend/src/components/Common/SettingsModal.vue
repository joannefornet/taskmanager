<template>
  <div class="modal fade" id="settingsModal" tabindex="-1" aria-hidden="true" ref="modalRef">
    <div class="modal-dialog modal-lg modal-dialog-scrollable">
      <div class="modal-content" :class="{'bg-dark text-white': isDarkMode}">
        <div class="modal-header border-bottom-0 pb-0">
          <h5 class="modal-title">設定</h5>
          <button type="button" class="btn-close" :class="{'btn-close-white': isDarkMode}" data-bs-dismiss="modal" aria-label="Close"></button>
        </div>
        
        <div class="modal-body pt-0">
          <ul class="nav nav-tabs mb-3 border-bottom-0 mt-2">
            <li class="nav-item">
              <button class="nav-link" :class="{ active: activeTab === 'general' }" @click="activeTab = 'general'">
                <i class="bi bi-sliders me-1"></i>一般
              </button>
            </li>
            <li class="nav-item">
              <button class="nav-link" :class="{ active: activeTab === 'profile' }" @click="activeTab = 'profile'">
                <i class="bi bi-person-circle me-1"></i>プロフィール
              </button>
            </li>
            <li class="nav-item">
              <button class="nav-link" :class="{ active: activeTab === 'security' }" @click="activeTab = 'security'">
                <i class="bi bi-shield-lock-fill me-1"></i>セキュリティ
              </button>
            </li>
          </ul>

          <div class="tab-content">
            <div v-show="activeTab === 'general'">
                <div class="mb-3">
                    <label class="form-label fw-bold">表示メニュー</label>
                    <div class="form-check">
                        <input class="form-check-input" type="checkbox" v-model="localSettings.visibleViews.project" id="checkProject">
                        <label class="form-check-label" for="checkProject">プロジェクトボード</label>
                    </div>
                    <div class="form-check">
                        <input class="form-check-input" type="checkbox" v-model="localSettings.visibleViews.kpi" id="checkKpi">
                        <label class="form-check-label" for="checkKpi">KPI分析</label>
                    </div>
                    <div class="form-check">
                        <input class="form-check-input" type="checkbox" v-model="localSettings.visibleViews.calendar" id="checkCalendar">
                        <label class="form-check-label" for="checkCalendar">カレンダー</label>
                    </div>
                    <div class="form-check">
                        <input class="form-check-input" type="checkbox" v-model="localSettings.visibleViews.expenditure" id="checkExpenditure">
                        <label class="form-check-label" for="checkExpenditure">支出管理台帳</label>
                    </div>
                    <div class="form-check">
                        <input class="form-check-input" type="checkbox" v-model="localSettings.visibleViews.tools" id="checkTools">
                        <label class="form-check-label" for="checkTools">ツール集</label>
                    </div>
                    <div class="form-check" v-if="isAdmin">
                        <input class="form-check-input" type="checkbox" v-model="localSettings.visibleViews.admin" id="checkAdmin">
                        <label class="form-check-label" for="checkAdmin">ユーザー管理 (Admin)</label>
                    </div>
                </div>

                <hr>

                <div class="mb-3">
                    <label class="form-label fw-bold">外観</label>
                    <select class="form-select mb-2" v-model="localSettings.theme">
                        <option value="light">ライトモード</option>
                        <option value="dark">ダークモード</option>
                    </select>
                </div>

                <hr>

                <div class="mb-3">
                    <label class="form-label fw-bold"><i class="bi bi-robot me-1"></i>アシスタント設定</label>
                    <div class="mb-2">
                        <label class="form-label small">キャラクター</label>
                        <select class="form-select form-select-sm" v-model="selectedCharId">
                            <option 
                                v-for="char in unlockedCharacters" 
                                :key="char.id" 
                                :value="char.id"
                            >
                                {{ char.name }}
                            </option>
                        </select>
                    </div>
                    <div class="mb-2">
                        <label class="form-label small">背景</label>
                        <select class="form-select form-select-sm" v-model="selectedBgId">
                            <option value="room">自室 (Room)</option>
                            <option value="office">オフィス (Office)</option>
                        </select>
                    </div>
                </div>
            </div>

            <div v-show="activeTab === 'profile'">
                <div class="d-flex gap-4 align-items-start">
                    <div class="d-flex flex-column align-items-center">
                        <div class="mb-3 position-relative">
                            <UserIcon :user="previewUser" :size="100" :preview-image="previewIconUrl" class="shadow-sm" />
                            <button class="btn btn-sm btn-light border position-absolute bottom-0 end-0 rounded-circle p-1 shadow-sm"
                                    @click="$refs.fileInput.click()" title="画像を変更">
                                <i class="bi bi-camera-fill"></i>
                            </button>
                        </div>
                        <input type="file" ref="fileInput" class="d-none" accept="image/*" @change="onFileChange">
                        
                        <div v-if="cropperImgSrc" class="mt-2 w-100">
                            <div class="cropper-wrapper border rounded overflow-hidden mb-2">
                                <Cropper
                                    ref="cropperRef"
                                    class="cropper"
                                    :src="cropperImgSrc"
                                    :stencil-component="CircleStencil"
                                    :stencil-props="{
                                        aspectRatio: 1/1
                                    }"
                                />
                            </div>
                            <div class="d-flex gap-2 justify-content-center">
                                <button class="btn btn-sm btn-outline-secondary" @click="cancelCrop">キャンセル</button>
                                <button class="btn btn-sm btn-success" @click="applyCrop">適用</button>
                            </div>
                        </div>
                        <div v-else-if="pendingIconBlob" class="mt-1 text-success small">
                            <i class="bi bi-check-circle-fill"></i> 画像が選択されました
                            <span v-if="originalFile && originalFile.type === 'image/gif'" class="d-block x-small text-muted">
                                (GIFアニメーションとして保存されます)
                            </span>
                        </div>
                    </div>

                    <div class="flex-grow-1">
                        <div class="mb-3">
                            <label class="form-label small fw-bold">ユーザーID</label>
                            <input type="text" class="form-control form-control-sm" :value="profileForm.user_id" disabled>
                            <div class="form-text x-small">ユーザーIDは変更できません</div>
                        </div>
                        
                        <div class="mb-3">
                            <label class="form-label small fw-bold">表示名 <span class="text-danger">*</span></label>
                            <input type="text" class="form-control" v-model="profileForm.display_name" required>
                        </div>

                        <div class="mb-3">
                            <label class="form-label small fw-bold">公開設定</label>
                            <select class="form-select form-select-sm" v-model="profileForm.visibility">
                                <option value="public">Public (全員)</option>
                                <option value="internal">Internal (上位・同格のみ)</option>
                                <option value="private">Private (非公開)</option>
                            </select>
                            <div class="form-text x-small">デフォルトの公開設定です。タスク個別に設定することも可能です。</div>
                        </div>

                        <div class="mb-3">
                            <label class="form-label small fw-bold">Bio (自己紹介)</label>
                            <textarea class="form-control" rows="3" 
                                      v-model="profileForm.bio" 
                                      maxlength="240"
                                      placeholder="自己紹介を入力 (最大240文字)"></textarea>
                            <div class="text-end x-small text-muted">
                                {{ profileForm.bio.length }} / 240
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <div v-show="activeTab === 'security'">
                <div class="alert alert-warning small mb-3">
                    <i class="bi bi-exclamation-triangle-fill me-1"></i>パスワードを変更します。次回ログイン時から新しいパスワードが必要になります。
                </div>
                
                <div class="mb-3">
                    <label class="form-label small fw-bold">現在のパスワード</label>
                    <input type="password" class="form-control" v-model="passwordForm.current" placeholder="現在のパスワードを入力">
                </div>
                
                <div class="mb-3">
                    <label class="form-label small fw-bold">新しいパスワード</label>
                    <input type="password" class="form-control" v-model="passwordForm.new" placeholder="新しいパスワード">
                </div>
                
                <div class="mb-3">
                    <label class="form-label small fw-bold">新しいパスワード (確認)</label>
                    <input type="password" class="form-control" v-model="passwordForm.confirm" placeholder="新しいパスワードを再入力">
                    <div v-if="passwordForm.new && passwordForm.confirm && passwordForm.new !== passwordForm.confirm" class="text-danger x-small mt-1">
                        パスワードが一致しません
                    </div>
                </div>
                
                <div class="text-end">
                    <button class="btn btn-outline-primary" @click="handlePasswordChange" 
                            :disabled="!isPasswordFormValid || isSaving">
                        <span v-if="isSaving" class="spinner-border spinner-border-sm me-1"></span>
                        パスワードを更新
                    </button>
                </div>
            </div>

          </div>

        </div>
        <div class="modal-footer border-top-0">
          <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">キャンセル</button>
          <button type="button" class="btn btn-primary" @click="save" :disabled="isSaving" v-if="activeTab !== 'security'">
            <span v-if="isSaving" class="spinner-border spinner-border-sm me-1"></span>
            保存
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { Modal } from 'bootstrap'
import { useAssistantStore } from '@/stores/assistantStore'
import { useAuthStore } from '@/stores/authStore'
import { apiClient } from '@/api'
import UserIcon from '@/components/Common/UserIcon.vue'
import { Cropper, CircleStencil } from 'vue-advanced-cropper'
import 'vue-advanced-cropper/dist/style.css'

const props = defineProps(['currentSettings', 'isDarkMode', 'isAdmin'])
const emit = defineEmits(['save'])
const store = useAssistantStore()
const authStore = useAuthStore()

const modalRef = ref(null)
let modalInstance = null
const activeTab = ref('general')
const isSaving = ref(false)

// --- General Settings State ---
const localSettings = ref({ visibleViews: {} })
const selectedCharId = ref('chara01')
const selectedBgId = ref('room')
const unlockedCharacters = ref([])

// --- Profile Settings State ---
const profileForm = reactive({
    user_id: '',
    display_name: '',
    bio: '',
    visibility: 'public'
})
const fileInput = ref(null)
const cropperRef = ref(null)
const cropperImgSrc = ref(null)
const pendingIconBlob = ref(null) 
const previewIconUrl = ref(null) 
const originalFile = ref(null) 
const cropParams = ref(null) 

const previewUser = computed(() => {
    return {
        ...authStore.user,
        display_name: profileForm.display_name
        // icon_path は UserIcon 内で previewImage が優先されるため更新不要
    }
})

// --- Security Settings State ---
const passwordForm = reactive({
    current: '',
    new: '',
    confirm: ''
})

const isPasswordFormValid = computed(() => {
    return passwordForm.current && 
           passwordForm.new && 
           passwordForm.confirm && 
           passwordForm.new === passwordForm.confirm
})

// --- Methods ---

const show = () => {
    activeTab.value = 'general'
    
    localSettings.value = JSON.parse(JSON.stringify(props.currentSettings))
    
    store.fetchEncyclopedia().then(() => {
        unlockedCharacters.value = store.encyclopediaData.characters.filter(c => c.is_unlocked)
        selectedCharId.value = store.currentCharacterId
        selectedBgId.value = store.backgroundImage
    })

    if (authStore.user) {
        profileForm.user_id = authStore.user.user_id
        profileForm.display_name = authStore.user.display_name
        profileForm.bio = authStore.user.bio || ''
        profileForm.visibility = authStore.user.visibility || 'public'
    }
    
    resetCropState()
    
    passwordForm.current = ''
    passwordForm.new = ''
    passwordForm.confirm = ''
    
    if (modalInstance) modalInstance.show()
}

const hide = () => {
    if (modalInstance) modalInstance.hide()
}

const resetCropState = () => {
    if (cropperImgSrc.value) URL.revokeObjectURL(cropperImgSrc.value)
    if (previewIconUrl.value) URL.revokeObjectURL(previewIconUrl.value)
    cropperImgSrc.value = null
    previewIconUrl.value = null
    pendingIconBlob.value = null
    originalFile.value = null
    cropParams.value = null
    if (fileInput.value) fileInput.value.value = ''
}

const onFileChange = (e) => {
    const file = e.target.files[0]
    if (file) {
        originalFile.value = file
        if (cropperImgSrc.value) {
            URL.revokeObjectURL(cropperImgSrc.value)
        }
        
        pendingIconBlob.value = null
        if (previewIconUrl.value) URL.revokeObjectURL(previewIconUrl.value)
        previewIconUrl.value = null
        cropParams.value = null
        
        cropperImgSrc.value = URL.createObjectURL(file)
    }
    e.target.value = ''
}

const applyCrop = () => {
    const { canvas, coordinates } = cropperRef.value.getResult()
    if (canvas) {
        const resizedCanvas = document.createElement('canvas')
        resizedCanvas.width = 240
        resizedCanvas.height = 240
        const ctx = resizedCanvas.getContext('2d')
        
        ctx.imageSmoothingEnabled = true
        ctx.imageSmoothingQuality = 'high'
        ctx.drawImage(canvas, 0, 0, 240, 240)

        resizedCanvas.toBlob((blob) => {
            if (previewIconUrl.value) URL.revokeObjectURL(previewIconUrl.value)
            
            pendingIconBlob.value = blob
            previewIconUrl.value = URL.createObjectURL(blob)
            
            if (originalFile.value && originalFile.value.type === 'image/gif') {
                cropParams.value = coordinates
            } else {
                cropParams.value = null
            }
            
            cropperImgSrc.value = null 
        }, 'image/png', 0.9)
    }
}

const cancelCrop = () => {
    cropperImgSrc.value = null
}

const handlePasswordChange = async () => {
    if (!isPasswordFormValid.value) return
    isSaving.value = true
    try {
        const res = await apiClient.changePassword(passwordForm.current, passwordForm.new)
        if (res.status === 'success') {
            alert('パスワードを変更しました')
            passwordForm.current = ''
            passwordForm.new = ''
            passwordForm.confirm = ''
        }
    } catch (e) {
        alert('パスワード変更エラー: ' + e.message)
    } finally {
        isSaving.value = false
    }
}

const save = async () => {
    isSaving.value = true
    try {
        emit('save', localSettings.value)
        await store.saveAssistantSettings(selectedCharId.value, selectedBgId.value)

        if (activeTab.value === 'profile' || pendingIconBlob.value || profileForm.display_name !== authStore.user.display_name) {
            const formData = new FormData()
            formData.append('display_name', profileForm.display_name)
            formData.append('bio', profileForm.bio)
            // Tierは送らない
            formData.append('visibility', profileForm.visibility)
            
            if (pendingIconBlob.value) {
                if (originalFile.value && originalFile.value.type === 'image/gif' && cropParams.value) {
                    formData.append('icon', originalFile.value, 'icon.gif')
                    formData.append('crop_x', Math.round(cropParams.value.left))
                    formData.append('crop_y', Math.round(cropParams.value.top))
                    formData.append('crop_w', Math.round(cropParams.value.width))
                    formData.append('crop_h', Math.round(cropParams.value.height))
                } else {
                    formData.append('icon', pendingIconBlob.value, 'icon.png')
                }
            }
            
            await authStore.updateProfile(formData)
        }

        hide()
    } catch (e) {
        alert('保存中にエラーが発生しました: ' + e.message)
    } finally {
        isSaving.value = false
    }
}

onMounted(() => {
    modalInstance = new Modal(modalRef.value)
})

defineExpose({ show, hide })
</script>

<style scoped>
.nav-tabs .nav-link {
    color: var(--text-muted);
    cursor: pointer;
}
.nav-tabs .nav-link.active {
    font-weight: bold;
    color: var(--text-main);
}

.cropper-wrapper {
    height: 500px;
    max-height: 60vh;
    background: #222;
}
.cropper {
    height: 100%;
    width: 100%;
}

.x-small { font-size: 0.75rem; }
</style>
