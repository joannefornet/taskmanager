<template>
  <div 
    class="user-icon" 
    :style="{ 
      width: size + 'px', 
      height: size + 'px', 
      fontSize: (size * 0.5) + 'px',
      backgroundColor: backgroundColor
    }"
    :title="user?.display_name"
  >
    <img 
      v-if="previewImage" 
      :src="previewImage" 
      class="icon-img" 
      alt="Preview Icon"
    >
    <img 
      v-else-if="iconSrc" 
      :src="iconSrc" 
      class="icon-img" 
      alt="User Icon"
      @error="onImgError"
    >
    <span v-else class="initial text-white fw-bold noselect">
      {{ initial }}
    </span>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'

const props = defineProps({
  user: {
    type: Object,
    required: false,
    default: null
  },
  size: {
    type: Number,
    default: 40
  },
  // 新規追加: クロップ後のプレビュー用画像データ (Blob URL)
  previewImage: {
    type: String,
    default: null
  }
})

const imgError = ref(false)

const iconSrc = computed(() => {
  if (imgError.value) return null
  if (props.user?.icon_path) {
    return `/uploads/${props.user.icon_path}`
  }
  return null
})

const initial = computed(() => {
  if (!props.user?.display_name) return '?'
  return props.user.display_name.charAt(0).toUpperCase()
})

// ユーザー名に基づいて背景色を固定生成
const backgroundColor = computed(() => {
  if (!props.user?.user_id) return '#ccc'
  
  const colors = [
    '#d32f2f', '#c2185b', '#7b1fa2', '#512da8', '#303f9f',
    '#1976d2', '#0288d1', '#0097a7', '#00796b', '#388e3c',
    '#689f38', '#afb42b', '#fbc02d', '#ffa000', '#f57c00',
    '#e64a19', '#5d4037', '#616161', '#455a64'
  ]
  
  let hash = 0
  const str = props.user.user_id + (props.user.display_name || '')
  for (let i = 0; i < str.length; i++) {
    hash = str.charCodeAt(i) + ((hash << 5) - hash)
  }
  
  const index = Math.abs(hash) % colors.length
  return colors[index]
})

const onImgError = () => {
  imgError.value = true
}

watch(() => props.user?.icon_path, () => {
  imgError.value = false
})
</script>

<style scoped>
.user-icon {
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  flex-shrink: 0;
  position: relative;
  border: 1px solid rgba(0,0,0,0.1);
}

.icon-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.noselect {
  user-select: none;
}
</style>
