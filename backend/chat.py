from flask import Blueprint, jsonify, request, current_app
import jwt
from functools import wraps
import db_adapter
import traceback # エラーログ出力用に追加

chat_bp = Blueprint('chat', __name__)

def auth_required(f):
    """
    JWTトークンによる認証を検証するデコレータ
    Header: Authorization: Bearer <token>
    """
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
            data = jwt.decode(token, current_app.config['SECRET_KEY'], algorithms=["HS256"])
            current_user_id = data['user_id']
        except Exception:
            return jsonify({'error': 'Invalid token'}), 401
        return f(current_user_id, *args, **kwargs)
    return decorated

@chat_bp.route('/list', methods=['GET'])
@auth_required
def list_channels(current_user_id):
    """参加中のチャンネル一覧を取得"""
    try:
        channels = db_adapter.get_chat_channels(current_user_id)
        return jsonify(channels)
    except Exception as e:
        print("Error in /list:") # ログ出力
        traceback.print_exc()    # 詳細なスタックトレースを表示
        return jsonify({'error': str(e)}), 500

@chat_bp.route('/create/dm', methods=['POST'])
@auth_required
def create_dm(current_user_id):
    """DMチャンネルの作成（または既存取得）"""
    data = request.get_json()
    target_id = data.get('target_id')
    if not target_id:
        return jsonify({'error': 'Target ID is required'}), 400
    
    try:
        channel_id = db_adapter.create_dm_channel(current_user_id, target_id)
        return jsonify({'status': 'success', 'channel_id': channel_id})
    except Exception as e:
        print("Error in /create/dm:")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@chat_bp.route('/create/group', methods=['POST'])
@auth_required
def create_group(current_user_id):
    """グループチャンネルの作成"""
    data = request.get_json()
    name = data.get('name')
    members = data.get('members', []) # List of user_ids
    
    if not name or not members:
        return jsonify({'error': 'Name and members are required'}), 400
    
    try:
        channel_id = db_adapter.create_group_channel(current_user_id, members, name)
        return jsonify({'status': 'success', 'channel_id': channel_id})
    except Exception as e:
        print("Error in /create/group:")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@chat_bp.route('/messages', methods=['GET'])
@auth_required
def get_messages(current_user_id):
    """
    指定チャンネルのメッセージを取得
    Query Params: channel_id, after_id(optional)
    """
    channel_id = request.args.get('channel_id')
    after_id = request.args.get('after_id')
    
    if not channel_id:
        return jsonify({'error': 'Channel ID is required'}), 400
        
    try:
        messages = db_adapter.get_messages(channel_id, limit=50, after_id=after_id)
        return jsonify(messages)
    except Exception as e:
        print("Error in /messages:")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@chat_bp.route('/send', methods=['POST'])
@auth_required
def send_message(current_user_id):
    """メッセージ送信"""
    data = request.get_json()
    channel_id = data.get('channel_id')
    content = data.get('content')
    
    if not channel_id or not content:
        return jsonify({'error': 'Missing required fields'}), 400
        
    try:
        msg = db_adapter.post_message(current_user_id, channel_id, content)
        return jsonify({'status': 'success', 'message': msg})
    except Exception as e:
        print("Error in /send:")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@chat_bp.route('/read', methods=['POST'])
@auth_required
def mark_read(current_user_id):
    """既読状態の更新"""
    data = request.get_json()
    channel_id = data.get('channel_id')
    
    if not channel_id:
        return jsonify({'error': 'Channel ID is required'}), 400
        
    try:
        db_adapter.mark_channel_read(current_user_id, channel_id)
        return jsonify({'status': 'success'})
    except Exception as e:
        print("Error in /read:")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@chat_bp.route('/search', methods=['GET'])
@auth_required
def search_users(current_user_id):
    """
    チャット用のユーザー検索
    Query Params: q
    """
    query = request.args.get('q', '')
    if not query:
        return jsonify([])
    
    try:
        users = db_adapter.search_users_for_chat(current_user_id, query)
        return jsonify(users)
    except Exception as e:
        print("Error in /search:")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500
