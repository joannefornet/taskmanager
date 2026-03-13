# AWSマイクロサービス化への移行ガイド (via Gemini CLI)

現在の「Vue + Flask + PostgreSQL (Apache/mod_wsgi)」のモノリスな構成から、AWSのマネージドサービスを活用した分散アーキテクチャへの移行を行うための手順書です。

Google純正の **Gemini CLI** を使用し、安全にコードの自動生成・修正を進めるアプローチを採用します。

## 🎯 目指すアーキテクチャ
* **Database**: Amazon EC2 上に PostgreSQL を構築 (将来的にRDSへの移行も視野)
* **Frontend**: Amazon S3 (静的ホスティング) + CloudFront (CDN配信)
* **Backend**: AWS Lambda + API Gateway (サーバーレス化)
* **Security**: ACMによるSSL証明書、将来的なGoogle Authentication (OAuth) の導入を想定

---

## Gemini CLIでの作業手順

### 1. プロジェクトのルートディレクトリに移動
ターミナル（WSL等）で、`frontend` と `backend` フォルダが見える階層に移動します。

```bash
cd /path/to/your/taskmanager-root

```

### 2. Gemini CLI を起動する

通常モード（Yoloモード＝完全自動 ではない、都度確認を行う安全なモード）で起動します。

```bash
gemini

```

*(※特定のモデルを指定したい場合は `gemini --model gemini-3.5-pro` のように起動)*

### 3. プロンプトを投げる

起動して入力待ち状態になったら、以下の【Gemini CLI向け・承認型プロンプト】をコピーして貼り付け、Enterを押します。

---

#### 📋 コピー用プロンプト

```text
あなたは優秀なクラウドインフラエンジニアおよびフルスタックエンジニアです。
現在の「Vue + Flask + PostgreSQL」のTaskManagerプロジェクトを、AWSのマイクロサービスアーキテクチャに移行するためのTerraformコード作成とアプリケーションの修正を行います。

現在のディレクトリ構造（frontend/, backend/ 等）を読み込み、以下の要件を【ステップバイステップで】実装してください。
1つのステップが終わるごとに、私に変更内容や次に実行するコマンドを提示して、承認を求めてください。私が許可してから次のステップに進んでください。

# 🎯 アーキテクチャ要件

【ステップ1: インフラ基盤とDB(EC2)のTerraform作成】
- `infrastructure/` ディレクトリを作成してください。
- VPC、パブリック/プライベートサブネットを定義してください。
- 今回DBはRDSではなく、**EC2インスタンス上にPostgreSQLを構築**する構成とします。EC2インスタンスの定義（t3.micro等）と、PostgreSQLをインストールするためのユーザーデータ（初期化スクリプト）を含むTerraformコードを作成してください。

【ステップ2: バックエンドのサーバーレス化対応 (Lambda)】
- `backend/app.py` (Flask) を AWS Lambda 上で実行できるように、`mangum` などのアダプタを追加してエントリーポイント（`handler`）を追記・修正してください。
- `backend/requirements.txt` に必要なライブラリ(`mangum`等)を追記してください。
- バックエンド用のLambda関数とAPI GatewayのTerraformコードを作成してください。将来的なGoogle Authentication導入を考慮し、環境変数を柔軟に設定できる構成にしてください。

【ステップ3: フロントエンドインフラ (S3 + CloudFront) の作成】
- `frontend/dist` を配信するための S3 バケットと CloudFront ディストリビューション（OAC設定、SPA用の404エラーハンドリング含む）のTerraformコードを作成してください。
- 将来的なSSL対応(ACM)を見越して、カスタムドメイン用の変数を定義しておいてください（デフォルトは空で可）。
- API通信の向き先をAPI Gatewayに向けるため、`frontend/src/api/index.js` または `.env` の設定方針をドキュメント化してください。

【ステップ4: デプロイ手順書の作成】
- 最後に、今回のインフラ構築（Terraform apply）から、DBの初期化、フロントエンドのビルドとS3同期、Lambdaのデプロイまでの具体的な手順をまとめた `AWS_DEPLOY.md` を作成してください。

```

---

### 💡 Gemini CLI での進み方

プロンプトを投げると、Gemini CLIはステップごとに動作を提案してきます。
例えば、「ステップ1のTerraformファイルを作成します。よろしいですか？ [Y/n]」 と聞いてきます。
あなたが `Y` を押すと、実際に `infrastructure/main.tf` などのファイルが自動生成されます。

内容を確認しながら「ヨシ！」と承認（`Y`）していくだけで、現在のコードベースを維持したままAWSデプロイ用の準備が完了します。

```
