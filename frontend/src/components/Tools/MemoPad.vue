<template>
  <div class="d-flex flex-column h-100 ps-4 pe-2 pb-2">
    <div class="d-flex gap-1 mb-2 justify-content-end border-bottom pb-1">
      <button class="btn btn-xs btn-light border" @click="insertMarkdown('- ')" title="List"><i class="bi bi-list-ul"></i></button>
      <button class="btn btn-xs btn-light border" @click="insertMarkdown('**', '**')" title="Bold"><b>B</b></button>
      <button class="btn btn-xs btn-light border" @click="state.isPreview = !state.isPreview">
        <i class="bi" :class="state.isPreview ? 'bi-pencil' : 'bi-eye'"></i>
      </button>
    </div>

    <div class="flex-grow-1 position-relative overflow-hidden grid-paper">
      <textarea 
        v-if="!state.isPreview"
        ref="memoTextarea"
        class="form-control border-0 bg-transparent h-100 w-100 shadow-none notebook-textarea" 
        v-model="state.content" 
        placeholder="ここにメモを入力..."
      ></textarea>
      
      <div 
        v-else 
        class="h-100 w-100 overflow-auto markdown-preview p-1" 
        v-html="renderedMemo"
      ></div>
    </div>
    
    <div class="text-end x-small text-muted mt-1">
      <span v-if="state.saved"><i class="bi bi-check-circle-fill text-success"></i> Saved</span>
      <span v-else class="text-warning">● Unsaved</span>
    </div>

    <div class="modal fade" id="memoSearchModal" tabindex="-1" ref="memoSearchModalRef">
        <div class="modal-dialog modal-dialog-centered">
            <div class="modal-content">
                <div class="modal-header py-2">
                    <h5 class="modal-title fs-6 fw-bold"><i class="bi bi-search me-2"></i>メモを開く</h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                </div>
                <div class="modal-body p-0">
                    <div class="p-2 border-bottom">
                        <input type="text" class="form-control form-control-sm" v-model="memoSearchQuery" @input="searchMemos" placeholder="検索...">
                    </div>
                    <div class="list-group list-group-flush overflow-auto custom-scrollbar" style="max-height: 300px;">
                        <button v-for="m in memoList" :key="m.id" class="list-group-item list-group-item-action py-2" @click="loadMemo(m)">
                            <div class="d-flex w-100 justify-content-between align-items-center mb-1">
                                <h6 class="mb-0 text-truncate fw-bold small" style="max-width: 70%;">{{ m.title || '無題' }}</h6>
                                <small class="text-muted x-small">{{ new Date(m.updated_at).toLocaleDateString() }}</small>
                            </div>
                            <small class="text-muted text-truncate d-block x-small">{{ m.content.slice(0, 50) }}...</small>
                        </button>
                    </div>
                </div>
            </div>
        </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, nextTick, onMounted, defineExpose } from 'vue'
import { Modal } from 'bootstrap'
import { apiClient } from '@/api'
import { marked } from 'marked'
import hljs from 'highlight.js'
import 'highlight.js/styles/github.css'

// --- State ---
const state = reactive({
  id: null,
  title: '',
  content: '',
  updatedAt: null,
  saved: false,
  isPreview: false
})

// --- Logic ---
const memoSearchQuery = ref('')
const memoList = ref([])
const memoSearchModalRef = ref(null)
let memoSearchModal = null
const memoTextarea = ref(null)

// Markdown Renderer Setup
const renderer = { 
  code(code, infostring) {
    const lang = (infostring || '').match(/\S*/)[0]
    const language = hljs.getLanguage(lang) ? lang : 'plaintext'
    const highlighted = hljs.highlight(code, { language }).value
    return `<pre><code class="hljs language-${language}">${highlighted}</code></pre>`
  }
}
marked.use({ renderer })
const renderedMemo = computed(() => marked(state.content || ''))

// Actions
const saveCurrentMemo = async () => {
  let titleToSave = state.title
  if (!titleToSave) {
    const input = prompt("メモのタイトルを入力してください", "無題のメモ")
    if (input === null) return
    titleToSave = input || "無題のメモ"
    state.title = titleToSave
  }
  
  try { 
    await apiClient.saveMemo(titleToSave, state.content, state.id)
    state.updatedAt = new Date().toISOString()
    state.saved = true
    searchMemos() 
  } catch(e){ 
    console.error(e) 
  }
}

const createNewMemo = () => {
  if(!state.saved && (state.title || state.content)) {
    if(!confirm("現在のメモは保存されていません。新規作成しますか？")) return
  }
  Object.assign(state, { id: null, title: '', content: '', updatedAt: null, saved: false, isPreview: false })
}

const openMemoSearch = async () => {
  memoSearchQuery.value = ''
  await searchMemos()
  if(!memoSearchModal) memoSearchModal = new Modal(memoSearchModalRef.value)
  memoSearchModal.show()
}

const searchMemos = async () => {
  try { 
    memoList.value = await apiClient.getMemos(memoSearchQuery.value) 
  } catch(e){}
}

const loadMemo = (m) => {
  Object.assign(state, { 
    id: m.id, 
    title: m.title, 
    content: m.content, 
    updatedAt: m.updated_at, 
    saved: true, 
    isPreview: false 
  })
  if(memoSearchModal) memoSearchModal.hide()
}

const insertMarkdown = (start, end = '') => {
  const el = memoTextarea.value
  if(!el) return
  
  const s = el.selectionStart
  const e = el.selectionEnd
  const txt = state.content
  
  state.content = txt.substring(0,s) + start + txt.substring(s,e) + end + txt.substring(e)
  state.saved = false
  
  nextTick(() => { 
    el.focus()
    el.setSelectionRange(s + start.length, e + start.length) 
  })
}

// 親から参照できるように公開 (修正箇所: 関数定義の後に移動しました)
defineExpose({ state, openMemoSearch, saveCurrentMemo, createNewMemo })

onMounted(() => {
  // 初期ロード：最新のメモがあれば開く
  apiClient.getMemos().then(memos => {
    if(memos.length > 0) loadMemo(memos[0])
  }).catch(() => {})
})
</script>

<style scoped>
.btn-xs { padding: 0.1rem 0.4rem; font-size: 0.7rem; }
.x-small { font-size: 0.75rem; }
.custom-scrollbar::-webkit-scrollbar { width: 4px; }
.custom-scrollbar::-webkit-scrollbar-thumb { background-color: rgba(0,0,0,0.2); border-radius: 2px; }

.notebook-textarea {
  font-family: 'Kalam', 'Architects Daughter', sans-serif;
  font-size: 1.15rem;
  line-height: 1.6;
  color: #333;
}
.notebook-textarea:focus { outline: none; }

.grid-paper {
  background-color: #fff;
  background-image: 
    linear-gradient(#e0e0e0 1px, transparent 1px),
    linear-gradient(90deg, #e0e0e0 1px, transparent 1px);
  background-size: 20px 20px;
}

.markdown-preview { font-size: 1.15rem; line-height: 1.6; }
.markdown-preview :deep(h1), .markdown-preview :deep(h2) { font-size: 1.3rem; border-bottom: 1px solid #ccc; }
.markdown-preview :deep(ul) { padding-left: 1.2rem; }
</style>
