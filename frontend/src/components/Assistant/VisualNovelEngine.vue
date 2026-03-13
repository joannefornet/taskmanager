<template>
  <div class="vn-container">
    <div class="layer bg-layer">
        <img v-if="bgSrc" :src="bgSrc" class="bg-img" @error="onBgError" />
        <div v-else class="default-bg"></div>
    </div>

    <div class="layer char-layer" @click="handleCharClick">
        <img :src="charSrc" class="character-img" alt="character" @error="onImgError" />
    </div>

    <div class="layer effect-layer" v-if="store.currentEffect">
        <img :src="effectSrc" class="effect-img pop-in" />
    </div>

    <div v-if="store.isPlaying && !showBacklog" class="layer ui-layer">
        <div class="speech-bubble" @click="handleTextClick">
            <div class="name-tag">Assistant</div>
            <div class="text-content" v-html="displayedHTML"></div>
            
            <span v-if="isTextCompleted" class="cursor-blink">▼</span>
        </div>
    </div>

    <div class="layer menu-layer">
        <div class="menu-buttons">
            <button class="menu-btn" @click.stop="store.playDailyReport" title="毎日のタスク確認">
                <i class="bi bi-calendar-check"></i>
            </button>
            <button class="menu-btn" @click.stop="store.playAnniversary" title="記念日イベント">
                <i class="bi bi-heart-fill text-danger"></i>
            </button>
            <button class="menu-btn" @click.stop="toggleBacklog" title="会話ログ">
                <i class="bi bi-clock-history text-info"></i>
            </button>
        </div>
    </div>

    <transition name="fade-log">
        <div v-if="showBacklog" class="layer backlog-layer" @click="toggleBacklog" title="クリックで閉じる">
            <div class="backlog-content custom-scrollbar" ref="backlogContent">
                <div v-for="(log, idx) in store.chatHistory" :key="idx" class="log-item" :class="log.role">
                    <div class="log-name">
                        <i v-if="log.role === 'assistant'" class="bi bi-robot me-1 text-primary"></i>
                        <i v-else class="bi bi-person-fill me-1 text-success"></i>
                        {{ log.role === 'user' ? 'You' : 'Assistant' }} 
                        <span class="log-time">{{log.time}}</span>
                    </div>
                    <div class="log-text" v-html="formatHtml(log.text)"></div>
                </div>
                <div v-if="store.chatHistory.length === 0" class="text-center text-muted mt-5">
                    まだ履歴がありません
                </div>
            </div>
        </div>
    </transition>
  </div>
</template>

<script setup>
import { ref, computed, watch, onUnmounted, nextTick } from 'vue'
import { useAssistantStore } from '@/stores/assistantStore'

const store = useAssistantStore()
const bgLoadError = ref(false)

// バックログ表示用の状態
const showBacklog = ref(false)
const backlogContent = ref(null)

const toggleBacklog = () => {
    showBacklog.value = !showBacklog.value
    if (showBacklog.value) {
        // 開いた時に一番下までスクロールさせる
        nextTick(() => {
            if (backlogContent.value) {
                backlogContent.value.scrollTop = backlogContent.value.scrollHeight
            }
        })
    }
}

// ログ用テキストの改行フォーマット
const formatHtml = (text) => {
    if (!text) return ''
    return text.replace(/\n/g, '<br>')
}

// --- Asset Paths ---
const bgSrc = computed(() => {
    if (bgLoadError.value || !store.backgroundImage) return null
    return `/assets/assistant/bg_${store.backgroundImage}.png`
})

const charSrc = computed(() => {
    return `/assets/assistant/${store.currentCharacterId}_${store.characterImage}.png`
})

const effectSrc = computed(() => {
    if (!store.currentEffect) return null
    return `/assets/assistant/effect_${store.currentEffect}.png`
})

const onImgError = (e) => { 
    e.target.style.opacity = '0'; 
}
const onBgError = () => { bgLoadError.value = true; } 

// --- Text Engine ---
const displayedHTML = ref('')
const isTextCompleted = ref(false)
let typeInterval = null
let fullTextHTML = ''

// HTMLタグ対応のタイプライター演出
const parseAndType = (htmlString) => {
    fullTextHTML = htmlString
    displayedHTML.value = '' // 初期化
    isTextCompleted.value = false
    
    if (typeInterval) clearInterval(typeInterval)
    
    let currentIndex = 0
    const len = htmlString.length
    
    typeInterval = setInterval(() => {
        if (currentIndex >= len) {
            complete()
            return
        }

        // 現在の文字を取得
        const char = htmlString[currentIndex]

        if (char === '<') {
            // タグの開始 (<) を検出したら、閉じタグ (>) までを一気に取得して追加する
            // これにより HTMLタグが壊れずにレンダリングされる
            const closeIndex = htmlString.indexOf('>', currentIndex)
            if (closeIndex !== -1) {
                const tagSegment = htmlString.substring(currentIndex, closeIndex + 1)
                displayedHTML.value += tagSegment
                currentIndex = closeIndex + 1
            } else {
                // 閉じタグが見つからない場合はそのまま文字として扱う（異常系）
                displayedHTML.value += char
                currentIndex++
            }
        } else {
            // 通常の文字なら1文字追加
            displayedHTML.value += char
            currentIndex++
        }
    }, 50) // 50msごとに文字送り
}

const showAll = () => {
    if (typeInterval) clearInterval(typeInterval)
    displayedHTML.value = fullTextHTML
    complete()
}

const complete = () => {
    if (typeInterval) clearInterval(typeInterval)
    isTextCompleted.value = true
}

const handleTextClick = () => {
    if (!isTextCompleted.value) {
        showAll()
    } else {
        store.nextDialogue()
    }
}

const handleCharClick = () => {
    if (!store.isPlaying && !showBacklog.value) {
        store.triggerRandomTalk()
    }
}

// Storeのテキスト変更を監視
watch(() => store.currentText, (newVal) => {
    // 空文字でなければ処理開始
    if (typeof newVal === 'string' && newVal.length > 0) {
        // 画像エラーからの復帰用
        bgLoadError.value = false 
        const charImg = document.querySelector('.character-img')
        if(charImg) charImg.style.opacity = '1'

        // タグ置換処理
        let processed = newVal
            .replace(/<red>/g, '<span class="text-danger fw-bold">')
            .replace(/<\/red>/g, '</span>')
            .replace(/<blue>/g, '<span class="text-primary fw-bold">')
            .replace(/<\/blue>/g, '</span>')
            .replace(/<b>/g, '<span class="fw-bold">')
            .replace(/<\/b>/g, '</span>')
            .replace(/\n/g, '<br>') // 改行コード対応
        
        // DOM更新を待ってから再生開始
        nextTick(() => {
            parseAndType(processed)
        })
    } else {
        // テキストが空になった場合（シナリオ終了時など）
        displayedHTML.value = ''
        isTextCompleted.value = false
    }
}, { immediate: true }) // immediate: true で初期表示時も発火させる

onUnmounted(() => {
    if (typeInterval) clearInterval(typeInterval)
})
</script>

<style scoped>
.vn-container {
    width: 100%; height: 100%;
    position: relative;
    overflow: hidden;
    user-select: none;
}

.layer {
    position: absolute;
    top: 0; left: 0;
    width: 100%; height: 100%;
    pointer-events: none;
}

/* Background */
.bg-layer { z-index: 10; background-color: #87CEEB; }
.bg-img { width: 100%; height: 100%; object-fit: cover; }
.default-bg { width: 100%; height: 100%; background: linear-gradient(180deg, #87CEEB 0%, #E0F7FA 100%); }

/* Character */
.char-layer { 
    z-index: 20; 
    pointer-events: auto;
    display: flex; justify-content: center; align-items: flex-end;
}
.character-img {
    max-height: 90%;
    max-width: 80%;
    object-fit: contain;
    transition: transform 0.2s;
    cursor: pointer;
}
.character-img:hover { transform: scale(1.02); }

/* Effect */
.effect-layer {
    z-index: 30;
    display: flex; justify-content: center; align-items: center; 
    padding-bottom: 150px; padding-left: 100px; 
}
.effect-img { max-width: 100px; max-height: 100px; }
.pop-in { animation: popIn 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275); }
@keyframes popIn { 0% { transform: scale(0) rotate(-45deg); opacity: 0; } 100% { transform: scale(1) rotate(0); opacity: 1; } }

/* UI */
.ui-layer { 
    z-index: 40; 
    pointer-events: auto;
    display: flex; flex-direction: column; justify-content: flex-end;
    padding: 10px;
}

.speech-bubble {
    background: rgba(255, 255, 255, 0.95);
    border: 2px solid #333;
    border-radius: 8px;
    padding: 12px 16px;
    min-height: 100px;
    position: relative;
    box-shadow: 0 4px 6px rgba(0,0,0,0.3);
    cursor: pointer;
    margin-bottom: 10px;
}

.name-tag {
    position: absolute;
    top: -14px; left: 10px;
    background: #333; color: #fff;
    padding: 2px 8px; font-size: 0.75rem;
    border-radius: 4px; font-weight: bold;
}

.text-content {
    font-size: 1rem; line-height: 1.5;
    color: #333;
    font-family: "Noto Sans JP", sans-serif;
}

.cursor-blink {
    position: absolute;
    bottom: 5px; right: 10px;
    animation: blink 1s infinite;
    color: var(--accent-color);
}
@keyframes blink { 0%, 100% { opacity: 1; } 50% { opacity: 0; } }

/* Menu Layer */
.menu-layer {
    z-index: 50; 
    pointer-events: none; /* メニューレイヤー自体は透過 */
    padding: 10px;
}

.menu-buttons {
    display: flex;
    flex-direction: column;
    gap: 8px;
    pointer-events: auto; /* ボタンのみクリック有効 */
}

.menu-btn {
    width: 36px; height: 36px;
    border-radius: 50%;
    border: 2px solid #fff;
    background-color: rgba(0, 0, 0, 0.6);
    color: #fff;
    font-size: 1.1rem;
    display: flex; align-items: center; justify-content: center;
    cursor: pointer;
    transition: transform 0.1s, background-color 0.2s;
    box-shadow: 0 2px 4px rgba(0,0,0,0.3);
}
.menu-btn:hover {
    transform: scale(1.1);
    background-color: rgba(0, 0, 0, 0.8);
}
.menu-btn:active { transform: scale(0.95); }

/* --- バックログレイヤー --- */
.backlog-layer {
    z-index: 60;
    pointer-events: auto;
    background: rgba(0, 0, 0, 0.75); /* 背景を暗くする */
    display: flex;
    flex-direction: column;
    padding: 20px;
    backdrop-filter: blur(3px); /* ぼかし効果 */
    cursor: pointer; /* どこをクリックしても閉じられることを示す */
}

.backlog-content {
    flex-grow: 1;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 12px;
    padding-right: 10px;
    cursor: default; /* テキスト部分は通常のカーソル */
}

.log-item {
    background: rgba(0, 0, 0, 0.4);
    border-radius: 8px;
    padding: 12px;
    border-left: 3px solid transparent;
}
.log-item.user { 
    border-left-color: #198754; 
}
.log-item.assistant { 
    border-left-color: #0d6efd; 
}

.log-name { 
    font-size: 0.8rem; 
    color: #ccc; 
    margin-bottom: 6px; 
    font-weight: bold;
}
.log-time { 
    font-size: 0.7rem; 
    color: #777; 
    margin-left: 5px; 
    font-weight: normal;
}
.log-text { 
    line-height: 1.6; 
    color: #eee;
    font-size: 0.95rem;
}

/* スクロールバー装飾 */
.custom-scrollbar::-webkit-scrollbar { width: 6px; }
.custom-scrollbar::-webkit-scrollbar-thumb { background-color: rgba(255, 255, 255, 0.3); border-radius: 3px; }

/* トランジション */
.fade-log-enter-active, .fade-log-leave-active {
  transition: opacity 0.2s ease;
}
.fade-log-enter-from, .fade-log-leave-to {
  opacity: 0;
}
</style>
