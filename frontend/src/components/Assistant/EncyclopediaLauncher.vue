<template>
  <div class="encyclopedia-launcher" @click="store.toggleEncyclopedia" title="キャラクター図鑑">
    <div class="book-icon">
      <i class="bi bi-journal-album fs-4"></i>
    </div>
  </div>
</template>

<script setup>
import { useAssistantStore } from '@/stores/assistantStore'
const store = useAssistantStore()
</script>

<style scoped>
.encyclopedia-launcher {
    cursor: pointer;
    position: relative;
    padding: 0 10px;
    display: flex;
    align-items: center;
    color: var(--text-muted);
    transition: color 0.2s;
}
.encyclopedia-launcher:hover {
    color: var(--text-main);
}
</style>
