import sys
import os

# ----------------------------------------------------------------------
# WSGI Entry Point for Apache/mod_wsgi
# ----------------------------------------------------------------------

# 現在のファイル (wsgi.py) のディレクトリパスを取得
# これにより、backend ディレクトリの絶対パスを特定します
base_dir = os.path.dirname(os.path.abspath(__file__))

# システムパスの先頭に backend ディレクトリを追加
# これにより、app.py や db_adapter.py をモジュールとしてインポート可能になります
if base_dir not in sys.path:
    sys.path.insert(0, base_dir)

# Flaskアプリケーションオブジェクトを 'application' という名前でインポート
# mod_wsgi はデフォルトで 'application' という変数を探して実行します
from app import app as application

# ----------------------------------------------------------------------
# Middleware: Fix mount prefix mismatch (/api)
# ----------------------------------------------------------------------
# Apacheの設定 (WSGIScriptAlias /api ...) により、
# SCRIPT_NAME が '/api' に設定され、PATH_INFO から '/api' が削られる場合があります。
# Flaskのルート定義が '/api/...' で始まっている場合、これではマッチせず 404/405 になります。
# このミドルウェアは PATH_INFO にプレフィックスを復元し、Flaskが正しくルーティングできるようにします。
# ----------------------------------------------------------------------
class PrefixFixMiddleware:
    def __init__(self, app, prefix: str):
        self.app = app
        self.prefix = prefix.rstrip("/")

    def __call__(self, environ, start_response):
        script_name = environ.get("SCRIPT_NAME", "")
        path_info = environ.get("PATH_INFO", "")
        
        # SCRIPT_NAME が prefix と一致し、かつ PATH_INFO が prefix で始まっていない場合、
        # PATH_INFO に prefix を付与して復元する
        if script_name.rstrip("/") == self.prefix and not path_info.startswith(self.prefix + "/"):
            environ["SCRIPT_NAME"] = ""
            environ["PATH_INFO"] = self.prefix + path_info
            
        return self.app(environ, start_response)

# Flaskアプリケーションをミドルウェアでラップする
# これにより、Apache経由のリクエストでも '/api' プレフィックス付きのルートが正しく機能します
application = PrefixFixMiddleware(application, "/api")

# ----------------------------------------------------------------------
# DB Initialization Hook (Optional)
# ----------------------------------------------------------------------
# ※以下の処理はデプロイ時に手動で行うか、パイプラインで実行することを推奨します。
# Apacheのプロセス再起動のたびに実行されるのを避けるためコメントアウトしています。

# import db_adapter
# try:
#     # 初回起動時に管理者ユーザーを作成するなどの初期化処理
#     db_adapter.init_admin_user()
# except Exception as e:
#     # ログにエラーを出力 (Apacheのerror_logに記録されます)
#     print(f"WSGI Init Error: {e}", file=sys.stderr)
