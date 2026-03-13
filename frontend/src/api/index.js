/**
 * Task Manager API Client
 * バックエンド（Flask）との通信を一括管理します。
 */

const API_BASE = '/api';

const getHeaders = (isMultipart = false) => {
    const headers = {};
    if (!isMultipart) {
        headers['Content-Type'] = 'application/json';
    }
    const token = localStorage.getItem('task_manager_token');
    if (token) headers['Authorization'] = `Bearer ${token}`;

    // 【追加】ユーザーIDヘッダー (デバッグおよびバックエンド互換性のため)
    // ログイン中のユーザーIDをヘッダーに含めることで、サーバー側での特定やログ追跡を容易にします。
    const userRaw = localStorage.getItem('task_manager_user');
    if (userRaw) {
        try {
            const user = JSON.parse(userRaw);
            const uid = user?.user_id ?? user?.id;
            if (uid) headers['X-User-Id'] = uid;
        } catch (e) {
            console.error("User parsing error", e);
        }
    }

    return headers;
};

const handleResponse = async (res) => {
    if (res.status === 401) {
        // 401 Unauthorized エラー時はログを出力し、ログイン画面へリダイレクト
        console.error("Unauthorized access (401). Redirecting to login.");
        localStorage.removeItem('task_manager_user');
        localStorage.removeItem('task_manager_token');
        window.location.href = '/login'; 
        throw new Error('Unauthorized');
    }
    if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.error || 'API Request failed');
    }
    return res.json();
};

export const apiClient = {
  // --- プロフィール関連 ---
  async getProfile() {
    const res = await fetch(`${API_BASE}/profile`, { method: 'GET', headers: getHeaders() });
    return handleResponse(res);
  },
  async updateProfile(formData) {
    const res = await fetch(`${API_BASE}/profile`, { 
        method: 'POST', 
        headers: getHeaders(true), 
        body: formData 
    });
    return handleResponse(res);
  },
  async changePassword(currentPassword, newPassword) {
    const res = await fetch(`${API_BASE}/profile/password`, {
        method: 'POST',
        headers: getHeaders(),
        body: JSON.stringify({ current_password: currentPassword, new_password: newPassword })
    });
    return handleResponse(res);
  },

  // --- 基本データ操作 ---
  async getData() {
    const res = await fetch(`${API_BASE}/data`, { method: 'GET', headers: getHeaders() });
    return handleResponse(res);
  },
  async saveData(data) {
    const res = await fetch(`${API_BASE}/data`, { method: 'POST', headers: getHeaders(), body: JSON.stringify(data) });
    return handleResponse(res);
  },
  async updateSchedule(payload) {
    const res = await fetch(`${API_BASE}/schedule`, { method: 'POST', headers: getHeaders(), body: JSON.stringify(payload) });
    return handleResponse(res);
  },
  // 【追加】タスクの論理削除
  async deleteTasks(taskIds) {
    const res = await fetch(`${API_BASE}/tasks/delete`, {
        method: 'POST',
        headers: getHeaders(),
        body: JSON.stringify({ task_ids: taskIds })
    });
    return handleResponse(res);
  },

  // --- 祝日 & ダッシュボード ---
  async getHolidays() {
    const res = await fetch(`${API_BASE}/holidays`, { method: 'GET', headers: getHeaders() });
    return handleResponse(res);
  },
  async getWeather(cityCode = '130000') {
    const params = new URLSearchParams({ code: cityCode });
    const res = await fetch(`${API_BASE}/dashboard/weather?${params}`, { method: 'GET', headers: getHeaders() });
    return handleResponse(res);
  },
  async getWeatherOverview(cityCode = '130000') {
    const params = new URLSearchParams({ code: cityCode });
    const res = await fetch(`${API_BASE}/dashboard/weather/overview?${params}`, { method: 'GET', headers: getHeaders() });
    return handleResponse(res);
  },
  async getStockList(symbols) {
    const params = new URLSearchParams({ symbols: symbols.join(',') });
    const res = await fetch(`${API_BASE}/dashboard/stocks?${params}`, { method: 'GET', headers: getHeaders() });
    return handleResponse(res);
  },
  async getStockHistory(symbol, period = '1mo') {
    const params = new URLSearchParams({ symbol, period });
    const res = await fetch(`${API_BASE}/dashboard/stocks/history?${params}`, { method: 'GET', headers: getHeaders() });
    return handleResponse(res);
  },

  // --- ユーザー管理 (Admin用) ---
  async getUsers() {
    const res = await fetch(`${API_BASE}/users`, { method: 'GET', headers: getHeaders() });
    return handleResponse(res);
  },
  async addUser(userData) {
    const res = await fetch(`${API_BASE}/users`, { method: 'POST', headers: getHeaders(), body: JSON.stringify(userData) });
    return handleResponse(res);
  },
  async deleteUser(userId) {
    const res = await fetch(`${API_BASE}/users/${userId}`, { method: 'DELETE', headers: getHeaders() });
    return handleResponse(res);
  },

  // --- 支出管理 ---
  async getExpenditures() {
    const res = await fetch(`${API_BASE}/expenditures`, { method: 'GET', headers: getHeaders() });
    return handleResponse(res);
  },
  async addExpenditure(data) {
    const res = await fetch(`${API_BASE}/expenditures`, { method: 'POST', headers: getHeaders(), body: JSON.stringify(data) });
    return handleResponse(res);
  },
  async updateExpenditure(id, data) {
      // 支出管理側で実装が必要な場合に使用
  },
  async deleteExpenditure(id) {
      const params = new URLSearchParams({ id });
      const res = await fetch(`${API_BASE}/expenditures?${params}`, { method: 'DELETE', headers: getHeaders() });
      return handleResponse(res);
  },

  // --- プロジェクト振り返り ---
  async getProjectReviews(tag) {
    const params = new URLSearchParams({ tag });
    const res = await fetch(`${API_BASE}/reviews?${params}`, { method: 'GET', headers: getHeaders() });
    return handleResponse(res);
  },
  async saveProjectReview(data) {
    const res = await fetch(`${API_BASE}/reviews`, { method: 'POST', headers: getHeaders(), body: JSON.stringify(data) });
    return handleResponse(res);
  },

  // --- ツールデータ & ポモドーロ ---
  async getPomodoroTemplates() {
    const res = await fetch(`${API_BASE}/pomodoro/templates`, { method: 'GET', headers: getHeaders() });
    return handleResponse(res);
  },
  async addPomodoroTemplate(name, sequence) {
    const res = await fetch(`${API_BASE}/pomodoro/templates`, { method: 'POST', headers: getHeaders(), body: JSON.stringify({ name, sequence }) });
    return handleResponse(res);
  },
  async deletePomodoroTemplate(id) {
    const params = new URLSearchParams({ id });
    const res = await fetch(`${API_BASE}/pomodoro/templates?${params}`, { method: 'DELETE', headers: getHeaders() });
    return handleResponse(res);
  },
  async getMemos(query = '') {
    const params = new URLSearchParams();
    if (query) params.append('q', query);
    const res = await fetch(`${API_BASE}/memos?${params}`, { method: 'GET', headers: getHeaders() });
    return handleResponse(res);
  },
  async saveMemo(title, content, id = null) {
    const res = await fetch(`${API_BASE}/memos`, { method: 'POST', headers: getHeaders(), body: JSON.stringify({ title, content, id }) });
    return handleResponse(res);
  },
  async getToolData(toolType) {
    const res = await fetch(`${API_BASE}/tools/${toolType}`, { method: 'GET', headers: getHeaders() });
    return handleResponse(res);
  },
  async saveToolData(toolType, content) {
    const res = await fetch(`${API_BASE}/tools/${toolType}`, { method: 'POST', headers: getHeaders(), body: JSON.stringify({ content }) });
    return handleResponse(res);
  },
  
  // --- カレンダーイベント ---
  async getCalendarEvents() {
    const res = await fetch(`${API_BASE}/calendar/events`, { method: 'GET', headers: getHeaders() });
    return handleResponse(res);
  },
  async saveCalendarEvent(eventData) {
    const res = await fetch(`${API_BASE}/calendar/events`, { method: 'POST', headers: getHeaders(), body: JSON.stringify(eventData) });
    return handleResponse(res);
  },
  async deleteCalendarEvent(id) {
    const params = new URLSearchParams({ id });
    const res = await fetch(`${API_BASE}/calendar/events?${params}`, { method: 'DELETE', headers: getHeaders() });
    return handleResponse(res);
  },

  // --- フレンド機能 ---
  async searchUsers(query) {
    const params = new URLSearchParams({ q: query });
    const res = await fetch(`${API_BASE}/friends/search?${params}`, { method: 'GET', headers: getHeaders() });
    return handleResponse(res);
  },
  async getFriends() {
    const res = await fetch(`${API_BASE}/friends`, { method: 'GET', headers: getHeaders() });
    return handleResponse(res);
  },
  async getFriendRequests() {
    const res = await fetch(`${API_BASE}/friends/requests`, { method: 'GET', headers: getHeaders() });
    return handleResponse(res);
  },
  // 【追加】送信済みフレンドリクエストの取得
  async getOutgoingRequests() {
    const res = await fetch(`${API_BASE}/friends/requests/outgoing`, { method: 'GET', headers: getHeaders() });
    return handleResponse(res);
  },
  async sendFriendRequest(targetId) {
    const res = await fetch(`${API_BASE}/friends/request`, { 
        method: 'POST', 
        headers: getHeaders(), 
        body: JSON.stringify({ target_id: targetId }) 
    });
    return handleResponse(res);
  },
  async acceptFriendRequest(requesterId) {
    const res = await fetch(`${API_BASE}/friends/accept`, { 
        method: 'POST', 
        headers: getHeaders(), 
        body: JSON.stringify({ requester_id: requesterId }) 
    });
    return handleResponse(res);
  },

  // --- チャット機能 ---
  async searchChatUsers(query) {
    const params = new URLSearchParams({ q: query });
    const res = await fetch(`${API_BASE}/chat/search?${params}`, { method: 'GET', headers: getHeaders() });
    return handleResponse(res);
  },

  // --- グループ機能 (Base / Tent) ---
  async createGroup(formData) {
    const res = await fetch(`${API_BASE}/groups`, {
        method: 'POST',
        headers: getHeaders(true),
        body: formData
    });
    return handleResponse(res);
  },
  async updateGroup(groupId, formData) {
    const res = await fetch(`${API_BASE}/groups/${groupId}`, {
        method: 'PUT',
        headers: getHeaders(true),
        body: formData
    });
    return handleResponse(res);
  },
  async deleteGroup(groupId) {
    const res = await fetch(`${API_BASE}/groups/${groupId}`, { method: 'DELETE', headers: getHeaders() });
    return handleResponse(res);
  },
  async getGroup(groupId) {
    const res = await fetch(`${API_BASE}/groups/${groupId}`, { method: 'GET', headers: getHeaders() });
    return handleResponse(res);
  },
  async getMyGroups() {
    const res = await fetch(`${API_BASE}/groups/me`, { method: 'GET', headers: getHeaders() });
    return handleResponse(res);
  },
  async searchGroups(query, type = '') {
    const params = new URLSearchParams();
    if (query) params.append('q', query);
    if (type) params.append('type', type);
    const res = await fetch(`${API_BASE}/groups/search?${params}`, { method: 'GET', headers: getHeaders() });
    return handleResponse(res);
  },
  async joinTent(groupId) {
    const res = await fetch(`${API_BASE}/groups/${groupId}/join`, { method: 'POST', headers: getHeaders() });
    return handleResponse(res);
  },
  async requestJoinBase(groupId) {
    const res = await fetch(`${API_BASE}/groups/${groupId}/request`, { method: 'POST', headers: getHeaders() });
    return handleResponse(res);
  },
  async getGroupMembers(groupId) {
    const res = await fetch(`${API_BASE}/groups/${groupId}/members`, { method: 'GET', headers: getHeaders() });
    return handleResponse(res);
  },
  async removeMember(groupId, targetUserId) {
    const res = await fetch(`${API_BASE}/groups/${groupId}/members/${targetUserId}`, { method: 'DELETE', headers: getHeaders() });
    return handleResponse(res);
  },
  async updateMemberRole(groupId, targetUserId, roleLevel, customTitle) {
    const res = await fetch(`${API_BASE}/groups/${groupId}/members/${targetUserId}`, {
        method: 'PUT',
        headers: getHeaders(),
        body: JSON.stringify({ role_level: roleLevel, custom_title: customTitle })
    });
    return handleResponse(res);
  },
  async getGroupRequests(groupId) {
    const res = await fetch(`${API_BASE}/groups/${groupId}/requests`, { method: 'GET', headers: getHeaders() });
    return handleResponse(res);
  },
  async handleGroupRequest(groupId, requestId, action) {
    const res = await fetch(`${API_BASE}/groups/${groupId}/requests/${requestId}`, {
        method: 'POST',
        headers: getHeaders(),
        body: JSON.stringify({ action }) // 'approve' or 'reject'
    });
    return handleResponse(res);
  }
};
