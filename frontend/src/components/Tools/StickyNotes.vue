<template>
  <div 
    class="sticky-note shadow-sm"
    :class="`bg-${note.color}`"
    :style="{ 
        left: note.x + 'px', 
        top: note.y + 'px', 
        zIndex: note.z,
        width: '180px',
        height: '150px'
    }"
    @mousedown="onMouseDown"
  >
    <div class="sticky-header">
      <div class="color-dots d-flex gap-1" @mousedown.stop>
        <div class="dot bg-yellow" @click="changeColor('yellow')" title="黄"></div>
        <div class="dot bg-blue" @click="changeColor('blue')" title="青"></div>
        <div class="dot bg-pink" @click="changeColor('pink')" title="赤"></div>
        <div class="dot bg-green" @click="changeColor('green')" title="緑"></div>
      </div>
      <button class="btn-close-note" @mousedown.stop @click="$emit('delete', note.id)">×</button>
    </div>
    
    <textarea 
      class="sticky-body" 
      v-model="localText" 
      placeholder="メモ..."
      @mousedown.stop
      @change="onTextChange"
    ></textarea>
  </div>
</template>

<script setup>
import { ref, watch, onUnmounted } from 'vue'

const props = defineProps(['note'])
const emit = defineEmits(['update:note', 'delete', 'activate'])

const localText = ref(props.note.text)

// テキスト変更監視
const onTextChange = () => {
    emit('update:note', { ...props.note, text: localText.value })
}

const changeColor = (color) => {
    emit('update:note', { ...props.note, color })
}

// --- Drag Logic ---
let isDragging = false
let dragOffset = { x: 0, y: 0 }

const onMouseDown = (e) => {
    // アクティブ化（最前面へ）
    emit('activate', props.note.id)
    
    isDragging = true
    
    // 現在の要素の座標とクリック位置の差分を計算
    const el = e.currentTarget
    // offsetParent (board-area) 内でのマウス相対座標を計算
    // ※el.offsetLeft は親要素からの相対位置
    dragOffset.x = e.clientX - el.offsetLeft
    dragOffset.y = e.clientY - el.offsetTop
    
    window.addEventListener('mousemove', onDrag)
    window.addEventListener('mouseup', stopDrag)
    document.body.style.cursor = 'grabbing'
}

const onDrag = (e) => {
    if (!isDragging) return
    e.preventDefault()
    
    // マウス位置 - 差分 = 新しい左上座標
    let newX = e.clientX - dragOffset.x
    let newY = e.clientY - dragOffset.y
    
    // 画面外にはみ出しすぎない制限 (簡易)
    if (newX < 0) newX = 0
    if (newY < 0) newY = 0
    
    emit('update:note', { ...props.note, x: newX, y: newY })
}

const stopDrag = () => {
    isDragging = false
    window.removeEventListener('mousemove', onDrag)
    window.removeEventListener('mouseup', stopDrag)
    document.body.style.cursor = ''
}

onUnmounted(() => {
    stopDrag()
})
</script>

<style scoped>
.sticky-note {
    position: absolute;
    padding: 8px 10px;
    display: flex; flex-direction: column;
    box-shadow: 2px 4px 6px rgba(0,0,0,0.15);
    transition: box-shadow 0.2s, transform 0.1s;
    /* 付箋っぽく右下を少し丸める */
    border-radius: 2px 2px 15px 2px;
}
.sticky-note:active {
    box-shadow: 5px 10px 15px rgba(0,0,0,0.2);
    transform: scale(1.02);
}

/* Colors (背景色と、少し濃い境界線) */
.bg-yellow { background-color: #fff9c4; border: 1px solid #fff59d; }
.bg-blue { background-color: #e1f5fe; border: 1px solid #b3e5fc; }
.bg-pink { background-color: #ffcdd2; border: 1px solid #ef9a9a; }
.bg-green { background-color: #c8e6c9; border: 1px solid #a5d6a7; }

/* Header */
.sticky-header {
    display: flex; justify-content: space-between; align-items: center;
    margin-bottom: 4px;
    cursor: grab; /* ヘッダー以外でもドラッグ可能だが、ここは特に掴める感 */
    opacity: 0.6;
    transition: opacity 0.2s;
}
.sticky-note:hover .sticky-header { opacity: 1; }
.sticky-note:active .sticky-header { cursor: grabbing; }

/* Color Dots */
.dot {
    width: 12px; height: 12px; border-radius: 50%;
    cursor: pointer; border: 1px solid rgba(0,0,0,0.1);
    box-shadow: 0 1px 2px rgba(0,0,0,0.1);
}
.dot:hover { transform: scale(1.2); }

/* Body */
.sticky-body {
    flex-grow: 1; width: 100%;
    border: none; background: transparent;
    resize: none; font-size: 1rem;
    outline: none;
    font-family: 'Kalam', cursive, sans-serif; /* 手書き風フォントがあれば */
    line-height: 1.4;
    color: #333;
}

/* Close Button */
.btn-close-note {
    border: none; background: transparent;
    font-size: 1.2rem; line-height: 1;
    cursor: pointer; color: #555;
    padding: 0 4px;
}
.btn-close-note:hover { color: #d32f2f; }
</style>
