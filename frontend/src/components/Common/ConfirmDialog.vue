<template>
  <Teleport to="body">
    <div v-if="visible" class="modal-backdrop fade show" style="z-index: 2000;"></div>
    <div v-if="visible" class="modal fade show d-block" tabindex="-1" role="dialog" style="z-index: 2050;" @click.self="$emit('cancel')">
      <div class="modal-dialog modal-dialog-centered modal-sm">
        <div class="modal-content shadow" :class="{'bg-dark text-white': isDarkMode}">
          <div class="modal-header border-bottom-0 pb-0">
            <h5 class="modal-title fs-6 fw-bold">
                <i class="bi bi-info-circle-fill text-primary me-2"></i>{{ title }}
            </h5>
            <button type="button" class="btn-close" :class="{'btn-close-white': isDarkMode}" @click="$emit('cancel')"></button>
          </div>
          <div class="modal-body py-3">
            <p class="mb-0 small" style="white-space: pre-wrap; line-height: 1.5;">{{ message }}</p>
          </div>
          <div class="modal-footer border-top-0 pt-0">
            <button type="button" class="btn btn-secondary btn-sm" @click="$emit('cancel')">{{ cancelText }}</button>
            <button type="button" class="btn btn-primary btn-sm" @click="$emit('confirm')">{{ confirmText }}</button>
          </div>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<script setup>
defineProps({
  visible: { type: Boolean, default: false },
  title: { type: String, default: '確認' },
  message: { type: String, default: '' },
  confirmText: { type: String, default: 'はい' },
  cancelText: { type: String, default: 'いいえ' },
  isDarkMode: { type: Boolean, default: false }
})

defineEmits(['confirm', 'cancel'])
</script>

<style scoped>
.modal { background-color: rgba(0,0,0,0.1); }
</style>
