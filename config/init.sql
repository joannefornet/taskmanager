-- =============================================================================
-- Task Manager Database Schema Initialization
-- =============================================================================
-- 概要:
-- タスク管理、ユーザー設定、ゲーミフィケーション、およびAIアシスタント機能に
-- 必要な全テーブルを定義します。
--
-- データベース: PostgreSQL
-- 文字コード: UTF-8 (推奨)
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 1. Users Table (ユーザー管理)
-- -----------------------------------------------------------------------------
-- アプリケーションのユーザー情報を管理します。
-- tier: 権限レベル (1:Admin, 4:General)
-- visibility: デフォルトの公開範囲 (public, internal, private)
CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,       -- ログインID (一意)
    display_name TEXT NOT NULL,     -- 表示名
    department TEXT,                -- 所属 (部署・チーム名) ※廃止予定 (groupsテーブルのBaseへ移行)
    password_hash TEXT NOT NULL,    -- ハッシュ化されたパスワード
    bio TEXT,                       -- 自己紹介文
    icon_path TEXT,                 -- アイコン画像のファイルパス (uploads/...)
    tier INTEGER DEFAULT 4,         -- 権限ランク (小さいほど強い権限)
    visibility TEXT DEFAULT 'public' -- 公開設定
);

-- -----------------------------------------------------------------------------
-- 1-2. Groups Table (Base / Tent 管理) [新規追加]
-- -----------------------------------------------------------------------------
-- Base(主所属)とTent(複数所属可能なコミュニティ)を管理します。
CREATE TABLE IF NOT EXISTS groups (
    id TEXT PRIMARY KEY,            -- グループID (UUID等)
    name TEXT NOT NULL,             -- グループ名
    group_type TEXT NOT NULL,       -- 'base' または 'tent'
    description TEXT,               -- グループの説明
    icon_path TEXT,                 -- アイコン画像のパス
    header_path TEXT,               -- ヘッダー画像のパス
    visibility TEXT DEFAULT 'public', -- 'public' または 'private'
    created_by TEXT NOT NULL,       -- 作成者ユーザーID
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- グループ所属と権限の管理
CREATE TABLE IF NOT EXISTS group_members (
    group_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    role_level INTEGER DEFAULT 0,   -- 0: 一般, 1: 招待可, 2: 編集可, 3: 管理者
    custom_title TEXT,              -- カスタム役職名（Tent用）
    joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (group_id, user_id),
    FOREIGN KEY (group_id) REFERENCES groups(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- Base入会申請用の管理テーブル
CREATE TABLE IF NOT EXISTS group_requests (
    id SERIAL PRIMARY KEY,
    group_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    status TEXT DEFAULT 'pending',  -- 'pending', 'approved', 'rejected'
    requested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (group_id) REFERENCES groups(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    UNIQUE (group_id, user_id)      -- 同一グループへの重複申請を防止
);

-- -----------------------------------------------------------------------------
-- 2. Tasks Table (タスク管理)
-- -----------------------------------------------------------------------------
-- タスクの基本情報、進捗、スケジュール、詳細データを管理するコアテーブルです。
CREATE TABLE IF NOT EXISTS tasks (
    id BIGINT PRIMARY KEY,          -- タスクID (タイムスタンプ等で生成される一意な数値)
    text TEXT NOT NULL,             -- タスク名
    status TEXT DEFAULT 'todo',     -- 状態 ('todo', 'doing', 'done', 'withdraw')
    priority TEXT DEFAULT 'normal', -- 優先度 ('high', 'normal', 'low')
    assignee_id TEXT,               -- 担当者ID (users.user_id)
    tags TEXT,                      -- プロジェクトタグ (カンマ区切り等はアプリ側で制御)
    tag_role TEXT DEFAULT 'child',  -- ガントチャートでの役割 ('parent', 'child')
    start_date DATE,                -- 開始予定日
    duration INTEGER,               -- 所要日数
    progress REAL DEFAULT 0,        -- 進捗率 (0.0 〜 1.0)
    parent BIGINT DEFAULT 0,        -- 親タスクID (WBS階層用)
    comments TEXT,                  -- コメント履歴 (JSON文字列)
    daily_hours TEXT,               -- 日次工数ログ (JSON文字列: [{"date":..., "hours":...}])
    checklist TEXT,                 -- チェックリスト (JSON文字列)
    process_order INTEGER DEFAULT 0,-- 工程順序 (ソート用)
    process_name TEXT,              -- 工程名 (要件定義, 実装, テストなど)
    estimated_hours REAL DEFAULT 0, -- 見積工数 (h)
    is_locked INTEGER DEFAULT 0,    -- 1: 自動スケジュール計算から除外 (日程固定)
    is_deleted BOOLEAN DEFAULT FALSE, -- 論理削除フラグ
    work_status TEXT DEFAULT 'active',-- 作業状態 ('active', 'pending', 'waiting')
    sort_order INTEGER DEFAULT 0,   -- カンバン等での表示順
    visibility TEXT                 -- タスク個別の公開設定 (nullならユーザー設定継承)
);

-- 高速化のためのインデックス
CREATE INDEX IF NOT EXISTS idx_tasks_assignee_id ON tasks(assignee_id);
CREATE INDEX IF NOT EXISTS idx_tasks_tags ON tasks(tags);
CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_is_deleted ON tasks(is_deleted);
CREATE INDEX IF NOT EXISTS idx_tasks_sort_order ON tasks(sort_order);

-- -----------------------------------------------------------------------------
-- 3. Links Table (依存関係)
-- -----------------------------------------------------------------------------
-- ガントチャート用のタスク間依存関係 (FSリンク等) を管理します。
CREATE TABLE IF NOT EXISTS links (
    id TEXT PRIMARY KEY,
    source BIGINT NOT NULL,         -- 先行タスクID
    target BIGINT NOT NULL,         -- 後続タスクID
    type TEXT NOT NULL,             -- リンクタイプ ('0': Finish-to-Start 等)
    is_deleted BOOLEAN DEFAULT FALSE,
    CONSTRAINT fk_link_source FOREIGN KEY (source) REFERENCES tasks(id) ON DELETE CASCADE,
    CONSTRAINT fk_link_target FOREIGN KEY (target) REFERENCES tasks(id) ON DELETE CASCADE
);

-- -----------------------------------------------------------------------------
-- 4. Project Settings Table (プロジェクト設定)
-- -----------------------------------------------------------------------------
-- タグ（プロジェクト）ごとの納期や休日設定を管理します。
CREATE TABLE IF NOT EXISTS project_settings (
    tag TEXT PRIMARY KEY,           -- プロジェクトタグ名
    target_start_date DATE,         -- プロジェクト開始基準日
    target_end_date DATE,           -- 納期
    work_hours_weekday REAL DEFAULT 8, -- 平日の標準稼働時間
    work_hours_holiday REAL DEFAULT 0, -- 休日の標準稼働時間
    rest_days TEXT,                 -- プロジェクト独自の休日 (カンマ区切り日付)
    job_rest_days TEXT              -- 業務全体の休日 (カンマ区切り日付)
);

-- -----------------------------------------------------------------------------
-- 5. Expenditures Table (支出管理)
-- -----------------------------------------------------------------------------
-- 家計簿・経費精算用の支出データを管理します。
CREATE TABLE IF NOT EXISTS expenditures (
    id BIGINT PRIMARY KEY,
    user_id TEXT NOT NULL,
    type TEXT NOT NULL,             -- 'expense'(支出) or 'income'(収入)
    date DATE NOT NULL,             -- 発生日
    amount REAL NOT NULL,           -- 金額
    description TEXT,               -- 内容・用途
    tags TEXT,                      -- カテゴリタグ
    is_deductible INTEGER DEFAULT 0,-- 経費精算対象か (1:はい)
    expense_category TEXT           -- 経費区分 (交通費, 消耗品費など)
);

-- -----------------------------------------------------------------------------
-- 6. Assistant & Gamification Tables (アシスタント・ゲーム要素)
-- -----------------------------------------------------------------------------

-- ユーザーごとのアシスタント状態 (好感度、選択中キャラなど)
CREATE TABLE IF NOT EXISTS user_assistant_status (
    user_id TEXT PRIMARY KEY,
    affection_point INTEGER DEFAULT 0, -- 好感度ポイント
    last_login_date DATE,              -- 最終ログイン日 (連続ログイン判定用)
    current_character_id TEXT DEFAULT 'chara01', -- 現在のパートナーキャラ
    current_background_id TEXT DEFAULT 'room',   -- 現在の背景
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- キャラクターマスタ (AIのペルソナ定義)
CREATE TABLE IF NOT EXISTS characters (
    id TEXT PRIMARY KEY,            -- キャラクターID
    name TEXT NOT NULL,             -- 表示名
    age TEXT,                       -- 年齢設定
    likes TEXT,                     -- 好きなもの (プロンプトに反映)
    dislikes TEXT,                  -- 嫌いなもの (プロンプトに反映)
    description TEXT,               -- 性格・設定記述 (システムプロンプトの核)
    is_default BOOLEAN DEFAULT FALSE, -- 初期解放キャラかどうか
    expressions TEXT[]              -- 表情差分リスト (例: {normal, smile, angry})
);

-- 実績マスタ (トロフィー条件定義)
CREATE TABLE IF NOT EXISTS achievements (
    id SERIAL PRIMARY KEY,
    title TEXT NOT NULL,
    condition_description TEXT,     -- ユーザー向け説明文
    condition_type TEXT NOT NULL,   -- 判定ロジック種別 (例: 'login_count')
    condition_value INTEGER,        -- 達成閾値
    reward_character_id TEXT        -- 解除時に報酬となるキャラID (任意)
);

-- ユーザーの実績解除ログ
CREATE TABLE IF NOT EXISTS user_achievements (
    user_id TEXT NOT NULL,
    achievement_id INTEGER NOT NULL,
    unlocked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, achievement_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (achievement_id) REFERENCES achievements(id) ON DELETE CASCADE
);

-- ※廃止メモ: assistant_dialogues, assistant_trivia テーブルは
--  LLM (Generative AI) 導入に伴い使用されなくなりました。
--  既存データ保持のため削除はしませんが、新規実装では参照しません。

-- -----------------------------------------------------------------------------
-- 7. Project Reviews (KPT振り返り)
-- -----------------------------------------------------------------------------
-- プロジェクトや工程ごとのKPT (Keep/Problem/Try) メモを保存します。
CREATE TABLE IF NOT EXISTS project_reviews (
    tag TEXT NOT NULL,              -- プロジェクトタグ
    process_name TEXT NOT NULL,     -- 工程名 (または '__OVERALL__')
    content TEXT,                   -- 振り返り内容
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (tag, process_name)
);

-- -----------------------------------------------------------------------------
-- 8. Pomodoro Templates (ポモドーロ設定)
-- -----------------------------------------------------------------------------
-- ポモドーロタイマーのカスタムサイクル設定を保存します。
CREATE TABLE IF NOT EXISTS pomodoro_templates (
    id SERIAL PRIMARY KEY,
    user_id TEXT NOT NULL,
    name TEXT NOT NULL,             -- テンプレート名
    sequence TEXT NOT NULL,         -- サイクル定義 (JSON文字列)
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- -----------------------------------------------------------------------------
-- 9. Tools Data (メモ帳・ウィジェット設定)
-- -----------------------------------------------------------------------------

-- 簡易メモ帳データ
CREATE TABLE IF NOT EXISTS memos (
    id SERIAL PRIMARY KEY,
    user_id TEXT NOT NULL,
    title TEXT,
    content TEXT,                   -- Markdown本文
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- 汎用ツール設定 (ウィジェット配置、ルーレット項目など)
CREATE TABLE IF NOT EXISTS user_tools_data (
    user_id TEXT NOT NULL,
    tool_type TEXT NOT NULL,        -- ツール識別子 ('layout_widgets', 'roulette' 等)
    content TEXT,                   -- 設定データ (JSON文字列)
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, tool_type),
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- -----------------------------------------------------------------------------
-- 10. Calendar Events (カレンダーイベント)
-- -----------------------------------------------------------------------------
-- タスクとは別の、カレンダー上のメモ・イベントを管理します。
CREATE TABLE IF NOT EXISTS calendar_events (
    id SERIAL PRIMARY KEY,
    user_id TEXT NOT NULL,
    event_date DATE NOT NULL,
    title TEXT NOT NULL,
    description TEXT,
    color TEXT DEFAULT 'blue',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- -----------------------------------------------------------------------------
-- 11. Friendships Table (フレンド機能)
-- -----------------------------------------------------------------------------
-- ユーザー間のフレンド関係を管理します。
CREATE TABLE IF NOT EXISTS friendships (
    id SERIAL PRIMARY KEY,
    requester_id TEXT NOT NULL,     -- 申請者
    addressee_id TEXT NOT NULL,     -- 承認者
    status TEXT DEFAULT 'pending',  -- 'pending'(申請中) or 'accepted'(承認済)
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (requester_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (addressee_id) REFERENCES users(user_id) ON DELETE CASCADE,
    UNIQUE(requester_id, addressee_id)
);
CREATE INDEX IF NOT EXISTS idx_friendships_req ON friendships(requester_id);
CREATE INDEX IF NOT EXISTS idx_friendships_addr ON friendships(addressee_id);

-- -----------------------------------------------------------------------------
-- 12. Conversation Logs (AIチャット履歴)
-- -----------------------------------------------------------------------------
-- LLMとの対話ログを保存し、コンテキスト維持や分析に使用します。
CREATE TABLE IF NOT EXISTS conversation_logs (
    id SERIAL PRIMARY KEY,
    user_id TEXT NOT NULL,
    role TEXT NOT NULL,             -- 'user' or 'assistant' (or 'system')
    content TEXT NOT NULL,          -- 発言内容
    context_summary TEXT,           -- 分析結果等のメタデータ (JSON文字列等を想定)
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_conversation_logs_user_date ON conversation_logs(user_id, created_at);

-- -----------------------------------------------------------------------------
-- 13. Chat System Tables (チャット機能)
-- -----------------------------------------------------------------------------
-- Discord風のチャット機能（DMおよびグループチャット）を管理します。

-- チャットルーム（チャンネル）
CREATE TABLE IF NOT EXISTS chat_channels (
    id TEXT PRIMARY KEY,            -- チャンネルID (UUID等)
    type TEXT NOT NULL,             -- 'dm', 'group', 'public'
    name TEXT,                      -- チャンネル名 (DMはNULL)
    created_by TEXT,                -- 作成者ユーザーID
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- チャンネル参加メンバー
CREATE TABLE IF NOT EXISTS chat_members (
    channel_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_read_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (channel_id, user_id),
    FOREIGN KEY (channel_id) REFERENCES chat_channels(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- チャットメッセージ
CREATE TABLE IF NOT EXISTS chat_messages (
    id BIGSERIAL PRIMARY KEY,       -- メッセージID (自動連番で時系列管理)
    channel_id TEXT NOT NULL,
    user_id TEXT NOT NULL,          -- 送信者
    content TEXT NOT NULL,          -- メッセージ本文
    attachment_path TEXT,           -- 画像等のパス (任意)
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (channel_id) REFERENCES chat_channels(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

-- メッセージ検索高速化のためのインデックス
CREATE INDEX IF NOT EXISTS idx_chat_messages_channel_id ON chat_messages(channel_id, id DESC);


-- =============================================================================
-- Sample Data Insertion (初期データ)
-- =============================================================================

-- 初期キャラクター定義 (ON CONFLICT で重複登録を防止)
INSERT INTO characters (id, name, age, likes, dislikes, description, is_default, expressions)
VALUES 
('chara01', 'アシスタントA', '18歳', '紅茶、整理整頓', 'バグ、遅延', 'あなたのタスク管理をサポートする新人アシスタント。真面目だがたまに抜けている。敬語で話す。', TRUE, '{normal, smile, angry, wail, laugh, surprise, worry}'),
('chara02', 'ベテランB', '25歳', 'コーヒー、残業', '仕様変更', '数々の修羅場を潜り抜けてきた歴戦のエンジニア。厳しくも的確なアドバイスをする。少しぶっきらぼう。', FALSE, '{normal, smile, angry}')
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    age = EXCLUDED.age,
    likes = EXCLUDED.likes,
    dislikes = EXCLUDED.dislikes,
    description = EXCLUDED.description,
    is_default = EXCLUDED.is_default,
    expressions = EXCLUDED.expressions;

-- 基本実績定義
INSERT INTO achievements (title, condition_description, condition_type, condition_value, reward_character_id)
SELECT 'はじめの一歩', '初めてログインした', 'login_count', 1, NULL
WHERE NOT EXISTS (SELECT 1 FROM achievements WHERE title = 'はじめの一歩');

INSERT INTO achievements (title, condition_description, condition_type, condition_value, reward_character_id)
SELECT 'タスク処理班', 'タスクを10個完了させた', 'task_complete_count', 10, 'chara02'
WHERE NOT EXISTS (SELECT 1 FROM achievements WHERE title = 'タスク処理班');
