<template>
  <div class="habit-glass-card p-3 h-100 d-flex flex-column position-relative overflow-hidden text-white" ref="panelRef">
    <div class="d-flex justify-content-between align-items-center mb-3 flex-shrink-0">
      <div class="d-flex align-items-center gap-2">
        <h5 class="m-0 fw-bold title-neon">HABIT TRACKER</h5>
      </div>
    </div>

    <div class="habit-list-wrapper custom-scrollbar flex-grow-1 overflow-auto pe-2" style="min-height: 0;">
      
      <div v-for="habit in habitsWithStreak" :key="habit.id" class="habit-item">
        <div class="d-flex align-items-center w-100 gap-3">
          
          <button 
            class="habit-check-btn flex-shrink-0" 
            :class="{'is-done': habit.isTodayDone}" 
            @click="handleToggleRecord(habit, $event)" 
            :title="habit.isTodayDone ? 'クリックで今日の記録を取り消す' : '記録する'"
          >
            <i class="bi" :class="habit.isTodayDone ? 'bi-check-lg' : 'bi-check2'"></i>
          </button>

          <span v-if="habit.tags" class="badge bg-secondary bg-opacity-50 text-light rounded-pill flex-shrink-0 fw-normal" style="font-size: 0.8rem;">
            {{ habit.tags }}
          </span>

          <div class="habit-title fw-bold text-truncate flex-grow-1" :title="habit.text">
            {{ habit.text }}
          </div>
          
          <div class="streak-text small d-flex align-items-center gap-1 flex-shrink-0 justify-content-end" :class="{'text-warning': habit.streak > 0, 'text-muted opacity-50': habit.streak === 0}" style="min-width: 60px;">
            <i class="bi" :class="habit.streak > 0 ? 'bi-fire' : 'bi-dash-circle'"></i>
            <span class="fw-bold fs-5">{{ habit.streak }}</span> 日
          </div>

          <div v-if="!habit.isTodayDone" class="input-group input-group-sm flex-shrink-0" style="width: 85px;" title="実行時間(h)">
            <span class="input-group-text bg-dark text-white-50 border-secondary px-2">
              <i class="bi bi-clock"></i>
            </span>
            <input type="number" class="form-control text-center bg-dark text-white border-secondary px-1" v-model.number="inputHours[habit.id]" step="0.5" min="0">
          </div>
          <div v-else class="flex-shrink-0 text-center" style="width: 85px;" title="本日は記録済み">
            <div class="badge bg-success bg-opacity-25 text-success border border-success w-100 py-2 d-flex align-items-center justify-content-center gap-1 shadow-sm">
              <i class="bi bi-check-circle-fill"></i> {{ habit.todayHours }}h
            </div>
          </div>

          <button class="btn btn-link text-white-50 p-0 delete-btn flex-shrink-0" @click="deleteHabit(habit.id)" title="削除">
            <i class="bi bi-x fs-4"></i>
          </button>

        </div>
      </div>

      <div v-if="habitsWithStreak.length === 0 && !isAdding" class="text-center text-white-50 mt-2 py-3 border border-secondary border-opacity-25 rounded border-dashed">
        <i class="bi bi-stars fs-2 d-block mb-2 opacity-50"></i>
        <p class="small mb-0">まだ習慣が登録されていません。<br>下のボタンから新しい習慣を始めましょう！</p>
      </div>

      <div v-if="!isAdding" class="mt-3 mb-2 text-center">
        <button class="btn btn-sm btn-outline-light rounded-pill px-4 opacity-75 add-hover-btn" @click="openAddForm">
          <i class="bi bi-plus-lg me-1"></i>新しい習慣を追加
        </button>
      </div>

      <div v-if="isAdding" class="add-form-area p-3 rounded mt-2 mb-2 border border-primary border-opacity-50 bg-darker shadow-sm">
        <h6 class="fw-bold small mb-3 text-primary"><i class="bi bi-plus-circle me-1"></i>新規登録</h6>
        
        <div class="mb-2">
          <label class="form-label x-small text-white-50 mb-1">どんな習慣を始めますか？ <span class="text-danger">*</span></label>
          <input type="text" class="form-control form-control-sm bg-dark text-white border-secondary" v-model="newHabitName" placeholder="習慣名（例: ギター練習、イラスト作成など）" ref="addInputRef" @keyup.enter="saveNewHabit">
        </div>
        
        <div class="mb-3">
          <label class="form-label x-small text-white-50 mb-1">ジャンルやカテゴリ (任意)</label>
          <input type="text" class="form-control form-control-sm bg-dark text-white border-secondary" v-model="newHabitTag" placeholder="タグ（例: 音楽、スキルアップなど）" @keyup.enter="saveNewHabit">
        </div>
        
        <div class="d-flex justify-content-end gap-2">
          <button class="btn btn-sm btn-outline-light" @click="isAdding = false">キャンセル</button>
          <button class="btn btn-sm btn-primary fw-bold px-3" @click="saveNewHabit" :disabled="!newHabitName.trim()">登録する</button>
        </div>
      </div>
    </div>

    <div class="particle-container" ref="particleContainer"></div>

    <Teleport to="body">
      <div v-if="showPastDialog" class="modal-backdrop fade show" style="z-index: 2000;"></div>
      <div v-if="showPastDialog" class="modal fade show d-block" tabindex="-1" style="z-index: 2050;" @click.self="cancelPastDialog">
        <div class="modal-dialog modal-dialog-centered modal-sm">
          <div class="modal-content bg-dark text-white shadow-lg border-secondary">
            <div class="modal-header border-bottom-0 pb-0">
              <h6 class="modal-title fw-bold"><i class="bi bi-info-circle text-warning me-2"></i>確認</h6>
            </div>
            <div class="modal-body py-3 small">
              <p>昨日の記録がありません。</p>
              <p class="mb-0 text-info">これは本日の実績として記録しますか？</p>
            </div>
            <div class="modal-footer border-top-0 d-flex justify-content-between pt-0">
              <button type="button" class="btn btn-sm btn-outline-light" @click="openDateSelector">いいえ（日付選択）</button>
              <button type="button" class="btn btn-sm btn-primary fw-bold px-3" @click="confirmTodayRecord">はい（今日）</button>
            </div>

            <div v-if="isSelectingDate" class="p-3 border-top border-secondary bg-darker">
              <label class="form-label x-small text-white-50 mb-1">記録する日付を選択してください</label>
              <div class="input-group input-group-sm mb-2">
                <input type="date" class="form-control bg-dark text-white border-secondary" v-model="selectedPastDate" :max="todayStr">
              </div>
              <div class="text-end">
                <button class="btn btn-sm btn-success fw-bold px-3" @click="confirmPastRecord">この日で記録</button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<script setup>
import { ref, computed, nextTick } from 'vue';
import { useTaskStore } from '@/stores/taskStore';
import { useAuthStore } from '@/stores/authStore';

const taskStore = useTaskStore();
const authStore = useAuthStore();
const panelRef = ref(null);
const particleContainer = ref(null);

// --- 状態管理 ---
const isAdding = ref(false);
const newHabitName = ref('');
const newHabitTag = ref('');
const addInputRef = ref(null);

// 各習慣の入力時間管理用
const inputHours = ref({});

// ダイアログ状態管理
const showPastDialog = ref(false);
const isSelectingDate = ref(false);
const selectedPastDate = ref('');
const pendingHabit = ref(null);
const pendingHours = ref(0);
const pendingEvent = ref(null);

const todayStr = new Date().toISOString().split('T')[0];

// --- 習慣データの整形とストリーク計算 ---
const habitsWithStreak = computed(() => {
  const habits = taskStore.habitTasks;
  const today = new Date(todayStr);

  return habits.map(habit => {
    let streak = 0;
    let isTodayDone = false;
    let hasYesterday = false;
    let todayHours = 0;
    
    // 入力値の初期化（未設定なら0.5）
    if (inputHours.value[habit.id] === undefined) {
      inputHours.value[habit.id] = 0.5;
    }

    if (habit.daily_hours && habit.daily_hours.length > 0) {
      // 日付の降順（新しい順）にソートして重複を排除した日付リストを作成
      const sortedDates = [...new Set(habit.daily_hours.map(h => h.date))].sort((a, b) => b.localeCompare(a));
      
      // 今日の記録があるかチェック
      const todayLog = habit.daily_hours.find(h => h.date === todayStr);
      if (todayLog) {
        isTodayDone = true;
        todayHours = todayLog.hours;
      }

      if (sortedDates.length > 0) {
        let currentDate = new Date(sortedDates[0]);

        // ストリーク計算
        const diffDaysFromToday = Math.floor((today - currentDate) / (1000 * 60 * 60 * 24));
        
        if (diffDaysFromToday === 1) {
            hasYesterday = true;
        }

        if (diffDaysFromToday <= 1) {
          streak = 1;
          for (let i = 1; i < sortedDates.length; i++) {
            const prevDate = new Date(sortedDates[i]);
            const diff = Math.floor((currentDate - prevDate) / (1000 * 60 * 60 * 24));
            
            if (diff === 1) {
              streak++;
              currentDate = prevDate;
            } else {
              break;
            }
          }
        }
      }
    }

    return {
      ...habit,
      streak,
      isTodayDone,
      todayHours,
      hasYesterday
    };
  });
});

// --- アクション ---

const openAddForm = () => {
  isAdding.value = true;
  newHabitName.value = '';
  newHabitTag.value = '';
  nextTick(() => {
    if (addInputRef.value) addInputRef.value.focus();
    const wrapper = document.querySelector('.habit-list-wrapper');
    if (wrapper) wrapper.scrollTop = wrapper.scrollHeight;
  });
};

const saveNewHabit = async () => {
  if (!newHabitName.value.trim() || !authStore.user) return;

  const newHabit = {
    id: Date.now(),
    text: newHabitName.value.trim(),
    tags: newHabitTag.value.trim(),
    tag_role: 'habit',
    status: 'doing', 
    assignee_id: authStore.user.user_id,
    assignee: authStore.user.display_name,
    group: authStore.user.base_name || '',
    daily_hours: [],
    checklist: [],
    comments: [],
    progress: 0,
    estimated_hours: 0,
    duration: 1,
    is_deleted: false
  };

  try {
    taskStore.tasks.push(newHabit);
    await taskStore.saveData();
    isAdding.value = false;
  } catch (e) {
    alert("作成に失敗しました");
  }
};

const deleteHabit = async (id) => {
  if (!confirm("この習慣を削除しますか？（実績も消えます）")) return;
  try {
    await taskStore.deleteTasks([id]);
  } catch (e) {
    alert("削除に失敗しました");
  }
};

// 記録ボタン（トグル）押下時の処理
const handleToggleRecord = async (habit, event) => {
  // 既に今日の記録がある場合は取り消し処理
  if (habit.isTodayDone) {
    if (!confirm("今日の記録を取り消しますか？")) return;
    
    // 今日の日付の記録を除外する
    const logs = habit.daily_hours.filter(l => l.date !== todayStr);
    const updatedHabit = { ...habit, daily_hours: logs };
    
    try {
      await taskStore.saveTask(updatedHabit);
    } catch (e) {
      alert("取り消しに失敗しました");
    }
    return;
  }

  // 記録がない場合は新規追加処理
  const hours = parseFloat(inputHours.value[habit.id]);
  if (isNaN(hours) || hours <= 0) {
    alert("有効な時間を入力してください");
    return;
  }

  pendingHabit.value = habit;
  pendingHours.value = hours;
  pendingEvent.value = event; 

  const hasAnyRecord = habit.daily_hours && habit.daily_hours.length > 0;
  
  if (hasAnyRecord && !habit.hasYesterday) {
    showPastDialog.value = true;
    isSelectingDate.value = false;
    
    const sortedDates = [...new Set(habit.daily_hours.map(h => h.date))].sort((a, b) => b.localeCompare(a));
    const lastDate = new Date(sortedDates[0]);
    lastDate.setDate(lastDate.getDate() + 1);
    selectedPastDate.value = lastDate.toISOString().split('T')[0];
  } else {
    executeRecord(todayStr);
  }
};

// ダイアログ：はい（今日）
const confirmTodayRecord = () => {
  executeRecord(todayStr);
  closePastDialog();
};

// ダイアログ：いいえ（日付選択）
const openDateSelector = () => {
  isSelectingDate.value = true;
};

// ダイアログ：日付選択して記録
const confirmPastRecord = () => {
  if (!selectedPastDate.value) {
    alert("日付を選択してください");
    return;
  }
  executeRecord(selectedPastDate.value);
  closePastDialog();
};

const closePastDialog = () => {
  showPastDialog.value = false;
  isSelectingDate.value = false;
  pendingHabit.value = null;
  pendingEvent.value = null;
};

const cancelPastDialog = () => {
  closePastDialog();
};

// 実績をStore(DB)に保存し、エフェクトを発火させる実処理
const executeRecord = async (dateStr) => {
  if (!pendingHabit.value) return;
  const habit = pendingHabit.value;
  const hours = pendingHours.value;
  const event = pendingEvent.value;

  const logs = [...(habit.daily_hours || [])];
  const idx = logs.findIndex(l => l.date === dateStr);
  
  if (idx !== -1) {
    logs[idx].hours = Math.round((parseFloat(logs[idx].hours) + hours) * 10) / 10;
  } else {
    logs.push({ date: dateStr, hours: Math.round(hours * 10) / 10 });
    logs.sort((a, b) => a.date.localeCompare(b.date));
  }

  const updatedHabit = { ...habit, daily_hours: logs };
  
  try {
    await taskStore.saveTask(updatedHabit);
    
    // ダイアログ経由で過去日付を記録した場合はエフェクトをスキップしてもよいが、
    // 達成感のためにそのまま発火させる
    if (event) {
      triggerConfetti(event.clientX, event.clientY);
    }
  } catch (e) {
    alert("記録に失敗しました");
  }
};

// --- 祝福エフェクト (パーティクル) の実装 ---
const triggerConfetti = (clientX, clientY) => {
  if (!particleContainer.value) return;

  const rect = particleContainer.value.getBoundingClientRect();
  const x = clientX - rect.left;
  const y = clientY - rect.top;

  const colors = ['#ffcfdf', '#fefdca', '#e0f9b5', '#a5dee5', '#ff9a9e', '#ffd700'];
  const particleCount = 25;

  for (let i = 0; i < particleCount; i++) {
    const particle = document.createElement('div');
    particle.className = 'confetti-particle';
    
    particle.style.backgroundColor = colors[Math.floor(Math.random() * colors.length)];
    const size = Math.random() * 7 + 5;
    particle.style.width = `${size}px`;
    particle.style.height = `${size}px`;
    particle.style.left = `${x}px`;
    particle.style.top = `${y}px`;

    const angle = Math.random() * Math.PI * 2;
    const velocity = Math.random() * 70 + 40;
    const tx = Math.cos(angle) * velocity;
    const ty = Math.sin(angle) * velocity - 40; 

    particle.style.setProperty('--tx', `${tx}px`);
    particle.style.setProperty('--ty', `${ty}px`);

    particleContainer.value.appendChild(particle);

    setTimeout(() => {
      if (particle.parentNode) {
        particle.parentNode.removeChild(particle);
      }
    }, 800);
  }
};
</script>

<style scoped>
.habit-glass-card {
  background: linear-gradient(145deg, rgba(30, 35, 50, 0.9), rgba(45, 55, 72, 0.8));
  backdrop-filter: blur(20px);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 24px;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
}

.title-neon {
  letter-spacing: 1px;
  color: #fff;
}

.habit-list-wrapper {
  position: relative;
  overflow-y: auto;
}

.custom-scrollbar::-webkit-scrollbar { width: 5px; }
.custom-scrollbar::-webkit-scrollbar-thumb { background-color: rgba(255,255,255,0.15); border-radius: 10px; }

.habit-item {
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.05);
  padding: 12px 14px;
  border-radius: 16px;
  margin-bottom: 10px;
  transition: transform 0.2s, background 0.2s;
}
.habit-item:hover {
  background: rgba(255, 255, 255, 0.08);
  transform: translateX(2px);
}

.habit-title {
  font-size: 1.5rem; /* サイズを大きく強調 */
}

.streak-text {
  font-family: 'Orbitron', monospace, sans-serif;
  letter-spacing: 0.5px;
}

/* 新しい完了ボタンのデザイン */
.habit-check-btn {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  border: 2px solid rgba(255, 255, 255, 0.3);
  background: rgba(255, 255, 255, 0.05);
  color: rgba(255, 255, 255, 0.3);
  font-size: 1.8rem;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1);
  padding: 0;
  box-shadow: inset 0 2px 5px rgba(0,0,0,0.2);
}
.habit-check-btn:hover:not(.is-done) {
  border-color: #4ade80; /* 淡いグリーン */
  color: #4ade80;
  background: rgba(74, 222, 128, 0.1);
  transform: scale(1.1);
  box-shadow: 0 0 15px rgba(74, 222, 128, 0.4);
}
.habit-check-btn.is-done {
  background: linear-gradient(135deg, #4ade80, #22c55e);
  border-color: transparent;
  color: white;
  transform: scale(1);
  box-shadow: 0 4px 15px rgba(34, 197, 94, 0.5);
}
/* 完了状態のホバー時 (取り消し可能であることを示す) */
.habit-check-btn.is-done:hover {
  background: linear-gradient(135deg, #ef4444, #dc2626); /* 赤系に変更 */
  box-shadow: 0 4px 15px rgba(220, 38, 38, 0.5);
}
.habit-check-btn.is-done:hover i::before {
  content: "\F62A"; /* bi-x-lg のアイコンコードに変更 (取り消しを示す×マーク) */
}

.habit-check-btn i {
  line-height: 1;
}

.delete-btn {
  transition: color 0.2s;
}
.delete-btn:hover {
  color: #ff5252 !important;
}

.add-hover-btn {
  transition: all 0.2s;
}
.add-hover-btn:hover {
  transform: translateY(-2px);
  opacity: 1 !important;
  background: rgba(255, 255, 255, 0.1);
}

.x-small { font-size: 0.7rem; }
.border-dashed { border-style: dashed !important; }
.bg-darker { background-color: #1a1e29 !important; }

/* パーティクルエフェクト用スタイル */
.particle-container {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  pointer-events: none; /* マウスイベントを邪魔しない */
  z-index: 100;
  overflow: hidden;
}

:deep(.confetti-particle) {
  position: absolute;
  border-radius: 50%;
  opacity: 1;
  animation: pop 0.8s cubic-bezier(0.25, 1, 0.5, 1) forwards;
}

@keyframes pop {
  0% {
    transform: translate(0, 0) scale(1);
    opacity: 1;
  }
  100% {
    transform: translate(var(--tx), var(--ty)) scale(0);
    opacity: 0;
  }
}
</style>
