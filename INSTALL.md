# 導入手順書 (Installation Guide)

本システムを構築するための手順書です。
AWS等のクラウド環境（Linuxサーバー）へのデプロイ手順を重点的に解説します。
※将来的にAWSマイクロサービスアーキテクチャ（S3+CloudFront, Lambda等）への移行を検討している場合は、`GEMINI_CLI.md` もご参照ください。

---

## 1. サーバー要件と準備

### 推奨環境
* **OS**: Amazon Linux 2023, Ubuntu 22.04 LTS 等
* **Web Server**: Apache httpd 2.4
* **Database**: PostgreSQL 13 以上
* **Language**: Python 3.9 以上, Node.js 18 以上

### 1-1. リポジトリのクローン
アプリケーションを配置するディレクトリ（例: `/var/www/taskmanager`）を作成し、ソースコードを展開します。

```bash
# ディレクトリ作成と権限設定 (ec2-userの場合)
sudo mkdir -p /var/www/taskmanager
sudo chown -R $USER:$USER /var/www/taskmanager

# ソースコードの配置 (git clone または アップロード)
git clone <repository_url> /var/www/taskmanager
cd /var/www/taskmanager

```

---

## 2. データベースの構築 (PostgreSQL)

### 2-1. インストールと起動

**Amazon Linux 2023 の場合:**

```bash
sudo dnf install postgresql15 postgresql15-server
sudo postgresql-setup --initdb
sudo systemctl start postgresql
sudo systemctl enable postgresql

```

**Ubuntu の場合:**

```bash
sudo apt update
sudo apt install postgresql postgresql-contrib
sudo systemctl start postgresql
sudo systemctl enable postgresql

```

### 2-2. ユーザーとデータベースの作成

`config/init.sql` を使用して初期セットアップを行います。

```bash
# postgresユーザーに切り替え
sudo su - postgres

# DBユーザーとDB作成
psql -c "CREATE USER task_user WITH PASSWORD 'password';"
psql -c "CREATE DATABASE task_manager OWNER task_user;"

# テーブル作成 (リポジトリのパスに合わせて調整してください)
psql -U task_user -d task_manager -f /var/www/taskmanager/config/init.sql

# 終了
exit

```

---

## 3. バックエンドのセットアップ (Python Flask)

### 3-1. Python環境と環境変数の構築

```bash
cd /var/www/taskmanager/backend

# 仮想環境 (venv) の作成
python3 -m venv venv

# 仮想環境のアクティベート
source venv/bin/activate

# 依存ライブラリのインストール
pip install -r requirements.txt

# mod_wsgi (Apache連携用) のインストール
# ※ コンパイルに必要な開発ツールが入っていない場合は別途インストールしてください
# (例: sudo dnf install python3-devel gcc httpd-devel)
pip install mod_wsgi

# 環境変数設定ファイルの作成
cp .env.example .env
nano .env  # データベース接続情報や SECRET_KEY などを自身の環境に合わせて修正してください

```

### 3-2. 権限設定 (重要)

Apacheがファイルを読み書きできるように、所有権を設定します。
特に `uploads` や `temp` ディレクトリ等への書き込み権限が必要です。

```bash
# 一時・アップロードディレクトリの作成
mkdir -p /var/www/taskmanager/backend/uploads
mkdir -p /var/www/taskmanager/backend/temp

# Apacheユーザー (apache または www-data) に所有権を変更
# Amazon Linux / RHEL系:
sudo chown -R apache:apache /var/www/taskmanager/backend
# Ubuntu / Debian系:
# sudo chown -R www-data:www-data /var/www/taskmanager/backend

# アップロードディレクトリ等のパーミッション設定
sudo chmod -R 755 /var/www/taskmanager/backend/uploads
sudo chmod -R 755 /var/www/taskmanager/backend/temp

```

---

## 4. フロントエンドのセットアップ (Node.js)

ビルド環境でアセットを生成します。

```bash
cd /var/www/taskmanager/frontend

# 依存パッケージのインストール
npm install

# 本番用ビルドの実行
npm run build

# ビルド成果物 (dist) の権限修正
# Amazon Linux:
sudo chown -R apache:apache /var/www/taskmanager/frontend/dist
# Ubuntu:
# sudo chown -R www-data:www-data /var/www/taskmanager/frontend/dist

```

---

## 5. Apache (httpd) の設定

### 5-1. Apacheとmod_wsgiのインストール

**Amazon Linux 2023:**

```bash
sudo dnf install httpd python3-mod_wsgi

```

**Ubuntu:**

```bash
sudo apt install apache2 libapache2-mod-wsgi-py3

```

### 5-2. 設定ファイルの配置

リポジトリ内の `config/httpd.conf` を参考に、Apacheの設定ファイルを作成します。

**Amazon Linux (/etc/httpd/conf.d/taskmanager.conf):**

```bash
sudo cp /var/www/taskmanager/config/httpd.conf /etc/httpd/conf.d/taskmanager.conf

```

**Ubuntu (/etc/apache2/sites-available/taskmanager.conf):**

```bash
sudo cp /var/www/taskmanager/config/httpd.conf /etc/apache2/sites-available/taskmanager.conf
sudo a2ensite taskmanager
sudo a2enmod rewrite

```

### 5-3. 設定ファイルの修正

配置した `taskmanager.conf` を開き、`Define PROJECT_ROOT` のパスが正しいか確認・修正してください。

```apache
# 例
Define PROJECT_ROOT "/var/www/taskmanager"

```

### 5-4. 起動と確認

```bash
# 設定テスト
sudo apachectl configtest

# 再起動
# Amazon Linux:
sudo systemctl restart httpd
sudo systemctl enable httpd

# Ubuntu:
# sudo systemctl restart apache2

```

---

## トラブルシューティング

### Q. ブラウザでアクセスすると 403 Forbidden になる

* **原因**: Apacheがディレクトリにアクセスできていません。
* **対処**: 親ディレクトリ (`/var/www/` 等) に実行権限(`+x`)があるか確認してください。SELinuxが有効な場合、一時的に無効化(`sudo setenforce 0`)して確認してください。

### Q. アップロードした画像が表示されない (404 Not Found)

* **原因**: `httpd.conf` の `Alias /uploads` 設定が効いていないか、ディレクトリの権限不足です。
* **対処**: `backend/uploads` ディレクトリが存在し、Apacheユーザーに読み取り権限があるか確認してください。

### Q. APIが 500 Internal Server Error を返す、またはログインできない

* **原因**: バックエンドのPythonコードでエラーが発生しているか、環境変数が読み込めていません。
* **対処**: `backend/.env` ファイルが存在し、正しい情報が設定されているか確認してください。Apacheのエラーログ (`/var/log/httpd/error_log` 等) を確認してください。

