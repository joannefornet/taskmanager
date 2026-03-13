<template>
  <div
    class="widget-window"
    :class="customClass"
    :style="{
      top: y + 'px',
      left: x + 'px',
      zIndex: z,
      width: width ? width + 'px' : undefined,
      height: height ? height + 'px' : undefined
    }"
    @mousedown="onWindowMouseDown"
  >
    <div 
      class="widget-header" 
      @mousedown="startDrag"
    >
      <slot name="header"></slot>
    </div>

    <div class="widget-body">
      <slot name="body"></slot>
    </div>

    <div 
      v-if="resizable" 
      class="resize-handle" 
      @mousedown.stop.prevent="startResize"
    >
      <i class="bi bi-arrows-angle-expand"></i>
    </div>
  </div>
</template>

<script setup>
import { onUnmounted } from 'vue'

// --- Props定義 ---
const props = defineProps({
  // 座標と重なり順
  x: { type: Number, required: true },
  y: { type: Number, required: true },
  z: { type: Number, default: 1 },
  
  // サイズ（指定があればリサイズ可能とみなす場合もあるが、明示的なresizableフラグも可）
  width: { type: Number, default: null },
  height: { type: Number, default: null },
  
  // スタイルカスタマイズ用のクラス名 (例: style-calculator)
  customClass: { type: String, default: '' },
  
  // リサイズ可能かどうか
  resizable: { type: Boolean, default: false }
})

// --- Emits定義 ---
// 親コンポーネントに座標やサイズの更新を通知します
const emit = defineEmits(['update:x', 'update:y', 'update:z', 'update:width', 'update:height', 'activate'])

// --- ウィンドウのアクティブ化（最前面へ） ---
const onWindowMouseDown = () => {
  emit('activate') // 親側で z-index を最大にする処理を呼ぶ
}

// --- ドラッグ移動ロジック ---
let dragStart = { x: 0, y: 0 }

const startDrag = (e) => {
  // 左クリック以外は無視
  if (e.button !== 0) return
  
  e.preventDefault()
  
  // クリック位置と現在の要素位置の差分を保持
  dragStart.x = e.clientX - props.x
  dragStart.y = e.clientY - props.y
  
  // グローバルイベントリスナー登録
  window.addEventListener('mousemove', onDrag)
  window.addEventListener('mouseup', stopDrag)
  document.body.style.cursor = 'grabbing'
}

const onDrag = (e) => {
  // 新しい座標を計算
  const newX = e.clientX - dragStart.x
  const newY = e.clientY - dragStart.y
  
  // 親に更新を依頼
  emit('update:x', newX)
  emit('update:y', newY)
}

const stopDrag = () => {
  window.removeEventListener('mousemove', onDrag)
  window.removeEventListener('mouseup', stopDrag)
  document.body.style.cursor = ''
}

// --- リサイズロジック ---
let resizeStartPos = { x: 0, y: 0 }
let resizeStartSize = { w: 0, h: 0 }

const startResize = (e) => {
  // 左クリック以外は無視
  if (e.button !== 0) return

  resizeStartPos.x = e.clientX
  resizeStartPos.y = e.clientY
  resizeStartSize.w = props.width || 200
  resizeStartSize.h = props.height || 200
  
  window.addEventListener('mousemove', onResize)
  window.addEventListener('mouseup', stopResize)
}

const onResize = (e) => {
  const dx = e.clientX - resizeStartPos.x
  const dy = e.clientY - resizeStartPos.y
  
  // 最小サイズ制限 (例: 200px)
  const newW = Math.max(200, resizeStartSize.w + dx)
  const newH = Math.max(200, resizeStartSize.h + dy)
  
  emit('update:width', newW)
  emit('update:height', newH)
}

const stopResize = () => {
  window.removeEventListener('mousemove', onResize)
  window.removeEventListener('mouseup', stopResize)
}

// コンポーネント破棄時にイベントリスナーを安全に解除
onUnmounted(() => {
  stopDrag()
  stopResize()
})
</script>

<style scoped>
.widget-window {
  position: absolute;
  border-radius: 16px;
  box-shadow: 0 10px 25px rgba(0, 0, 0, 0.15);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  /* ユーザー選択を防ぐ（ドラッグ中の文字選択防止） */
  user-select: none;
  transition: box-shadow 0.2s;
  /* デフォルト幅（propsで上書き可能） */
  width: 280px; 
}

.widget-window:active {
  box-shadow: 0 15px 35px rgba(0, 0, 0, 0.25);
}

.widget-header {
  cursor: grab;
  flex-shrink: 0;
  /* ヘッダーの中身レイアウトは親からslotで渡される内容に依存 */
}

.widget-header:active {
  cursor: grabbing;
}

.widget-body {
  flex-grow: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  position: relative;
}

/* リサイズハンドル */
.resize-handle {
  position: absolute;
  bottom: 2px;
  right: 2px;
  width: 20px;
  height: 20px;
  cursor: nwse-resize;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #aaa;
  font-size: 0.8rem;
  z-index: 10;
}
.resize-handle:hover {
  color: #555;
}
</style>
