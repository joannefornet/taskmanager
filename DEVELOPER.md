# 🛠️ Task Manager 開発者ガイド (Developer Guide)

このドキュメントでは、**Task Manager** の内部構造、データベース設計、および機能拡張の手順について詳細に解説します。

---

## 1. データベース設計 (Database Schema)

本システムは PostgreSQL を使用しています。以下は主要テーブルの定義です。
※最新のスキーマ定義は `config/init.sql` を参照してください。

### 1-1. ユーザー・グループ・タスク管理

#### `users` (ユーザーマスタ)
| カラム名 | 型 | 制約 | 説明 |
| :--- | :--- | :--- | :--- |
| `user_id` | TEXT | PRIMARY KEY | ユーザーID (ログイン用) |
| `display_name` | TEXT | NOT NULL | 表示名 |
| `department` | TEXT | | 所属部署（※廃止予定。groupsテーブルへ移行） |
| `password_hash` | TEXT | NOT NULL | パスワードハッシュ |
| `bio` | TEXT | | 自己紹介・プロフィール文 |
| `icon_path` | TEXT | | アイコン画像のパス (backend/uploads/...) |
| `tier` | INTEGER | DEFAULT 4 | 権限ランク (1:Admin, 4:General) |
| `visibility` | TEXT | DEFAULT 'public'| デフォルトの公開範囲 |

#### `groups` (Base / Tent 管理)
| カラム名 | 型 | 制約 | 説明 |
| :--- | :--- | :--- | :--- |
| `id` | TEXT | PRIMARY KEY | グループID |
| `name` | TEXT | NOT NULL | グループ名 |
| `group_type` | TEXT | NOT NULL | 'base'(主所属) または 'tent'(サブ) |
| `description` | TEXT | | 説明文 |
| `icon_path` | TEXT | | アイコン画像パス |
| `header_path` | TEXT | | ヘッダー画像パス |
| `visibility` | TEXT | DEFAULT 'public'| 'public' または 'private' |

#### `group_members` (グループ所属管理)
| カラム名 | 型 | 制約 | 説明 |
| :--- | :--- | :--- | :--- |
| `group_id` | TEXT | PKEY, FK | グループID |
| `user_id` | TEXT | PKEY, FK | ユーザーID |
| `role_level` | INTEGER | DEFAULT 0 | 0:一般, 1:招待可, 2:編集可, 3:管理者 |
| `custom_title` | TEXT | | カスタム役職名 |

#### `tasks` (タスクデータ)
| カラム名 | 型 | 制約 | 説明 |
| :--- | :--- | :--- | :--- |
| `id` | BIGINT | PRIMARY KEY | タスクID (一意な数値) |
| `text` | TEXT | NOT NULL | タスク名 |
| `status` | TEXT | DEFAULT 'todo' | ステータス (todo, doing, done, withdraw) |
| `assignee_id` | TEXT | | 担当者ID (users.user_id) |
| `tags` | TEXT | | タグ（カンマ区切り） |
| `start_date` | DATE | | 開始日 |
| `duration` | INT | | 期間（日） |
| `progress` | REAL | DEFAULT 0 | 進捗率 (0.0 - 1.0) |
| `daily_hours` | TEXT | | 日次実績工数データ (JSON文字列) |
| `checklist` | TEXT | | チェックリスト (JSON文字列) |
| `process_name` | TEXT | | 工程名 |
| `estimated_hours` | REAL | DEFAULT 0 | 見積工数 |
| `is_locked` | INTEGER | DEFAULT 0 | 日程固定フラグ (1:固定) |
| `work_status` | TEXT | DEFAULT 'active' | 作業状態 |

#### `project_settings` (プロジェクト設定)
| カラム名 | 型 | 制約 | 説明 |
| :--- | :--- | :--- | :--- |
| `tag` | TEXT | PRIMARY KEY | 対象プロジェクトタグ |
| `target_end_date` | DATE | | プロジェクト納期 |
| `rest_days` | TEXT | | 定休日設定 (JSON文字列) |

### 1-2. コミュニケーション (チャット・フレンド)

#### `friendships` (フレンド関係)
| カラム名 | 型 | 制約 | 説明 |
| :--- | :--- | :--- | :--- |
| `id` | SERIAL | PRIMARY KEY | ID |
| `requester_id` | TEXT | NOT NULL | 申請者ID |
| `addressee_id` | TEXT | NOT NULL | 承認者(受取側)ID |
| `status` | TEXT | DEFAULT 'pending'| 'pending' or 'accepted' |

#### `chat_channels` / `chat_members` / `chat_messages`
DiscordライクなDMおよびグループチャット機能の履歴・参加者を管理します。

### 1-3. アシスタント・ゲーミフィケーション

#### `characters` (キャラクター図鑑マスタ)
| カラム名 | 型 | 制約 | 説明 |
| :--- | :--- | :--- | :--- |
| `id` | TEXT | PRIMARY KEY | キャラクターID |
| `name` | TEXT | NOT NULL | キャラクター名 |
| `expressions` | TEXT[] | | 表情差分リスト (例: `{normal, smile}`) |

#### `user_assistant_status` (ユーザー設定・好感度)
| カラム名 | 型 | 制約 | 説明 |
| :--- | :--- | :--- | :--- |
| `user_id` | TEXT | PRIMARY KEY | ユーザーID |
| `current_character_id` | TEXT | | 現在設定中のキャラID |
| `current_background_id` | TEXT | | 現在設定中の背景ID |

### 1-4. ツール・その他

`pomodoro_templates`、`memos`、`user_tools_data`、`calendar_events`、`expenditures` など、各ツールや支出管理のデータを格納するテーブルが存在します。

---

## 2. 機能拡張ガイド

### 2-1. 新しいキャラクターの追加手順
1. **画像ファイルの準備**: `frontend/public/assets/assistant/` に画像を配置（`[ID]_[表情].png`）。
2. **データベースへの登録**: `characters` テーブルにレコードを追加。

### 2-2. 新しいツールの追加手順
1. **フロントエンド実装**: `frontend/src/components/Tools/` に新しいVueコンポーネントを作成。
2. **ウィジェット登録**: `frontend/src/views/ToolsView.vue` の `widgets` ステートに新しいツールの初期設定を追加し、`<WidgetWindow>` でラップしてマウント。
3. **バックエンド保存**: データを永続化する場合は `user_tools_data` テーブル、または専用テーブルを作成しAPIを実装。

---

## 3. ディレクトリ詳細解説

### 📂 `backend/`
* **`app.py`**: Flaskアプリケーションのメイン。APIルーティング、JWT認証を行います。
* **`database/`**: 機能ごとにDB操作を分割（`users.py`, `tasks.py`, `groups.py`, `chat.py` 等）。
* **`llm_service.py`**: AI(LLM)との通信、プロンプト構築、RAGロジックを管理。
* **`wsgi.py`**: Apache (mod_wsgi) 用のエントリーポイント。プレフィックス補正用ミドルウェアを含みます。

### 📂 `frontend/`
* **`src/views/`**: 各画面のコンポーネント（`ProjectView.vue`, `ChatView.vue`, `FriendView.vue`等）。
* **`src/components/`**: 機能ごとの部品。特に `Assistant/` にはノベルエンジンや図鑑UIが含まれます。
* **`src/stores/`**: Piniaを用いた状態管理（`authStore.js`, `taskStore.js`, `chatStore.js`, `groupStore.js`等）。

---

## 4. デプロイ・環境構成の注意点 (Deployment Notes)

### 4-1. 環境変数 (.env) の取り扱い
データベース情報や `SECRET_KEY` は `backend/.env` で管理します。本番環境へのデプロイ時は `.env.example` をコピーして設定してください。

### 4-2. Apache WSGIと認証ヘッダー
JWT認証を使用しているため、HTTPリクエストヘッダーの `Authorization` フィールドが必須です。mod_wsgi でこれを許可するために、Apache設定に `WSGIPassAuthorization On` を必ず記述してください。

