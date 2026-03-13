<template>
  <div v-if="store.isEncyclopediaOpen" class="modal-backdrop-custom" @click.self="store.toggleEncyclopedia">
    <div class="encyclopedia-modal card shadow-lg glow-effect">
      <div class="modal-header tk-header p-3 d-flex justify-content-between align-items-center">
        <h5 class="m-0 ms-2 tk-title tk-neon-text-pink"><i class="bi bi-journal-bookmark-fill me-2"></i>Collection</h5>
        <button class="btn btn-sm btn-close btn-close-white" @click="store.toggleEncyclopedia"></button>
      </div>
      
      <div class="modal-body p-0 d-flex flex-column tk-body" style="height: 600px;">
        <ul class="nav nav-tabs nav-fill tk-tabs">
          <li class="nav-item">
            <a class="nav-link" :class="{ active: activeTab === 'achievements' }" @click.prevent="activeTab = 'achievements'" href="#">
                <i class="bi bi-trophy me-1"></i> Achievements
            </a>
          </li>
          <li class="nav-item">
            <a class="nav-link" :class="{ active: activeTab === 'characters' }" @click.prevent="activeTab = 'characters'" href="#">
                <i class="bi bi-person-lines-fill me-1"></i> Characters
            </a>
          </li>
        </ul>

        <div class="tab-content flex-grow-1 overflow-hidden p-3 tk-content">
            
            <div v-if="activeTab === 'achievements'" class="h-100 d-flex flex-column">
                <div class="achievement-grid flex-grow-1 overflow-auto p-1">
                    <div 
                        v-for="ach in store.encyclopediaData.achievements" 
                        :key="ach.id" 
                        class="achievement-box"
                        :class="{ 'unlocked tk-neon-border-pink': ach.is_unlocked, 'locked': !ach.is_unlocked, 'selected tk-neon-border-blue': selectedAchievement?.id === ach.id }"
                        @click="selectedAchievement = ach"
                    >
                        <div v-if="ach.is_unlocked" class="ach-content">
                            <i class="bi bi-trophy-fill ach-icon mb-2 tk-neon-text-pink"></i>
                            <div class="small fw-bold text-truncate px-1">{{ ach.title }}</div>
                        </div>
                        <div v-else class="ach-content locked-content">
                            <i class="bi bi-lock-fill ach-icon mb-2"></i>
                            <div class="small">???</div>
                        </div>
                    </div>
                </div>
                
                <div v-if="selectedAchievement" class="tk-detail-box mt-3 p-3 shadow-sm fade-in" :class="{ 'tk-neon-border-pink': selectedAchievement.is_unlocked }">
                    <div class="d-flex align-items-center gap-2 mb-2">
                        <i v-if="selectedAchievement.is_unlocked" class="bi bi-check-circle-fill text-pink tk-neon-text-pink"></i>
                        <i v-else class="bi bi-lock-fill text-muted"></i>
                        <strong class="fs-5" :class="selectedAchievement.is_unlocked ? 'tk-neon-text-pink' : 'tk-text-sub'">
                            {{ selectedAchievement.is_unlocked ? selectedAchievement.title : '未解除の実績' }}
                        </strong>
                    </div>
                    <hr class="tk-hr my-2">
                    <p class="mb-0 small tk-detail-text">
                        {{ selectedAchievement.is_unlocked ? selectedAchievement.condition_description : '解除条件は不明です。ゲームを進めて解放しましょう。' }}
                    </p>
                </div>
            </div>

            <div v-if="activeTab === 'characters'" class="d-flex flex-column h-100 gap-3">
                <div class="char-detail p-3 border rounded d-flex gap-3 flex-grow-1 tk-char-detail">
                    <div class="char-portrait-container tk-portrait-bg border rounded d-flex align-items-center justify-content-center">
                        <transition name="fade" mode="out-in">
                            <img v-if="selectedChar && selectedChar.is_unlocked && selectedExpression" 
                                 :key="selectedExpression"
                                 :src="`/assets/assistant/${selectedChar.id}_${selectedExpression}.png`" 
                                 class="img-fluid char-img-main" 
                                 @error="onImgError" />
                            <i v-else class="bi bi-person-fill tk-locked-icon"></i>
                        </transition>
                    </div>
                    
                    <div class="char-info flex-grow-1 d-flex flex-column">
                        <template v-if="selectedChar && selectedChar.is_unlocked">
                            <div class="d-flex align-items-baseline gap-2 mb-1">
                                <h3 class="mb-0 tk-char-name tk-neon-text-blue">{{ selectedChar.name }}</h3>
                                <span class="tk-char-age small">{{ selectedChar.age }}</span>
                            </div>
                            <hr class="tk-hr mt-1 mb-2">
                            <div class="row g-1 small mb-3 tk-profile-list">
                                <div class="col-12"><i class="bi bi-heart-fill text-pink me-1 tk-neon-text-pink"></i><strong>Likes:</strong> {{ selectedChar.likes }}</div>
                                <div class="col-12"><i class="bi bi-x-circle-fill text-purple me-1 tk-neon-text-purple"></i><strong>Dislikes:</strong> {{ selectedChar.dislikes }}</div>
                            </div>
                            <div class="p-3 tk-description-box border rounded small flex-grow-1">
                                {{ selectedChar.description }}
                            </div>

                            <div v-if="selectedChar.expressions && selectedChar.expressions.length > 0" class="mt-3">
                                <label class="small text-muted mb-1">Expressions:</label>
                                <div class="d-flex gap-2 overflow-auto p-1">
                                    <div 
                                        v-for="expr in selectedChar.expressions" 
                                        :key="expr"
                                        class="expression-thumb border rounded cursor-pointer"
                                        :class="{ 'selected tk-neon-border-pink': selectedExpression === expr }"
                                        @click="selectedExpression = expr"
                                        :title="expr"
                                    >
                                        <img :src="`/assets/assistant/${selectedChar.id}_${expr}.png`" class="img-fluid" />
                                    </div>
                                </div>
                            </div>

                        </template>
                        <template v-else>
                            <h3 class="tk-char-name text-muted">???</h3>
                            <p class="small text-muted mt-2">このキャラクターはまだ解放されていません。</p>
                        </template>
                    </div>
                </div>

                <div class="char-list-container d-flex gap-2 overflow-auto pb-1 px-1" style="height: 90px; min-height: 90px;">
                    <div 
                        v-for="char in store.encyclopediaData.characters" 
                        :key="char.id"
                        class="char-thumb-box border rounded p-1 cursor-pointer"
                        :class="{ 'selected tk-neon-border-blue': selectedChar?.id === char.id, 'locked': !char.is_unlocked }"
                        @click="selectCharacter(char)"
                    >
                        <img v-if="char.is_unlocked" :src="`/assets/assistant/${char.id}_normal.png`" class="img-fluid thumb-img" />
                        <i v-else class="bi bi-lock-fill tk-locked-thumb-icon"></i>
                    </div>
                </div>
            </div>

        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, onMounted } from 'vue'
import { useAssistantStore } from '@/stores/assistantStore'

const store = useAssistantStore()
const activeTab = ref('achievements')
const selectedAchievement = ref(null)
const selectedChar = ref(null)
const selectedExpression = ref('') // 初期値は空で

// キャラクター選択時の処理を修正
const selectCharacter = (char) => {
    selectedChar.value = char
    // 解放済みで表情リストがある場合
    if (char && char.is_unlocked && char.expressions && char.expressions.length > 0) {
        // 'normal'が含まれていればそれを、なければリストの最初の表情を選択
        selectedExpression.value = char.expressions.includes('normal') ? 'normal' : char.expressions[0]
    } else {
        // フォールバック（通常はここには来ないはずだが念のため）
        selectedExpression.value = 'normal'
    }
}

const onImgError = (e) => {
    // e.target.src = '/assets/assistant/no_image.png';
}

const initSelection = () => {
    if (activeTab.value === 'characters' && !selectedChar.value && store.encyclopediaData.characters.length > 0) {
        selectCharacter(store.encyclopediaData.characters[0])
    }
    if (activeTab.value === 'achievements' && !selectedAchievement.value && store.encyclopediaData.achievements.length > 0) {
        const firstUnlocked = store.encyclopediaData.achievements.find(a => a.is_unlocked)
        if (firstUnlocked) selectedAchievement.value = firstUnlocked
    }
}

watch(activeTab, initSelection)
watch(() => store.encyclopediaData, initSelection, { deep: true })

onMounted(() => {
    initSelection()
})
</script>

<style scoped>
/* --- 夢かわいいネオンカラーパレット --- */
.encyclopedia-modal {
    --tk-bg-main: #241b35;       /* 少し赤みのある深い紫 */
    --tk-bg-sub: #342b45;        /* メインより明るい紫 */
    --tk-bg-card: #2a2139;       /* カード背景 */
    --tk-text-main: #e0d6ff;     /* 薄いラベンダー色テキスト */
    --tk-text-sub: #bbaadd;      /* 少し暗いラベンダー */
    --tk-accent-pink: #ff99cc;   /* パステルピンク */
    --tk-accent-purple: #cc99ff; /* パステルパープル */
    --tk-accent-blue: #99ccff;   /* パステルブルー */
    --tk-border: #5a4a75;        /* 紫系の境界線 */
    
    /* 強めの発光エフェクト定義 */
    --tk-glow-pink: 0 0 10px rgba(255, 153, 204, 0.6), 0 0 20px rgba(255, 153, 204, 0.3);
    --tk-glow-blue: 0 0 10px rgba(153, 204, 255, 0.6), 0 0 20px rgba(153, 204, 255, 0.3);

    width: 800px; max-width: 95%;
    background-color: rgba(36, 27, 53, 0.95) !important; /* 背景色を変更 */
    border: 1px solid var(--tk-border);
    border-radius: 12px; overflow: hidden;
    color: var(--tk-text-main) !important;
    font-family: 'Noto Sans JP', sans-serif;
}

/* --- ネオンユーティリティクラス --- */
.tk-neon-text-pink {
    color: var(--tk-accent-pink) !important;
    text-shadow: 0 0 5px var(--tk-accent-pink), 0 0 10px var(--tk-accent-pink);
}
.tk-neon-text-blue {
    color: var(--tk-accent-blue) !important;
    text-shadow: 0 0 5px var(--tk-accent-blue), 0 0 10px var(--tk-accent-blue);
}
.tk-neon-text-purple {
    color: var(--tk-accent-purple) !important;
    text-shadow: 0 0 5px var(--tk-accent-purple);
}
.tk-neon-border-pink {
    border-color: var(--tk-accent-pink) !important;
    box-shadow: inset 0 0 10px rgba(255, 153, 204, 0.4), 0 0 15px rgba(255, 153, 204, 0.4);
}
.tk-neon-border-blue {
    border-color: var(--tk-accent-blue) !important;
    box-shadow: 0 0 15px rgba(153, 204, 255, 0.5);
}

.modal-backdrop-custom {
    position: fixed; top: 0; left: 0; width: 100vw; height: 100vh;
    background: rgba(20, 15, 30, 0.7); z-index: 2000; 
    display: flex; align-items: center; justify-content: center;
    backdrop-filter: blur(5px);
}

/* 全体の発光感 */
.glow-effect {
    box-shadow: 0 15px 40px rgba(0,0,0,0.6), var(--tk-glow-pink);
    border-color: var(--tk-accent-pink);
}

/* Header */
.tk-header {
    background: linear-gradient(90deg, var(--tk-bg-sub), var(--tk-bg-main)) !important;
    border-bottom: 1px solid var(--tk-border) !important;
}
.tk-title {
    font-weight: bold; letter-spacing: 1px;
    /* ネオンクラスを適用するためここはシンプルに */
}

/* Tabs */
.tk-tabs {
    background: var(--tk-bg-sub) !important;
    border-bottom: 1px solid var(--tk-border) !important;
}
.tk-tabs .nav-link {
    color: var(--tk-text-sub) !important;
    border: none;
    border-bottom: 3px solid transparent;
    transition: all 0.3s;
    padding: 12px; font-weight: bold;
    background: transparent !important;
}
.tk-tabs .nav-link:hover {
    color: var(--tk-text-main) !important;
    background: rgba(255,255,255,0.05) !important;
    text-shadow: 0 0 5px var(--tk-text-main);
}
.tk-tabs .nav-link.active {
    color: var(--tk-accent-pink) !important;
    background: var(--tk-bg-main) !important;
    border-bottom-color: var(--tk-accent-pink) !important;
    text-shadow: 0 0 8px var(--tk-accent-pink);
}

/* Content Body */
.tk-body { background: transparent !important; }
.tk-content { background: transparent !important; }

/* --- Achievements Tab --- */
.achievement-grid {
    display: grid; grid-template-columns: repeat(auto-fill, minmax(110px, 1fr)); gap: 15px;
}
.achievement-box {
    aspect-ratio: 1;
    background: var(--tk-bg-card);
    border: 2px solid var(--tk-border);
    border-radius: 12px;
    display: flex; align-items: center; justify-content: center; text-align: center;
    cursor: pointer; transition: all 0.3s;
    position: relative; overflow: hidden;
}
.achievement-box:hover { transform: translateY(-3px); box-shadow: 0 5px 15px rgba(0,0,0,0.3); }
.achievement-box.unlocked {
    /* ネオンボーダークラスで上書きされる */
    background: rgba(42, 33, 57, 0.8);
}
.achievement-box.unlocked .ach-icon { /* ネオンテキストクラスで上書き */ filter: drop-shadow(0 0 5px var(--tk-accent-pink)); }
.achievement-box.locked { opacity: 0.6; filter: grayscale(0.8); background: rgba(0,0,0,0.3); }
.achievement-box.locked .ach-icon { color: var(--tk-text-sub); }
.achievement-box.selected {
    /* ネオンボーダークラスで上書きされる */
    z-index: 1;
}
.ach-icon { font-size: 2.5rem; transition: all 0.3s; }
.unlocked:hover .ach-icon { transform: scale(1.1) rotate(5deg); }

.tk-detail-box {
    background: var(--tk-bg-card);
    border: 1px solid var(--tk-border);
    border-radius: 8px;
    border-left: 5px solid var(--tk-accent-pink);
    box-shadow: 0 5px 15px rgba(0,0,0,0.2);
}
/* .tk-detail-title 等はネオンクラスで直接指定 */
.text-pink { color: var(--tk-accent-pink) !important; }
.text-purple { color: var(--tk-accent-purple) !important; }
.tk-hr { border-color: var(--tk-border) !important; opacity: 0.5; box-shadow: 0 0 5px var(--tk-border); }
.tk-detail-text { color: var(--tk-text-main) !important; }

/* --- Characters Tab --- */
.tk-char-detail { background: var(--tk-bg-sub) !important; border-color: var(--tk-border) !important; }
.tk-portrait-bg {
    width: 250px; background: var(--tk-bg-card) !important; border-color: var(--tk-border) !important;
    position: relative; overflow: hidden;
    /* 夢かわいい背景パターン */
    background-image: 
        radial-gradient(circle at 20% 30%, rgba(255, 153, 204, 0.15) 0%, transparent 50%),
        radial-gradient(circle at 80% 70%, rgba(153, 204, 255, 0.15) 0%, transparent 50%);
    box-shadow: inset 0 0 20px rgba(0,0,0,0.2);
}
.char-img-main {
    max-height: 90%; filter: drop-shadow(0 5px 15px rgba(0,0,0,0.5));
    transition: all 0.3s;
}
.tk-locked-icon { font-size: 5rem; color: var(--tk-border); opacity: 0.5; filter: drop-shadow(0 0 10px var(--tk-border)); }

.tk-char-name { font-weight: 800; letter-spacing: 1px; }
.tk-char-age { color: var(--tk-text-sub) !important; }
.tk-profile-list { color: var(--tk-text-main) !important; }
.tk-description-box {
    background: var(--tk-bg-card) !important; border-color: var(--tk-border) !important;
    color: var(--tk-text-main) !important; overflow-y: auto;
    font-size: 0.95rem; line-height: 1.6;
    box-shadow: inset 0 0 10px rgba(0,0,0,0.3);
}

/* 表情セレクター */
.expression-thumb {
    width: 50px; height: 50px; flex-shrink: 0;
    border: 2px solid var(--tk-border);
    background: var(--tk-bg-card);
    display: flex; align-items: center; justify-content: center;
    transition: all 0.2s; overflow: hidden;
}
.expression-thumb img { max-height: 100%; max-width: 100%; object-fit: contain; filter: grayscale(0.5); opacity: 0.7; transition: all 0.2s; }
.expression-thumb:hover { border-color: var(--tk-accent-purple); box-shadow: 0 0 10px var(--tk-accent-purple); }
.expression-thumb:hover img { filter: grayscale(0); opacity: 1; }
.expression-thumb.selected {
    /* ネオンボーダークラスで上書きされる */
}
.expression-thumb.selected img { filter: grayscale(0); opacity: 1; }

/* キャラリスト */
.char-thumb-box {
    width: 80px; height: 80px; flex-shrink: 0;
    border: 2px solid var(--tk-border);
    background: var(--tk-bg-card);
    display: flex; align-items: center; justify-content: center;
    position: relative; overflow: hidden;
    transition: all 0.2s;
}
.char-thumb-box:hover { transform: translateY(-3px); box-shadow: 0 0 10px var(--tk-accent-blue); }
.char-thumb-box.selected {
    /* ネオンボーダークラスで上書きされる */
}
.char-thumb-box.locked { background: var(--tk-bg-sub); opacity: 0.7; }
.thumb-img { max-height: 100%; opacity: 0.8; transition: all 0.2s; }
.selected .thumb-img { opacity: 1; filter: drop-shadow(0 0 8px var(--tk-accent-blue)); }
.tk-locked-thumb-icon { font-size: 2rem; color: var(--tk-text-sub); }

/* Animations */
.fade-enter-active, .fade-leave-active { transition: opacity 0.3s ease; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
.fade-in { animation: fadeIn 0.4s ease-out; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
</style>
