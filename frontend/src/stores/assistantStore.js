import { defineStore } from 'pinia'
import { ref } from 'vue'
import { Apriori } from 'node-apriori' // アソシエーション分析ライブラリ
import { useTaskStore } from '@/stores/taskStore' // タスクデータ参照用
import { apiClient } from '@/api' // 祝日データ取得用

/**
 * Assistant Store
 * AIアシスタントの状態管理、LLMとの通信、シナリオ再生を制御します。
 */
export const useAssistantStore = defineStore('assistant', () => {
  // --- State ---
  const isOpen = ref(false)
  const isMinimized = ref(false)
  const hasNotification = ref(false)
  const isChatLoading = ref(false) // チャット送信中のローディング状態
  
  // 図鑑ウィンドウ用
  const isEncyclopediaOpen = ref(false)
  const encyclopediaData = ref({ characters: [], achievements: [] })

  const dailyContext = ref(null)
  const currentSceneQueue = ref([])
  const currentDialogueIndex = ref(0)
  const isPlaying = ref(false)
  
  // 表示設定
  const currentCharacterId = ref('chara01') // 選択中のキャラID
  const characterImage = ref('normal')      // 現在の表情
  const backgroundImage = ref('room')       // 現在の背景
  const currentEffect = ref(null)           // 画面エフェクト（!マークなど）
  const currentText = ref('')               // 現在表示中のテキスト

  // バックログ（会話履歴）用
  const chatHistory = ref([]) 

  // 日付監視用
  let dateCheckInterval = null
  const lastDateStr = ref(new Date().toDateString())
  
  // --- Actions ---

  /** * 日次コンテキストの取得
   * ログイン時や日付変更時に、LLMが生成した日次レポートを取得します。
   */
  const checkDailyContext = async () => {
    try {
        const res = await fetch('/api/assistant/daily-context', {
            headers: { 
                'Authorization': `Bearer ${localStorage.getItem('task_manager_token')}`
            }
        })
        if (res.ok) {
            const data = await res.json()
            dailyContext.value = data
            
            // DBに保存されている好みの設定を反映
            if (dailyContext.value.current_character_id) {
                currentCharacterId.value = dailyContext.value.current_character_id
            }
            if (dailyContext.value.current_background_id) {
                backgroundImage.value = dailyContext.value.current_background_id
            }

            // 【追加】過去の会話履歴をセット
            if (data.history && Array.isArray(data.history)) {
                chatHistory.value = data.history.map(log => {
                    const d = new Date(log.created_at)
                    const timeStr = isNaN(d.getTime()) ? '' : d.toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})
                    return {
                        role: log.role,
                        text: log.content,
                        time: timeStr
                    }
                })
            }

            hasNotification.value = true
            setupDailyScene()

            // ウィンドウが開いていれば自動再生
            if (isOpen.value && !isPlaying.value) {
                startScene()
            }
        }
    } catch (e) {
        console.error("Assistant context check failed", e)
    }
  }

  /** シナリオキューの構築 */
  const setupDailyScene = () => {
      if (!dailyContext.value) return
      
      // バックエンド側でLLMが生成したメッセージが dialogues 配列に入っています
      const dialogues = dailyContext.value.dialogues || []
      
      // キューを初期化してセット
      currentSceneQueue.value = [...dialogues]
  }

  /** 初期化処理 */
  const initialize = () => {
      checkDailyContext()
      // 日付の変更を1分ごとにチェック
      if (dateCheckInterval) clearInterval(dateCheckInterval)
      dateCheckInterval = setInterval(() => {
          const nowStr = new Date().toDateString()
          if (nowStr !== lastDateStr.value) {
              lastDateStr.value = nowStr
              checkDailyContext()
          }
      }, 60000)
  }

  // --- Window Control ---
  const toggleWindow = () => {
    isOpen.value = !isOpen.value
    if (isOpen.value) {
        hasNotification.value = false
        isMinimized.value = false
        // メッセージがあれば再生
        if (!isPlaying.value && currentSceneQueue.value.length > 0) {
            startScene()
        }
    }
  }
  const minimizeWindow = () => { isMinimized.value = !isMinimized.value }
  const closeWindow = () => { isOpen.value = false }

  // --- AI Chat Actions ---

  /**
   * パーソナライズド分析用ロジック
   * フロントエンドの計算リソースを活用し、タスクデータから特徴を抽出しアソシエーション分析でルール化します。
   */
  const generateContextRules = async () => {
      const taskStore = useTaskStore()
      if (!taskStore.isLoaded || taskStore.tasks.length === 0) return ""

      // 祝日データの取得
      let holidays = {}
      try {
          holidays = await apiClient.getHolidays()
      } catch (e) {
          console.error("Holidays fetch error in analysis:", e)
      }

      const transactions = []
      
      // 全タスクを走査して特徴を抽出（ビニング処理）
      taskStore.tasks.forEach(task => {
          if (!task.start_date) return
          
          const transaction = []
          
          // 1. 結果
          transaction.push(task.status === 'done' ? "結果:完了" : "結果:未完")
          
          // 2. タグ
          if (task.tags) {
              transaction.push(`タグ:${task.tags}`)
          } else {
              transaction.push("タグ:未分類")
          }
          
          // 3. 曜日・日種
          const dateObj = new Date(task.start_date)
          const days = ['日曜', '月曜', '火曜', '水曜', '木曜', '金曜', '土曜']
          transaction.push(`曜日:${days[dateObj.getDay()]}`)
          
          const dateStr = dateObj.toISOString().split('T')[0]
          if (holidays[dateStr]) {
              transaction.push("日種:祝日")
          } else if (dateObj.getDay() === 0 || dateObj.getDay() === 6) {
              transaction.push("日種:休日")
          } else {
              transaction.push("日種:平日")
          }
          
          // 4. 放置日数 (期間で簡易代用)
          const duration = parseInt(task.duration) || 1
          if (duration >= 3) {
              transaction.push("放置:3日以上")
          } else if (duration === 2) {
              transaction.push("放置:1〜2日")
          } else {
              transaction.push("放置:即日")
          }

          // 5. 遂行効率
          const est = parseFloat(task.estimated_hours) || 0
          let actual = 0
          if (task.daily_hours) {
              let logs = task.daily_hours
              if (typeof logs === 'string') {
                  try { logs = JSON.parse(logs) } catch(e) { logs = [] }
              }
              if (Array.isArray(logs)) {
                  actual = logs.reduce((sum, h) => sum + (parseFloat(h.hours) || 0), 0)
              }
          }
          
          if (task.status === 'done') {
              if (actual > 0 && actual < est * 0.8) transaction.push("効率:良好(巻き)")
              else if (actual > est * 1.2) transaction.push("効率:低下(遅延)")
              else transaction.push("効率:予定通り")
          }
          
          transactions.push(transaction)
      })

      // node-apriori によるアソシエーション分析
      // 支持度(support)の閾値を設定。ここでは全体の5%とする
      const support = 0.05
      let rulesText = ""
      
      try {
          const apriori = new Apriori(support)
          const result = apriori.exec(transactions)
          
          // 得られたアイテムセットから、自然言語のルールを生成
          if (result && result.itemsets) {
              const ruleLines = []
              result.itemsets.forEach(itemset => {
                  // 2つ以上の要素が組み合わさっている有意義なセットのみ抽出
                  if (itemset.items.length >= 2) {
                      ruleLines.push(`・「${itemset.items.join("」と「")}」は同時に発生しやすい傾向があります (支持度: ${Math.round(itemset.support * 100)}%)`)
                  }
              })
              // 特徴的な上位10件程度に絞る
              rulesText = ruleLines.slice(-10).join("\n")
          }
      } catch (e) {
          console.error("Apriori analysis failed:", e)
      }

      return rulesText
  }

  /**
   * 長文テキストを句点や改行を目安に複数のチャンクに分割します。
   * ギャルゲー風のテキスト送りを実現するための機能です。
   */
  const splitTextIntoChunks = (text, maxSentences = 2) => {
      if (!text) return []
      
      // 改行で分割したものをベースに、句点等でさらに分割
      const rawLines = text.split('\n').map(l => l.trim()).filter(l => l)
      const chunks = []
      let currentChunk = ""
      let sentenceCount = 0

      rawLines.forEach(line => {
          // 「。！？!?」に続いてスペースがある箇所で分割。区切り文字自体は残す
          const sentences = line.match(/[^。！？!?]+[。！？!?]*(?:\s*)/g) || [line]
          
          sentences.forEach(sentence => {
              const s = sentence.trim()
              if (!s) return
              
              if (currentChunk.length > 0) {
                  currentChunk += "\n" + s
              } else {
                  currentChunk = s
              }
              sentenceCount++
              
              // 文の数が規定に達したか、文字数がある程度（例:80文字）を超えたらチャンクを区切る
              if (sentenceCount >= maxSentences || currentChunk.length > 80) {
                  chunks.push(currentChunk)
                  currentChunk = ""
                  sentenceCount = 0
              }
          })
      })
      
      if (currentChunk) {
          chunks.push(currentChunk)
      }
      
      return chunks.length > 0 ? chunks : [text]
  }

  /** * AIへメッセージを送信
   * LLMによる自由対話を行い、返答をノベルエンジンで表示します。
   */
  const sendChatMessage = async (message) => {
    if (!message.trim() || isChatLoading.value) return
    
    isChatLoading.value = true

    // ユーザーの発言をバックログ履歴に追加
    const timeStr = new Date().toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})
    chatHistory.value.push({ role: 'user', text: message, time: timeStr })

    try {
        // フロントエンド側で行動傾向ルールを抽出し、リクエストに含める
        const contextRules = await generateContextRules()

        const res = await fetch('/api/assistant/chat', {
            method: 'POST',
            headers: { 
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${localStorage.getItem('task_manager_token')}`
            },
            body: JSON.stringify({ 
                message,
                context_rules: contextRules
            })
        })
        
        if (res.ok) {
            const data = await res.json()
            
            // AIの応答をバックログ履歴に完全なテキストとして追加
            chatHistory.value.push({ role: 'assistant', text: data.response, time: new Date().toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'}) })

            // AIの応答をテキスト送りのために分割
            const textChunks = splitTextIntoChunks(data.response, 3)
            
            // 分割したチャンクを順次再生キューに積む
            const newQueue = textChunks.map((chunk, index) => ({
                character_image: data.character_image || 'normal', // 最初の判定結果の表情を維持
                text_template: chunk,
                sequence: index + 1
            }))

            currentSceneQueue.value = newQueue
            startScene()
        } else {
            const err = await res.json()
            throw new Error(err.error || 'Chat API Error')
        }
    } catch (e) {
        console.error("AI Chat failed:", e)
        // エラー時のフォールバック表示
        const errorMsg = "（通信エラーにより、うまくお返事ができないようです…）"
        currentText.value = errorMsg
        characterImage.value = 'worry'
        isPlaying.value = true
        chatHistory.value.push({ role: 'assistant', text: errorMsg, time: new Date().toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'}) })
    } finally {
        isChatLoading.value = false
    }
  }

  // --- Encyclopedia & Settings ---
  const toggleEncyclopedia = async () => {
      isEncyclopediaOpen.value = !isEncyclopediaOpen.value
      if (isEncyclopediaOpen.value) {
          await fetchEncyclopedia()
      }
  }

  const fetchEncyclopedia = async () => {
      try {
        const res = await fetch('/api/assistant/encyclopedia', {
            headers: { 'Authorization': `Bearer ${localStorage.getItem('task_manager_token')}` }
        })
        if (res.ok) {
            encyclopediaData.value = await res.json()
        }
      } catch (e) { console.error(e) }
  }

  const saveAssistantSettings = async (charId, bgId) => {
      try {
        const res = await fetch('/api/assistant/settings', {
            method: 'POST',
            headers: { 
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${localStorage.getItem('task_manager_token')}` 
            },
            body: JSON.stringify({ character_id: charId, background_id: bgId })
        })
        if (res.ok) {
            currentCharacterId.value = charId
            backgroundImage.value = bgId
        }
      } catch (e) { console.error(e) }
  }

  // --- Scenario Engine Logic ---
  const startScene = () => {
    if (currentSceneQueue.value.length === 0) return
    isPlaying.value = true
    currentDialogueIndex.value = 0
    loadDialogue(currentSceneQueue.value[0])
  }

  const nextDialogue = () => {
    currentDialogueIndex.value++
    if (currentDialogueIndex.value < currentSceneQueue.value.length) {
        loadDialogue(currentSceneQueue.value[currentDialogueIndex.value])
    } else {
        // 全セリフ終了
        isPlaying.value = false
        currentText.value = ''
        currentEffect.value = null
    }
  }

  const loadDialogue = (dialogue) => {
    if (!dialogue) return
    characterImage.value = dialogue.character_image
    
    // エフェクトの自動判定
    if (dialogue.character_image === 'surprise') playEffect('exclamation')
    else if (dialogue.character_image === 'wail') playEffect('sweat')
    else currentEffect.value = null

    currentText.value = dialogue.text_template || ''
  }

  const playEffect = (effectName) => {
      currentEffect.value = effectName
  }

  /** キャラクターをクリックした際のランダムな独り言 */
  const triggerRandomTalk = async () => {
    if (isPlaying.value) return
    try {
        const res = await fetch('/api/assistant/random-talk', {
            headers: { 'Authorization': `Bearer ${localStorage.getItem('task_manager_token')}` }
        })
        if (res.ok) {
            const pick = await res.json()
            if (pick && pick.text_template) {
                // 独り言もバックログに残す
                chatHistory.value.push({ role: 'assistant', text: pick.text_template, time: new Date().toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'}) })
                
                // 独り言も必要に応じて分割
                const textChunks = splitTextIntoChunks(pick.text_template, 3)
                const newQueue = textChunks.map((chunk, index) => ({
                    character_image: pick.character_image || 'normal',
                    text_template: chunk,
                    sequence: index + 1
                }))
                currentSceneQueue.value = newQueue
                startScene()
            }
        }
    } catch (e) { console.error(e) }
  }

  /** タスク完了時の通知（LLMがお祝いを生成） */
  const notifyTagComplete = async (tag) => {
      try {
        const res = await fetch('/api/assistant/check-tag-complete', {
            method: 'POST',
            headers: { 
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${localStorage.getItem('task_manager_token')}`
            },
            body: JSON.stringify({ tag })
        })
        if (res.ok) {
            const data = await res.json()
            if (data.is_complete) {
                hasNotification.value = true
                
                // お祝いメッセージも分割処理と履歴追加
                if (data.dialogues && data.dialogues.length > 0) {
                    const originalText = data.dialogues[0].text_template
                    chatHistory.value.push({ role: 'assistant', text: originalText, time: new Date().toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'}) })
                    
                    const textChunks = splitTextIntoChunks(originalText, 3)
                    const newQueue = textChunks.map((chunk, index) => ({
                        character_image: data.dialogues[0].character_image || 'smile',
                        text_template: chunk,
                        sequence: index + 1
                    }))
                    currentSceneQueue.value = newQueue
                    if (isOpen.value) startScene()
                }
            }
        }
    } catch (e) { console.error(e) }
  }

  /** 記念日イベントの再生 */
  const playAnniversary = async () => {
      try {
          const res = await fetch('/api/assistant/anniversary', {
              headers: { 'Authorization': `Bearer ${localStorage.getItem('task_manager_token')}` }
          })
          if (res.ok) {
              const dialogues = await res.json()
              if (dialogues && dialogues.length > 0) {
                  const originalText = dialogues[0].text_template
                  chatHistory.value.push({ role: 'assistant', text: originalText, time: new Date().toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'}) })

                  const textChunks = splitTextIntoChunks(originalText, 3)
                  const newQueue = textChunks.map((chunk, index) => ({
                      character_image: dialogues[0].character_image || 'smile',
                      text_template: chunk,
                      sequence: index + 1
                  }))
                  currentSceneQueue.value = newQueue
                  startScene()
              }
          }
      } catch (e) { console.error(e) }
  }

  return {
    isOpen, isMinimized, hasNotification, isChatLoading, isEncyclopediaOpen, encyclopediaData,
    isPlaying, currentCharacterId, characterImage, backgroundImage, currentEffect, currentText,
    chatHistory, // 公開
    initialize, checkDailyContext, toggleWindow, minimizeWindow, closeWindow,
    toggleEncyclopedia, fetchEncyclopedia, saveAssistantSettings,
    nextDialogue, triggerRandomTalk, notifyTagComplete,
    sendChatMessage, playDailyReport: checkDailyContext, playAnniversary
  }
})
