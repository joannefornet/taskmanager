import urllib.request
import json
import os
import datetime

# キャッシュファイルの保存先を config ディレクトリに設定
CACHE_FILE = os.path.join(os.path.dirname(__file__), '..', 'config', 'holidays.json')
# 日本の祝日データ提供元 (Holidays JP API)
HOLIDAY_URL = "https://holidays-jp.github.io/api/v1/date.json"

def update_holidays():
    """
    外部APIから祝日データを取得し、ファイルにキャッシュします。
    プロキシ環境下でも、システムに環境変数が設定されていれば自動的に使用されます。
    """
    print(f"Updating holidays from {HOLIDAY_URL}...")
    try:
        # タイムアウトを10秒に設定してリクエスト
        with urllib.request.urlopen(HOLIDAY_URL, timeout=10) as response:
            if response.getcode() == 200:
                data = json.loads(response.read().decode('utf-8'))
                
                # 保存先ディレクトリが存在しない場合は作成
                os.makedirs(os.path.dirname(CACHE_FILE), exist_ok=True)
                
                # ファイルに保存
                with open(CACHE_FILE, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=4)
                return data
    except Exception as e:
        print(f"Error fetching holidays: {e}")
    return None

def get_holidays():
    """
    キャッシュされた祝日データを取得します。
    ファイルが存在しない、または30日以上古い場合は更新を試みます。
    """
    should_update = True
    
    if os.path.exists(CACHE_FILE):
        # ファイルの更新日時を確認
        mtime = datetime.datetime.fromtimestamp(os.path.getmtime(CACHE_FILE))
        # 30日以内であればキャッシュを使用
        if datetime.datetime.now() - mtime < datetime.timedelta(days=30):
            should_update = False
            
    if should_update:
        data = update_holidays()
        if data:
            return data
            
    # 更新に失敗した場合、またはキャッシュが有効な場合は既存ファイルを読み込む
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return {}
            
    return {}
