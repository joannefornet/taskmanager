<template>
  <div v-if="isVisible" class="onboarding-overlay" @click.self="close">
    <div class="onboarding-card shadow-lg">
      <div class="step-dots">
        <div v-for="n in totalSteps" :key="n" 
             class="dot" :class="{ active: currentStep === n }"></div>
      </div>

      <div class="step-content-fixed">
        <transition name="slide-fade" mode="out-in">
          <div v-if="currentStep === 1" :key="1" class="step-pane">
            <div class="icon-header">🗺️</div>
            <h2 class="step-title">毎日を、ちょっとした冒険に。</h2>
            <div class="step-body">
              <p>やることを整理して、達成感を積み上げましょう。</p>
              <p>迷ったときは、ここがあなたの「地図」になります。</p>
            </div>
          </div>

          <div v-else-if="currentStep === 2" :key="2" class="step-pane">
            <h2 class="step-title">使い方を覚えましょう</h2>
            <div class="step-body">
              <div class="instruction-item mb-4">
                <p class="mb-2"><strong>「＋」を押して、名前を書くだけ。</strong></p>
                <div class="img-placeholder">
                  <i class="bi bi-plus-square fs-1 text-primary"></i>
                  <div class="small text-muted mt-1">詳しい計画は後回しでOK </div>
                </div>
              </div>
              <div class="instruction-item">
                <p class="mb-2"><strong>終わったら、右へシュッと動かしましょう。</strong></p>
                <div class="img-placeholder">
                  <i class="bi bi-arrow-right-circle fs-1 text-success"></i>
                  <div class="small text-muted mt-1">「できた！」を右側に集めます </div>
                </div>
              </div>
            </div>
          </div>

          <div v-else-if="currentStep === 3" :key="3" class="step-pane">
            <div class="icon-header">✨</div>
            <h2 class="step-title">さあ、始めましょう！</h2>
            <div class="step-body text-center">
              <p>まずは「今日やりたいこと」を1つだけ書いてみませんか？</p>
              <p>アシスタントと一緒に、今日をクリアしましょう！</p>
            </div>
            <div class="mt-4 chara-preview">
                <img src="/assets/assistant/chara01_smile.png" alt="assistant" class="mini-chara">
            </div>
          </div>
        </transition>
      </div>

      <div class="onboarding-footer">
        <button v-if="currentStep > 1" class="btn btn-link text-muted" @click="prev">
          戻る
        </button>
        <div v-else></div>

        <button v-if="currentStep < totalSteps" class="btn btn-primary rounded-pill px-4" @click="next">
          次へ
        </button>
        <button v-else class="btn btn-warning rounded-pill px-4 fw-bold" @click="close">
          わかった！
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'

const props = defineProps({
  isVisible: Boolean
})
const emit = defineEmits(['close'])

const currentStep = ref(1)
const totalSteps = 3

const next = () => { if (currentStep.value < totalSteps) currentStep.value++ }
const prev = () => { if (currentStep.value > 1) currentStep.value-- }
const close = () => {
  currentStep.value = 1
  emit('close')
}
</script>

<style scoped>
.onboarding-overlay {
  position: fixed; top: 0; left: 0; width: 100vw; height: 100vh;
  background: rgba(0, 0, 0, 0.6); z-index: 10000;
  display: flex; align-items: center; justify-content: center;
  backdrop-filter: blur(4px);
}

/* ウィンドウサイズを固定 */
.onboarding-card {
  background: white; 
  width: 420px; 
  height: 620px; /* 高さを固定 */
  border-radius: 24px; padding: 2rem;
  display: flex; flex-direction: column; align-items: center;
  position: relative;
}

.step-dots { display: flex; gap: 8px; margin-bottom: 1.5rem; flex-shrink: 0; }
.dot { width: 8px; height: 8px; border-radius: 50%; background: #ddd; transition: 0.3s; }
.dot.active { background: var(--accent-color, #0d6efd); width: 24px; border-radius: 4px; }

/* 内部コンテンツの高さも固定 */
.step-content-fixed { 
  width: 100%; 
  flex-grow: 1; 
  display: flex; 
  flex-direction: column; 
  justify-content: center; 
}

.step-pane { text-align: center; }
.icon-header { font-size: 4rem; margin-bottom: 1rem; }
.step-title { font-size: 1.25rem; font-weight: bold; margin-bottom: 1.5rem; color: #333; }
.step-body { font-size: 0.95rem; color: #666; line-height: 1.6; }

.onboarding-footer {
  width: 100%; display: flex; justify-content: space-between; align-items: center; margin-top: auto; flex-shrink: 0;
}

.img-placeholder {
  background: #f8f9fa; border: 1px dashed #ccc; border-radius: 12px; padding: 1rem;
}

.mini-chara { height: 100px; }

.slide-fade-enter-active { transition: all 0.3s ease-out; }
.slide-fade-leave-active { transition: all 0.2s cubic-bezier(1, 0.5, 0.8, 1); }
.slide-fade-enter-from { transform: translateX(20px); opacity: 0; }
.slide-fade-leave-to { transform: translateX(-20px); opacity: 0; }
</style>
