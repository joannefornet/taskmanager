<template>
  <div v-if="store.isOpen" 
       class="assistant-window card shadow-lg"
       :class="{ 'minimized': store.isMinimized }"
       :style="{ top: position.y + 'px', left: position.x + 'px' }"
  >
    <div class="window-header" @mousedown="startDrag">
      <div class="window-title">
          <i class="bi bi-robot me-2"></i>AI Assistant
      </div>
      <div class="window-controls" @mousedown.stop>
        <button class="btn-ctrl" @click="store.minimizeWindow" title="最小化">
            <i class="bi bi-dash-lg"></i>
        </button>
        <button class="btn-ctrl" @click="resetPosition" title="位置リセット">
            <i class="bi bi-square"></i>
        </button>
        <button class="btn-ctrl btn-close-custom" @click="store.closeWindow" title="閉じる">
            <i class="bi bi-x-lg"></i>
        </button>
      </div>
    </div>

    <div v-show="!store.isMinimized" class="window-container">
        
        <div class="engine-wrapper">
            <VisualNovelEngine />
        </div>

        <div class="chat-input-bar border-top">
            <div class="input-group input-group-sm">
                <input 
                    type="text" 
                    class="form-control chat-input" 
                    placeholder="アシスタントに話しかける..." 
                    v-model="chatInput"
                    @keyup.enter="handleSend"
                    :disabled="store.isChatLoading"
                >
                <button 
                    class="btn btn-primary send-btn" 
                    @click="handleSend"
                    :disabled="!chatInput.trim() || store.isChatLoading"
                >
                    <span v-if="store.isChatLoading" class="spinner-border spinner-border-sm"></span>
                    <i v-else class="bi bi-send-fill"></i>
                </button>
            </div>
        </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useAssistantStore } from '@/stores/assistantStore'
import VisualNovelEngine from './VisualNovelEngine.vue'

const store = useAssistantStore()
const chatInput = ref('')

/** メッセージ送信処理 */
const handleSend = async () => {
    const text = chatInput.value.trim()
    if (!text) return
    
    chatInput.value = ''
    await store.sendChatMessage(text)
}

// --- ウィンドウドラッグ制御ロジック ---
const position = ref({ x: window.innerWidth - 500, y: window.innerHeight - 480 })
let isDragging = false
let offset = { x: 0, y: 0 }

const startDrag = (e) => {
    isDragging = true
    offset.x = e.clientX - position.value.x
    offset.y = e.clientY - position.value.y
    window.addEventListener('mousemove', onDrag)
    window.addEventListener('mouseup', stopDrag)
}

const onDrag = (e) => {
    if (!isDragging) return
    position.value.x = e.clientX - offset.x
    position.value.y = e.clientY - offset.y
}

const stopDrag = () => {
    isDragging = false
    window.removeEventListener('mousemove', onDrag)
    window.removeEventListener('mouseup', stopDrag)
}

const resetPosition = () => {
    position.value = { x: window.innerWidth - 500, y: window.innerHeight - 480 }
}
</script>

<style scoped>
.assistant-window {
    position: fixed;
    z-index: 9999;
    width: 480px;
    background-color: var(--bg-card);
    border: 1px solid var(--border-color);
    border-radius: 8px;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    box-shadow: 0 10px 30px rgba(0,0,0,0.3) !important;
}

.assistant-window.minimized {
    height: auto !important;
}

.window-header {
    height: 36px;
    background-color: #212529;
    color: #fff;
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0 12px;
    cursor: grab;
    user-select: none;
    flex-shrink: 0;
}
.window-header:active { cursor: grabbing; }

.window-title { font-size: 0.85rem; font-weight: bold; letter-spacing: 0.5px; }

.window-controls { display: flex; gap: 6px; }
.btn-ctrl {
    background: none; border: none; color: #adb5bd;
    width: 24px; height: 24px;
    display: flex; align-items: center; justify-content: center;
    border-radius: 4px; cursor: pointer;
    transition: all 0.2s;
}
.btn-ctrl:hover { background-color: rgba(255,255,255,0.1); color: #fff; }
.btn-close-custom:hover { background-color: #dc3545; color: #fff; }

.window-container {
    display: flex;
    flex-direction: column;
}

.engine-wrapper {
    width: 480px;
    height: 360px; /* ノベルゲーム標準の4:3比率 */
    position: relative;
    background-color: #000;
}

/* チャット入力バーのスタイル */
.chat-input-bar {
    padding: 10px;
    background-color: var(--bg-card);
    flex-shrink: 0;
}

.chat-input {
    border-radius: 20px 0 0 20px !important;
    padding-left: 15px;
    background-color: var(--bg-main);
    color: var(--text-main);
}

.send-btn {
    border-radius: 0 20px 20px 0 !important;
    padding-right: 15px;
    padding-left: 12px;
}

.spinner-border-sm {
    width: 1rem;
    height: 1rem;
    border-width: 0.15em;
}
</style>
