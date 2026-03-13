<template>
  <div class="assistant-launcher" @click="store.toggleWindow" title="アシスタント">
    <div class="tv-icon" :class="{ 'is-blinking': store.hasNotification }">
      <i class="bi bi-tv-fill fs-4"></i>
      <span v-if="store.hasNotification" class="notification-badge"></span>
    </div>
  </div>
</template>

<script setup>
import { useAssistantStore } from '@/stores/assistantStore'
const store = useAssistantStore()
</script>

<style scoped>
.assistant-launcher {
    cursor: pointer;
    position: relative;
    padding: 0 10px;
    display: flex;
    align-items: center;
    color: var(--text-muted);
    transition: color 0.2s;
}
.assistant-launcher:hover {
    color: var(--text-main);
}

.tv-icon {
    position: relative;
    transition: transform 0.2s;
}
.tv-icon.is-blinking {
    animation: bounce-blink 2s infinite;
    color: var(--accent-color);
}

.notification-badge {
    position: absolute;
    top: -2px;
    right: -2px;
    width: 8px;
    height: 8px;
    background-color: #ff4d4f;
    border-radius: 50%;
    border: 1px solid var(--bg-card);
}

@keyframes bounce-blink {
    0%, 100% { transform: translateY(0); opacity: 1; }
    50% { transform: translateY(-3px); opacity: 0.8; }
}
</style>
