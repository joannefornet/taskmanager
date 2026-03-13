from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import jwt
import datetime
import os
import requests
import time
from PIL import Image, ImageSequence
from dotenv import load_dotenv

# モジュール分割後の DB Adapter (Facade) をインポート
import db_adapter
import scheduler
from assistant import assistant_bp
from chat import chat_bp # チャット機能のBlueprint
import holiday_manager

# .envファイルの読み込み
load_dotenv()

app = Flask(__name__, static_folder='../frontend/dist', static_url_path='/')
CORS(app)

# ==========================================
# セキュリティ設定 (Environment Variables)
# ==========================================
# 秘密鍵をハードコードせず、.env または環境変数から読み込む
# デフォルト値はローカルテスト用ですが、本番環境では必ず環境変数を設定してください。
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'default_fallback_secret_key_for_dev')

UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

app.register_blueprint(assistant_bp, url_prefix='/api/assistant')
app.register_blueprint(chat_bp, url_prefix='/api/chat') # チャットAPIの登録

session = requests.Session()
session.headers.update({
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
    'Accept-Language': 'ja,en-US;q=0.9,en;q=0.8',
    'Cache-Control': 'no-cache',
    'Pragma': 'no-cache',
    'Referer': 'https://finance.yahoo.com/'
})

from functools import wraps
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            if auth_header.startswith("Bearer "):
                token = auth_header.split(" ")[1]
        if not token:
            return jsonify({'error': 'Token is missing'}), 401
        try:
            data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=["HS256"])
            current_user_id = data['user_id']
        except Exception:
            return jsonify({'error': 'Token is invalid'}), 401
        return f(current_user_id, *args, **kwargs)
    return decorated

# ==========================================
# 1. 認証 & 基本 API
# ==========================================

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    user = db_adapter.authenticate_user(data['user_id'], data['password'])
    if not user:
        if data['user_id'] == 'admin' and data['password'] == 'admin':
            db_adapter.init_admin_user()
            user = db_adapter.authenticate_user('admin', 'admin')
        if not user: return jsonify({'error': 'Invalid credentials'}), 401
    token = jwt.encode({'user_id': user['user_id'], 'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=24)}, app.config['SECRET_KEY'], algorithm="HS256")
    return jsonify({'token': token, 'user': user})

@app.route('/api/data', methods=['GET'])
@token_required
def get_data(current_user_id):
    # データ取得の直前に定期タスクの期限切れチェックを実行
    db_adapter.cleanup_expired_recurring_tasks(current_user_id)
    return jsonify(db_adapter.read_data(current_user_id))

@app.route('/api/data', methods=['POST'])
@token_required
def save_data(current_user_id):
    req = request.get_json()
    db_adapter.save_data_transaction(req.get('tasks', []), req.get('links', []), current_user_id)
    return jsonify({'status': 'success'})

@app.route('/api/schedule', methods=['POST'])
@token_required
def update_schedule(current_user_id):
    req = request.get_json()
    db_adapter.save_project_settings(req.get('settings'))
    data = db_adapter.read_data(current_user_id, include_deleted=True)
    updated_tasks = scheduler.calculate_schedule(req.get('settings'), req.get('processes'), data['tasks'], current_user_id)
    db_adapter.save_data_transaction(updated_tasks, data['links'], current_user_id)
    return jsonify({'status': 'success', 'updated_tasks': updated_tasks})

@app.route('/api/tasks/delete', methods=['POST'])
@token_required
def delete_tasks_api(current_user_id):
    req = request.get_json()
    task_ids = req.get('task_ids', [])
    if not task_ids:
        return jsonify({'status': 'ignored', 'message': 'No IDs provided'})
    
    try:
        db_adapter.logically_delete_tasks(task_ids, current_user_id)
        return jsonify({'status': 'success'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ==========================================
# 2. ユーザープロフィール API
# ==========================================

@app.route('/api/profile', methods=['GET', 'POST'])
@token_required
def profile(current_user_id):
    if request.method == 'GET':
        user_info = db_adapter.get_user_info(current_user_id)
        if not user_info:
            return jsonify({'error': 'User not found'}), 404
        return jsonify(user_info)

    elif request.method == 'POST':
        display_name = request.form.get('display_name')
        bio = request.form.get('bio', '')
        
        # 公開設定の更新
        visibility = request.form.get('visibility')
        
        if not display_name:
            return jsonify({'error': 'Display name is required'}), 400
        if len(bio) > 240:
            return jsonify({'error': 'Bio must be less than 240 characters'}), 400
        
        if visibility is not None and visibility not in ['public', 'internal', 'private']:
            return jsonify({'error': 'Invalid visibility setting'}), 400

        icon_filename = None
        if 'icon' in request.files:
            file = request.files['icon']
            if file and file.filename != '':
                ext = os.path.splitext(file.filename)[1].lower()
                filename = f"{current_user_id}_{int(time.time())}{ext}"
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                try:
                    img = Image.open(file)
                    
                    # GIF形式かつクロップ情報がある場合は全フレームを処理
                    if img.format == 'GIF':
                        cx = request.form.get('crop_x', type=int)
                        cy = request.form.get('crop_y', type=int)
                        cw = request.form.get('crop_w', type=int)
                        ch = request.form.get('crop_h', type=int)

                        if cx is not None and cy is not None and cw is not None and ch is not None:
                            frames = []
                            # 全フレームをイテレートしてクロップ＆リサイズ
                            for frame in ImageSequence.Iterator(img):
                                frame = frame.convert('RGBA')
                                frame = frame.crop((cx, cy, cx + cw, cy + ch))
                                frame = frame.resize((240, 240), Image.Resampling.LANCZOS)
                                frames.append(frame)
                            
                            # アニメーションGIFとして保存
                            frames[0].save(
                                filepath,
                                save_all=True,
                                append_images=frames[1:],
                                optimize=False,
                                duration=img.info.get('duration', 100),
                                loop=0
                            )
                        else:
                            # クロップ情報がない場合はそのまま保存（あるいはデフォルトでリサイズのみ）
                            file.seek(0)
                            file.save(filepath)
                    else:
                        # 静止画の場合 (フロントで処理済みだが念のため保存)
                        img.save(filepath)
                        
                    icon_filename = filename
                except Exception as e:
                    return jsonify({'error': f'Failed to process image: {str(e)}'}), 500

        try:
            # Tierは更新しない（管理者のみ）
            db_adapter.update_user_profile(current_user_id, display_name, bio, icon_filename, visibility)
            updated_user = db_adapter.get_user_info(current_user_id)
            return jsonify({'status': 'success', 'user': updated_user})
        except Exception as e:
            return jsonify({'error': str(e)}), 500

@app.route('/api/profile/password', methods=['POST'])
@token_required
def change_password(current_user_id):
    data = request.get_json()
    current_password = data.get('current_password')
    new_password = data.get('new_password')

    if not current_password or not new_password:
        return jsonify({'error': 'Missing password fields'}), 400

    user = db_adapter.authenticate_user(current_user_id, current_password)
    if not user:
        return jsonify({'error': '現在のパスワードが間違っています'}), 400

    try:
        db_adapter.update_user_password(current_user_id, new_password)
        return jsonify({'status': 'success'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/uploads/<path:filename>')
def serve_uploads(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# ==========================================
# 3. 天気 API (気象庁API使用)
# ==========================================

@app.route('/api/dashboard/weather', methods=['GET'])
@token_required
def get_weather(current_user_id):
    city_code = request.args.get('code', '130000')
    url = f"https://www.jma.go.jp/bosai/forecast/data/forecast/{city_code}.json"
    try:
        response = requests.get(url, timeout=10)
        return jsonify(response.json())
    except Exception as e: return jsonify({'error': str(e)}), 500

@app.route('/api/dashboard/weather/overview', methods=['GET'])
@token_required
def get_weather_overview(current_user_id):
    city_code = request.args.get('code', '130000')
    url = f"https://www.jma.go.jp/bosai/forecast/data/overview_forecast/{city_code}.json"
    try:
        response = requests.get(url, timeout=10)
        return jsonify(response.json())
    except Exception as e: return jsonify({'error': str(e)}), 500

# ==========================================
# 4. 株価 API (Yahoo Finance 直接取得方式)
# ==========================================

@app.route('/api/dashboard/stocks', methods=['GET'])
@token_required
def get_stocks(current_user_id):
    symbols_str = request.args.get('symbols', '^N225,7203.T,8473.T,AAPL,BTC-JPY')
    url = f"https://query1.finance.yahoo.com/v7/finance/quote?symbols={symbols_str}"
    try:
        response = session.get(url, timeout=10)
        data = response.json()
        results = []
        quotes = data.get('quoteResponse', {}).get('result', [])
        for q in quotes:
            price = q.get('regularMarketPrice', 0)
            change = q.get('regularMarketChange', 0)
            pct = q.get('regularMarketChangePercent', 0)
            results.append({
                'symbol': q.get('symbol'),
                'name': q.get('shortName', q.get('symbol')),
                'price': round(price, 2),
                'change': round(change, 2),
                'change_percent': round(pct, 2)
            })
        return jsonify(results)
    except Exception as e:
        print(f"Stock Quote Error: {e}")
        return jsonify([]), 200

@app.route('/api/dashboard/stocks/history', methods=['GET'])
@token_required
def get_stock_history(current_user_id):
    symbol = request.args.get('symbol', '^N225')
    period = request.args.get('period', '1mo')
    interval = "1d"
    range_map = {"1mo": "1mo", "6mo": "6mo", "1y": "1y", "1d": "1d"}
    valid_range = range_map.get(period, "1mo")
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range={valid_range}&interval={interval}"
    try:
        response = session.get(url, timeout=10)
        data = response.json()
        chart_data = data.get('chart', {}).get('result', [{}])[0]
        timestamps = chart_data.get('timestamp', [])
        indicators = chart_data.get('indicators', {}).get('quote', [{}])[0].get('close', [])
        labels = []
        values = []
        for ts, val in zip(timestamps, indicators):
            if val is not None:
                labels.append(datetime.datetime.fromtimestamp(ts).strftime('%m/%d'))
                values.append(round(val, 2))
        return jsonify({'labels': labels, 'values': values})
    except Exception as e:
        print(f"Stock History Error: {e}")
        return jsonify({'labels': [], 'values': []}), 500

# ==========================================
# 5. その他共通 API
# ==========================================

@app.route('/api/holidays', methods=['GET'])
@token_required
def get_holidays(current_user_id):
    return jsonify(holiday_manager.get_holidays())

@app.route('/api/tools/<tool_type>', methods=['GET', 'POST'])
@token_required
def manage_tool_settings(current_user_id, tool_type):
    if request.method == 'GET':
        return jsonify({'content': db_adapter.get_tool_data(current_user_id, tool_type)})
    db_adapter.save_tool_data(current_user_id, tool_type, request.get_json().get('content'))
    return jsonify({'status': 'success'})

@app.route('/api/memos', methods=['GET', 'POST', 'DELETE'])
@token_required
def manage_memos(current_user_id):
    if request.method == 'GET':
        query = request.args.get('q')
        return jsonify(db_adapter.get_memos(current_user_id, query))
    elif request.method == 'POST':
        data = request.get_json()
        db_adapter.save_memo(current_user_id, data.get('title'), data.get('content'), data.get('id'))
        return jsonify({'status': 'success'})
    elif request.method == 'DELETE':
        # TODO: メモ削除の実装が必要であれば追加
        pass
    return jsonify({'status': 'error'}), 400

@app.route('/api/pomodoro/templates', methods=['GET', 'POST', 'DELETE'])
@token_required
def manage_pomodoro_templates(current_user_id):
    if request.method == 'GET':
        return jsonify(db_adapter.get_pomodoro_templates(current_user_id))
    elif request.method == 'POST':
        data = request.get_json()
        db_adapter.add_pomodoro_template(current_user_id, data.get('name'), data.get('sequence'))
        return jsonify({'status': 'success'})
    elif request.method == 'DELETE':
        tid = request.args.get('id')
        db_adapter.delete_pomodoro_template(tid, current_user_id)
        return jsonify({'status': 'success'})

# プロジェクト振り返り (KPT/Review) 用エンドポイント
@app.route('/api/reviews', methods=['GET', 'POST'])
@token_required
def manage_reviews(current_user_id):
    # GET: 指定タグの振り返りデータを取得
    if request.method == 'GET':
        tag = request.args.get('tag')
        if not tag:
            return jsonify([]) # タグ指定なしの場合は空リスト
        return jsonify(db_adapter.get_project_reviews(tag))
    
    # POST: 振り返りデータの保存 (KPTや工程別メモ)
    elif request.method == 'POST':
        data = request.get_json()
        tag = data.get('tag')
        process_name = data.get('process_name')
        content = data.get('content', '')
        
        if not tag or not process_name:
            return jsonify({'error': 'Missing required fields'}), 400
            
        try:
            db_adapter.save_project_review(tag, process_name, content)
            return jsonify({'status': 'success'})
        except Exception as e:
            return jsonify({'error': str(e)}), 500

@app.route('/api/calendar/events', methods=['GET', 'POST', 'DELETE'])
@token_required
def manage_calendar_events(current_user_id):
    if request.method == 'GET':
        return jsonify(db_adapter.get_calendar_events(current_user_id))
    elif request.method == 'POST':
        db_adapter.save_calendar_event(current_user_id, request.get_json())
        return jsonify({'status': 'success'})
    elif request.method == 'DELETE':
        event_id = request.args.get('id')
        if not event_id:
            return jsonify({'error': 'Event ID is required'}), 400
        db_adapter.delete_calendar_event(current_user_id, event_id)
        return jsonify({'status': 'success'})

@app.route('/api/expenditures', methods=['GET', 'POST', 'DELETE'])
@token_required
def manage_expenditures(current_user_id):
    if request.method == 'GET':
        # 全体収支か個人収支か要件によるが、ここでは個人用として実装
        return jsonify(db_adapter.get_expenditures(current_user_id))
    elif request.method == 'POST':
        data = request.get_json()
        data['user_id'] = current_user_id
        db_adapter.add_expenditure(data)
        return jsonify({'status': 'success'})
    elif request.method == 'DELETE':
        eid = request.args.get('id')
        db_adapter.delete_expenditure(eid)
        return jsonify({'status': 'success'})

# ==========================================
# 6. ユーザー管理 API (Admin)
# ==========================================

@app.route('/api/users', methods=['GET'])
@token_required
def get_users_list(current_user_id):
    # ユーザーリストは一般ユーザーも閲覧可能に変更 (チームメンバー確認用)
    # ただし、パスワードハッシュなどの機密情報は db_adapter 側で除外されていること
    return jsonify(db_adapter.get_all_users())

@app.route('/api/users', methods=['POST'])
@token_required
def create_new_user(current_user_id):
    if current_user_id != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    data = request.get_json()
    try:
        tier = data.get('tier', 4) # 新規作成時もTierを指定可能に
        # base_nameキーでBase名を受け取る
        db_adapter.create_user(
            data['user_id'],
            data['display_name'],
            data.get('base_name'), 
            data['password'],
            tier
        )
        return jsonify({'status': 'success'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/users/<target_user_id>', methods=['DELETE'])
@token_required
def delete_existing_user(current_user_id, target_user_id):
    if current_user_id != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    try:
        db_adapter.delete_user(target_user_id)
        return jsonify({'status': 'success'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/users/<target_user_id>', methods=['PUT'])
@token_required
def update_existing_user(current_user_id, target_user_id):
    if current_user_id != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    data = request.get_json()
    try:
        db_adapter.update_admin_user(
            target_user_id,
            tier=data.get('tier'),
            visibility=data.get('visibility'),
            base_name=data.get('base_name') # Base更新用
        )
        return jsonify({'status': 'success'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ==========================================
# 7. フレンド機能 API (Friend/Follow System)
# ==========================================

@app.route('/api/friends/search', methods=['GET'])
@token_required
def search_users(current_user_id):
    query = request.args.get('q', '')
    if not query: return jsonify([])
    users = db_adapter.search_users_by_id(query)
    
    # 検索結果に自分との関係性を付与する
    results = []
    for u in users:
        # 自分自身は除外
        if u['user_id'] == current_user_id:
            continue
            
        status_row = db_adapter.get_friendship_status(current_user_id, u['user_id'])
        u['friend_status'] = 'none'
        if status_row:
            if status_row['status'] == 'accepted':
                u['friend_status'] = 'accepted'
            elif status_row['requester_id'] == current_user_id:
                u['friend_status'] = 'sent' # 自分から申請中
            else:
                u['friend_status'] = 'received' # 相手から申請がきている
        results.append(u)
    return jsonify(results)

@app.route('/api/friends/request', methods=['POST'])
@token_required
def send_friend_request_api(current_user_id):
    data = request.get_json()
    target_id = data.get('target_id')
    if not target_id: return jsonify({'error': 'Target ID required'}), 400
    
    try:
        db_adapter.send_friend_request(current_user_id, target_id)
        return jsonify({'status': 'success'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/friends/accept', methods=['POST'])
@token_required
def accept_friend_request_api(current_user_id):
    data = request.get_json()
    requester_id = data.get('requester_id')
    if not requester_id: return jsonify({'error': 'Requester ID required'}), 400
    
    try:
        db_adapter.accept_friend_request(requester_id, current_user_id)
        return jsonify({'status': 'success'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/friends', methods=['GET'])
@token_required
def get_friends(current_user_id):
    friends = db_adapter.get_friends_list(current_user_id)
    return jsonify(friends)

@app.route('/api/friends/requests', methods=['GET'])
@token_required
def get_friend_requests(current_user_id):
    requests_list = db_adapter.get_incoming_requests(current_user_id)
    return jsonify(requests_list)

@app.route('/api/friends/requests/outgoing', methods=['GET'])
@token_required
def get_outgoing_friend_requests(current_user_id):
    """自分が送信して未承認のフレンド申請一覧を取得"""
    requests_list = db_adapter.get_outgoing_requests(current_user_id)
    return jsonify(requests_list)

# ==========================================
# 8. グループ管理 API (Base / Tent)
# ==========================================

# 共通の画像アップロード処理ヘルパー
def save_group_image(file, prefix, user_id):
    if not file or file.filename == '':
        return None
    ext = os.path.splitext(file.filename)[1].lower()
    filename = f"{prefix}_{user_id}_{int(time.time())}{ext}"
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    try:
        # フロントエンド側ですでにクロップ済み（Blob）の画像が送られてくると想定
        file.seek(0)
        file.save(filepath)
        return filename
    except Exception as e:
        print(f"Group image save error: {e}")
        return None

@app.route('/api/groups', methods=['POST'])
@token_required
def create_group_api(current_user_id):
    """新しいグループを作成する"""
    name = request.form.get('name')
    group_type = request.form.get('group_type')
    description = request.form.get('description', '')
    visibility = request.form.get('visibility', 'public')

    if not name or not group_type:
        return jsonify({'error': 'Name and group_type are required'}), 400

    icon_filename = None
    if 'icon' in request.files:
        icon_filename = save_group_image(request.files['icon'], 'group_icon', current_user_id)

    header_filename = None
    if 'header' in request.files:
        header_filename = save_group_image(request.files['header'], 'group_header', current_user_id)

    try:
        new_id = db_adapter.create_group(
            user_id=current_user_id,
            name=name,
            group_type=group_type,
            description=description,
            icon_path=icon_filename,
            header_path=header_filename,
            visibility=visibility
        )
        return jsonify({'status': 'success', 'group_id': new_id})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/groups/<group_id>', methods=['PUT'])
@token_required
def update_group_api(current_user_id, group_id):
    """グループ情報を更新する"""
    updates = {}
    if 'name' in request.form: updates['name'] = request.form.get('name')
    if 'description' in request.form: updates['description'] = request.form.get('description')
    if 'visibility' in request.form: updates['visibility'] = request.form.get('visibility')

    if 'icon' in request.files:
        filename = save_group_image(request.files['icon'], 'group_icon', current_user_id)
        if filename: updates['icon_path'] = filename

    if 'header' in request.files:
        filename = save_group_image(request.files['header'], 'group_header', current_user_id)
        if filename: updates['header_path'] = filename

    try:
        db_adapter.update_group(group_id, current_user_id, updates)
        return jsonify({'status': 'success'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/groups/<group_id>', methods=['DELETE'])
@token_required
def delete_group_api(current_user_id, group_id):
    """グループを削除する"""
    try:
        db_adapter.delete_group(group_id, current_user_id)
        return jsonify({'status': 'success'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/groups/<group_id>', methods=['GET'])
@token_required
def get_group_info_api(current_user_id, group_id):
    """グループの詳細情報を取得する"""
    group = db_adapter.get_group_info(group_id, current_user_id)
    if not group:
        return jsonify({'error': 'Group not found or access denied'}), 404
    return jsonify(group)

@app.route('/api/groups/me', methods=['GET'])
@token_required
def get_my_groups_api(current_user_id):
    """自分の所属グループ一覧を取得する"""
    groups = db_adapter.get_user_groups(current_user_id)
    return jsonify(groups)

@app.route('/api/groups/search', methods=['GET'])
@token_required
def search_groups_api(current_user_id):
    """グループを検索する"""
    query = request.args.get('q', '')
    group_type = request.args.get('type') # 'base' or 'tent'
    groups = db_adapter.search_groups(query, group_type)
    return jsonify(groups)

@app.route('/api/groups/<group_id>/join', methods=['POST'])
@token_required
def join_tent_api(current_user_id, group_id):
    """Tentに直接参加する"""
    try:
        db_adapter.join_group(group_id, current_user_id)
        return jsonify({'status': 'success'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/groups/<group_id>/request', methods=['POST'])
@token_required
def request_join_base_api(current_user_id, group_id):
    """Baseへ参加申請を送る"""
    try:
        db_adapter.request_join_base(group_id, current_user_id)
        return jsonify({'status': 'success'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/groups/<group_id>/members', methods=['GET'])
@token_required
def get_group_members_api(current_user_id, group_id):
    """グループのメンバー一覧を取得する"""
    members = db_adapter.get_group_members(group_id, current_user_id)
    return jsonify(members)

@app.route('/api/groups/<group_id>/members/<target_user_id>', methods=['DELETE'])
@token_required
def remove_group_member_api(current_user_id, group_id, target_user_id):
    """メンバーを強制退会させる、または自分自身が退会する"""
    try:
        if current_user_id == target_user_id:
            db_adapter.leave_group(group_id, current_user_id)
        else:
            db_adapter.remove_member(group_id, target_user_id, current_user_id)
        return jsonify({'status': 'success'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/groups/<group_id>/members/<target_user_id>', methods=['PUT'])
@token_required
def update_group_member_api(current_user_id, group_id, target_user_id):
    """メンバーの役職や権限を更新する"""
    data = request.get_json()
    role_level = data.get('role_level')
    custom_title = data.get('custom_title')
    try:
        db_adapter.update_member_role(group_id, target_user_id, role_level, custom_title, current_user_id)
        return jsonify({'status': 'success'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/groups/<group_id>/requests', methods=['GET'])
@token_required
def get_group_requests_api(current_user_id, group_id):
    """Baseの入会申請一覧を取得する"""
    reqs = db_adapter.get_group_requests(group_id, current_user_id)
    return jsonify(reqs)

@app.route('/api/groups/<group_id>/requests/<request_id>', methods=['POST'])
@token_required
def handle_group_request_api(current_user_id, group_id, request_id):
    """Baseの入会申請を承認/拒否する"""
    data = request.get_json()
    action = data.get('action') # 'approve' or 'reject'
    if action not in ['approve', 'reject']:
        return jsonify({'error': 'Invalid action'}), 400
    try:
        db_adapter.handle_join_request(request_id, current_user_id, action)
        return jsonify({'status': 'success'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ==========================================
# SPA Routing
# ==========================================

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve(path):
    if path != "" and os.path.exists(app.static_folder + '/' + path):
        return send_from_directory(app.static_folder, path)
    return send_from_directory(app.static_folder, 'index.html')

if __name__ == '__main__':
    db_adapter.init_admin_user()
    app.run(host='0.0.0.0', port=5000, debug=True)
