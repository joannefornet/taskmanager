import { defineStore } from 'pinia';
import { apiClient } from '@/api';
import { useAuthStore } from '@/stores/authStore';

/**
 * Task Store
 * アプリケーション全体のタスクデータ、フィルタ設定、UI状態を管理します。
 */
export const useTaskStore = defineStore('task', {
  state: () => ({
    // データソース
    tasks: [],
    links: [],
    settings: [],
    users: [],
    
    // UI状態
    loading: false,
    isLoaded: false, // データ読み込み完了フラグ（誤った上書き保存防止用）
    isTutorialOpen: false,
    isModalOpen: false,
    editingTask: null,
    
    // フィルタリング設定
    filters: {
      showDone: false,      // DONEタスクを表示するか
      onlyMyTasks: false,   // 自分のタスクのみ表示するか
      tags: [],             // タグによる絞り込み
      assignees: [],        // 担当者による絞り込み
      groups: [],           // グループによる絞り込み
      keyword: '',          // 検索キーワード
      doneRange: '1m'       // 完了タスクの表示期間 (1m, 3m, 6m, 1y, all)
    },
    
    // 振り返りデータキャッシュ
    currentReviews: []
  }),

  getters: {
    /**
     * データが空かどうかを判定します。
     * 未ロード時は「空ではない」とみなして、誤って空データを保存しないようにします。
     */
    isEmpty: (state) => {
        return state.isLoaded && state.tasks.length === 0;
    },

    /**
     * 現在のフィルタ設定に基づいてタスクを絞り込みます。
     * 習慣タスク (tag_role === 'habit') はカンバンボードから除外します。
     * DONE/WITHDRAWタスクに対しては、doneRangeに基づく期間フィルタも適用されます。
     */
    filteredTasks: (state) => {
      const authStore = useAuthStore();
      const myId = authStore.user?.user_id;
      if (!state.tasks) return [];

      // --- 期間フィルタ用の基準日を計算 ---
      let limitDate = null;
      if (state.filters.doneRange !== 'all') {
          const now = new Date();
          limitDate = new Date();
          // 時間を00:00:00にリセットして、日付のみで比較できるようにする
          limitDate.setHours(0, 0, 0, 0);
          
          // 設定値に応じて基準日を過去へずらす
          if (state.filters.doneRange === '1m') limitDate.setMonth(now.getMonth() - 1);
          else if (state.filters.doneRange === '3m') limitDate.setMonth(now.getMonth() - 3);
          else if (state.filters.doneRange === '6m') limitDate.setMonth(now.getMonth() - 6);
          else if (state.filters.doneRange === '1y') limitDate.setFullYear(now.getFullYear() - 1);
      }

      return state.tasks.filter(task => {
        // 習慣タスクはカンバンボードに表示しない
        if (task.tag_role === 'habit') return false;

        // タスクが完了または取り下げ状態か判定
        const isDone = task.status === 'done' || task.status === 'withdraw';
        
        // 1. DONE表示スイッチの判定
        // 表示OFFなら、完了タスクは問答無用で除外
        if (!state.filters.showDone && isDone) return false;

        // 2. 期間フィルタの適用 (完了タスクのみ)
        // タスクの開始日(start_date)が基準日(limitDate)より古い場合は除外
        if (isDone && limitDate) {
            // start_dateが存在する場合のみ判定 (未設定の場合は表示する仕様とする)
            if (task.start_date) {
                const taskDate = new Date(task.start_date);
                if (taskDate < limitDate) return false;
            }
        }

        // 3. 「自分のみ」フィルタ
        if (state.filters.onlyMyTasks && myId) {
            if (task.assignee_id !== myId) return false;
        }

        // 4. タグフィルタ
        if (state.filters.tags.length > 0 && !state.filters.tags.includes(task.tags)) return false;

        // 5. 担当者フィルタ
        if (state.filters.assignees.length > 0 && !state.filters.assignees.includes(task.assignee)) return false;

        // 6. グループフィルタ
        if (state.filters.groups.length > 0 && !state.filters.groups.includes(task.group)) return false;

        // 7. キーワード検索 (タスク名 or タグ)
        if (state.filters.keyword) {
            const lowerKeyword = state.filters.keyword.toLowerCase();
            const textMatch = (task.text || '').toLowerCase().includes(lowerKeyword);
            const tagMatch = (task.tags || '').includes(state.filters.keyword);
            if (!textMatch && !tagMatch) return false;
        }

        return true;
      });
    },

    /**
     * 習慣トラッカー用のタスクを取得します。
     * 習慣タスクは自分自身のもののみ表示します。
     */
    habitTasks: (state) => {
      const authStore = useAuthStore();
      const myId = authStore.user?.user_id;
      if (!state.tasks || !myId) return [];

      return state.tasks.filter(task => 
        task.tag_role === 'habit' && 
        task.assignee_id === myId && 
        !task.is_deleted
      ).sort((a, b) => (a.sort_order || 0) - (b.sort_order || 0));
    },

    // フィルタ用プルダウンに表示するユニークなリストを取得するゲッター (習慣タスクは除外)
    allTags: (state) => [...new Set(state.tasks.filter(t => t.tag_role !== 'habit').map(t => t.tags).filter(Boolean))],
    allAssignees: (state) => [...new Set(state.tasks.filter(t => t.tag_role !== 'habit').map(t => t.assignee).filter(Boolean))],
    allGroups: (state) => [...new Set(state.tasks.filter(t => t.tag_role !== 'habit').map(t => t.group).filter(Boolean))],
    
    // 全タスク名のリスト (入力補完用)
    allTaskTexts: (state) => [...new Set(state.tasks.map(t => t.text).filter(Boolean))],

    // ガントチャート用データ変換 (習慣タスクは除外)
    ganttData: (state) => {
      if (!state.tasks) return { data: [], links: [] };
      const tasksForGantt = state.tasks.filter(t => t.tag_role !== 'habit');
      return {
        data: tasksForGantt.map(t => ({
          ...t,
          id: t.id || Date.now(),
          text: t.text || '名称未設定',
          start_date: t.start_date ? t.start_date : null,
          duration: t.duration ? parseInt(t.duration) : 1,
          progress: t.progress ? parseFloat(t.progress) : 0,
          parent: t.parent || 0,
          open: true
        })),
        links: state.links || []
      };
    }
  },

  actions: {
    /** サーバーからデータを一括取得 */
    async fetchData() {
      this.loading = true;
      this.isLoaded = false;
      try {
        const data = await apiClient.getData();
        this.tasks = data.tasks || [];
        this.links = data.links || [];
        this.settings = data.settings || [];
        this.users = data.users || [];

        // 取得成功時にフラグを立てる
        this.isLoaded = true;

        // 初回起動時のチュートリアル表示判定
        if (this.isEmpty && !sessionStorage.getItem('tutorial_auto_shown')) {
            this.isTutorialOpen = true;
            sessionStorage.setItem('tutorial_auto_shown', 'true');
        }
      } catch (e) {
        console.error("Fetch error:", e);
      } finally {
        this.loading = false;
      }
    },

    openTutorial() { this.isTutorialOpen = true; },
    closeTutorial() { this.isTutorialOpen = false; },

    /** 全データを保存 (セーフガード付き) */
    async saveData() {
      // データ未ロード時の上書き防止
      if (!this.isLoaded) {
          console.warn("Save blocked: Data is not fully loaded yet.");
          return;
      }

      try {
        await apiClient.saveData({ tasks: this.tasks, links: this.links });
      } catch (e) {
        console.error("Save error:", e);
        throw e;
      }
    },

    /** 個別タスクの保存・更新 */
    async saveTask(taskData) {
      // 担当者IDから表示名を補完 (DB整合性のため)
      if (taskData.assignee_id) {
          const user = this.users.find(u => u.user_id === taskData.assignee_id);
          if (user) {
              taskData.assignee = user.display_name;
              // グループが未設定の場合は、ユーザーのdepartment(またはBase)を設定
              if (!taskData.group) {
                  taskData.group = user.department || '';
              }
          }
      } else {
          taskData.assignee = '';
          taskData.group = '';
      }
      
      const safeTaskData = {
          ...taskData,
          progress: taskData.progress !== undefined ? taskData.progress : 0,
          estimated_hours: taskData.estimated_hours !== undefined ? taskData.estimated_hours : 0,
          duration: taskData.duration || 1
      };
      
      const index = this.tasks.findIndex(t => t.id == safeTaskData.id);
      if (index !== -1) {
        this.tasks[index] = { ...this.tasks[index], ...safeTaskData };
      } else {
        if (!safeTaskData.id) safeTaskData.id = Date.now();
        // checklistの初期化を含める
        this.tasks.push({ ...safeTaskData, comments: [], daily_hours: [], checklist: [] });
      }
      
      await this.saveData();
      await this.fetchData(); // ID確定等のため再取得
      this.closeModal();
    },

    /**
     * 【追加】複数のタスクを一括作成・保存
     * 定期タスク生成などで使用します。
     * 引数: newTasks - 作成するタスクオブジェクトの配列
     */
    async batchCreateTasks(newTasks) {
        if (!newTasks || newTasks.length === 0) return;

        // 担当者情報の補完とID生成
        const tasksToAdd = newTasks.map(taskData => {
            if (taskData.assignee_id) {
                const user = this.users.find(u => u.user_id === taskData.assignee_id);
                if (user) {
                    taskData.assignee = user.display_name;
                    if (!taskData.group) {
                        taskData.group = user.department || '';
                    }
                }
            } else {
                taskData.assignee = '';
                taskData.group = '';
            }

            // IDがなければ生成 (一括生成時の重複を防ぐためランダム値を加算)
            if (!taskData.id) {
                taskData.id = Date.now() + Math.floor(Math.random() * 1000000);
            }

            return {
                ...taskData,
                progress: taskData.progress || 0,
                estimated_hours: taskData.estimated_hours || 0,
                duration: taskData.duration || 1,
                comments: [],
                daily_hours: [],
                checklist: []
            };
        });

        // ストアに追加
        this.tasks.push(...tasksToAdd);

        // サーバーへ保存
        await this.saveData();
        await this.fetchData(); // 整合性のため再取得
        this.closeModal();
    },

    /** タスクのステータス更新 */
    async updateTaskStatus(taskId, status) {
      const task = this.tasks.find(t => t.id == taskId);
      if (task && task.status !== status) {
        task.status = status;
        // ステータスに応じて進捗率を自動設定
        task.progress = status === 'done' ? 1 : (status === 'doing' ? 0.5 : 0);
        await this.saveData();
      }
    },

    /**
     * 複数のタスクの並び順とステータスを一括更新
     * カンバンボードの並び替えで使用します。
     */
    async updateTasksOrder(updatedTasks) {
        updatedTasks.forEach(updated => {
            const idx = this.tasks.findIndex(t => t.id == updated.id);
            if (idx !== -1) {
                // 部分更新 (status, sort_order等)
                this.tasks[idx] = { ...this.tasks[idx], ...updated };
            }
        });
        // サーバーへ保存 (this.tasks全体が送られるため、sort_orderも反映される)
        await this.saveData();
    },

    /** タスク削除 (API経由) */
    async deleteTask(taskId) {
        if (!confirm("本当に削除しますか？")) return;
        
        try {
            // 明示的なAPI呼び出しで論理削除を実行
            await apiClient.deleteTasks([taskId]);
            
            // ローカルステートを即時更新
            const index = this.tasks.findIndex(t => t.id == taskId);
            if (index !== -1) {
                this.tasks.splice(index, 1);
                this.links = this.links.filter(l => l.source != taskId && l.target != taskId);
            }
            
            // DBとの同期のために再取得
            await this.fetchData();
        } catch(e) {
            console.error("Delete task failed", e);
            alert("削除に失敗しました");
        }
    },

    /**
     * タスクの複製
     */
    async duplicateTask(taskId) {
        const originalTask = this.tasks.find(t => t.id == taskId);
        if (!originalTask) return;

        // オブジェクトのディープコピー
        const newTask = JSON.parse(JSON.stringify(originalTask));
        
        // 新規タスクとしてのプロパティ設定
        // IDを一意にするためランダム値を付与
        newTask.id = Date.now() + Math.floor(Math.random() * 100000);
        newTask.text = `${newTask.text} (コピー)`;
        newTask.status = 'todo'; // 複製時はTODOに戻す
        newTask.progress = 0;
        
        // 実績やコメントはリセット
        newTask.daily_hours = [];
        newTask.comments = [];
        newTask.is_locked = false;
        
        // ストアに追加して保存
        this.tasks.push(newTask);
        
        try {
            await this.saveData();
            await this.fetchData();
        } catch(e) {
            console.error("Duplicate failed", e);
            alert("複製の保存に失敗しました");
        }
    },

    /**
     * 複数タスクの一括削除 (API経由)
     */
    async deleteTasks(taskIds) {
        if (!taskIds || taskIds.length === 0) return;
        if (!confirm(`${taskIds.length}件のタスクを削除しますか？`)) return;

        try {
            // 明示的なAPI呼び出しで論理削除を実行
            await apiClient.deleteTasks(taskIds);

            // ローカルステートを即時更新
            this.tasks = this.tasks.filter(t => !taskIds.includes(t.id));
            this.links = this.links.filter(l => !taskIds.includes(l.source) && !taskIds.includes(l.target));
            
            // DBとの同期のために再取得
            await this.fetchData();
        } catch(e) {
            console.error("Bulk delete failed", e);
            alert("一括削除に失敗しました");
        }
    },

    openModal(task = null, defaults = {}) {
      if (task) {
        this.editingTask = JSON.parse(JSON.stringify(task));
        // 必須プロパティの初期化
        if (this.editingTask.progress === undefined) this.editingTask.progress = 0;
        if (this.editingTask.estimated_hours === undefined) this.editingTask.estimated_hours = 0;
        
        // 既存タスクにチェックリストがない場合、空配列で初期化
        if (!this.editingTask.checklist) this.editingTask.checklist = []; 

      } else {
        this.editingTask = {
          id: '', text: '', status: defaults.status || 'todo', priority: 'normal',
          assignee: '', assignee_id: null, group: '', tags: '', tag_role: 'child',
          start_date: new Date().toISOString().slice(0, 10), duration: 1, progress: 0,
          estimated_hours: 0, comments: [], daily_hours: [], process_name: '',
          parent: 0, is_locked: false, work_status: 'active',
          
          // 新規作成時のチェックリスト初期値
          checklist: []
        };
      }
      this.isModalOpen = true;
    },

    closeModal() {
      this.isModalOpen = false;
      this.editingTask = null;
    },

    // 振り返り(KPT)関連の操作
    async fetchReviews(tag) {
        try {
            this.currentReviews = await apiClient.getProjectReviews(tag);
        } catch (e) {
            console.error("Fetch reviews error", e);
            this.currentReviews = [];
        }
    },

    async saveReview(tag, processName, content) {
        try {
            await apiClient.saveProjectReview({ tag, process_name: processName, content });
            const idx = this.currentReviews.findIndex(r => r.tag === tag && r.process_name === processName);
            if (idx !== -1) {
                this.currentReviews[idx].content = content;
                this.currentReviews[idx].updated_at = new Date().toISOString();
            } else {
                this.currentReviews.push({ tag, process_name: processName, content, updated_at: new Date().toISOString() });
            }
        } catch (e) {
            console.error("Save review error", e);
            throw e;
        }
    },
    
    async addLink(link) {
      try {
        this.links.push(link);
        await this.saveData();
      } catch(e) { console.error(e); }
    },

    async deleteLink(linkId) {
      try {
        this.links = this.links.filter(l => l.id !== linkId);
        await this.saveData();
      } catch(e) { console.error(e); }
    }
  }
});
