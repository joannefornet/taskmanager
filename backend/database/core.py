import os
import psycopg2
from dotenv import load_dotenv

# =============================================================================
# 環境変数 (.env) の読み込み
# =============================================================================
# backendディレクトリのルートにある .env ファイルを読み込みます。
# 本番環境などでシステム環境変数が既に設定されている場合は、システム側が優先されます。
load_dotenv()

# =============================================================================
# データベース接続設定
# =============================================================================
DB_HOST = os.environ.get('DB_HOST', 'localhost')
DB_PORT = os.environ.get('DB_PORT', '5432')
DB_NAME = os.environ.get('DB_NAME', 'task_manager')
DB_USER = os.environ.get('DB_USER', 'postgres')
DB_PASS = os.environ.get('DB_PASS', 'password')

def get_connection():
    """
    データベース接続オブジェクトを生成して返します。
    すべてのトランザクションは手動でコミット/ロールバックを行うため、autocommitはFalseに設定します。
    """
    conn = psycopg2.connect(
        host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=DB_PASS
    )
    conn.autocommit = False # トランザクション制御のためFalse
    return conn
