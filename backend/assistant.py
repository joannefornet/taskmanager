from flask import Blueprint, jsonify, request, current_app
import datetime
import jwt
from functools import wraps
import db_adapter
from llm_service import LLMService

assistant_bp = Blueprint('assistant', __name__)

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

@assistant_bp.route('/chat', methods=['POST'])
@auth_required
def chat(current_user_id):
    """
    ユーザーからのメッセージを受け取り、LLMを使用して応答を生成するエンドポイント
    """
    req = request.get_json()
    user_message = req.get('message', '')
    
    # フロントエンドで抽出された行動傾向ルールを受け取る
    context_rules = req.get('context_rules', '')
    
    if not user_message:
        return jsonify({'error': 'Message is empty'}), 400

    # LLMサービスを呼び出し (コンテキストタイプ: chat)
    # llm_service.py 側でプロキシ設定やモデルの切り替え(Ollama/Bedrock)が行われます
    result = LLMService.generate_response(
        current_user_id, 
        user_message, 
        context_type='chat',
        context_rules=context_rules
    )
    
    if 'error' in result:
        # エラー時はフロントエンドに通知 (ステータス200で返し、UI側で吹き出し表示するなどハンドリング可能にする)
        return jsonify({
            'response': f"(システムエラー: {result['error']})",
            'character_image': 'worry'
        })

    return jsonify({
        'response': result['response'],
        'character_image': result['character_image']
    })

@assistant_bp.route('/daily-context', methods=['GET'])
@auth_required
def get_daily_context(current_user_id):
    """
    日次レポート（起動時の挨拶）用のデータを返すエンドポイント
    ※パフォーマンス改善のため、起動時のLLM自動生成は停止しています。
    """
    # ユーザー状態の更新 (ログイン日など) & 実績解除チェック
    db_adapter.check_and_unlock_achievements(current_user_id)
    status = db_adapter.get_user_assistant_status(current_user_id)
    
    today_str = datetime.date.today().strftime('%Y-%m-%d')
    is_first_login = (str(status['last_login_date']) != today_str)
    
    # 初回ログイン時に好感度ボーナスを付与
    if is_first_login:
        db_adapter.update_user_affection(current_user_id, 1, update_login_date=True)

    # 起動時のLLM生成をスキップして高速化
    dialogues = []
    
    # 【追加】過去の会話履歴を最大50件取得してフロントエンドのバックログ用に返す
    recent_logs = db_adapter.get_recent_chat_logs(current_user_id, limit=50)

    return jsonify({
        "mood": "normal",
        "affection": status['affection_point'],
        "current_character_id": status.get('current_character_id', 'chara01'),
        "current_background_id": status.get('current_background_id', 'room'),
        "dialogues": dialogues,
        "trivia": None, # 廃止された機能のためNone
        "summary": {},
        "history": recent_logs # 【追加】
    })

@assistant_bp.route('/check-tag-complete', methods=['POST'])
@auth_required
def check_tag_complete(current_user_id):
    """
    タグ（プロジェクト）完了イベントの判定と、お祝いメッセージの生成
    """
    req = request.get_json()
    tag = req.get('tag')
    if not tag: return jsonify({'error': 'No tag provided'}), 400
    
    # DB側で完了判定 (全タスクが完了しているか等)
    is_complete, total, est, actual = db_adapter.check_tag_completion(tag, current_user_id)
    
    if is_complete:
        # 好感度ボーナス (プロジェクト完了は大きめのボーナス)
        db_adapter.update_user_affection(current_user_id, 5)
        
        # LLMにお祝いメッセージを生成させる (コンテキストタイプ: cheer)
        result = LLMService.generate_response(current_user_id, f"プロジェクト「{tag}」を完了しました！", context_type='cheer')
        
        dialogues = [{
            'character_image': result.get('character_image', 'laugh'),
            'text_template': result.get('response', 'おめでとうございます！プロジェクト完了ですね！'),
            'sequence': 1
        }]
            
        return jsonify({
            'event': 'tag_complete', 
            'is_complete': True, 
            'dialogues': dialogues
        })
    return jsonify({'is_complete': False})

@assistant_bp.route('/random-talk', methods=['GET'])
@auth_required
def get_random_talk(current_user_id):
    """
    キャラクタークリック時の会話生成（雑談）
    """
    # ユーザーからの「話しかけ」としてLLMを呼び出し、状況に応じた雑談を生成させる
    result = LLMService.generate_response(current_user_id, "今の状況について一言コメントしてください。", context_type='chat')
    
    return jsonify({
        'character_image': result.get('character_image', 'normal'),
        'text_template': result.get('response', '...'),
        'sequence': 1
    })

@assistant_bp.route('/anniversary', methods=['GET'])
@auth_required
def get_anniversary(current_user_id):
    """
    記念日チェック & メッセージ生成
    特定の日に特別なメッセージを返すためのエンドポイント
    """
    today_str = datetime.date.today().strftime('%m-%d')
    
    # 特定の日付チェック（元日、クリスマスなど）
    special_prompt = ""
    if today_str == "01-01": special_prompt = "今日は元日です。新年の挨拶をしてください。"
    elif today_str == "12-25": special_prompt = "今日はクリスマスです。メリークリスマスと言ってください。"
    
    if special_prompt:
        result = LLMService.generate_response(current_user_id, special_prompt, context_type='chat')
        return jsonify([{
            'character_image': result.get('character_image', 'smile'),
            'text_template': result.get('response', ''),
            'sequence': 1
        }])
    
    return jsonify([])

@assistant_bp.route('/encyclopedia', methods=['GET'])
@auth_required
def get_encyclopedia(current_user_id):
    """図鑑データ（キャラクター、実績）の取得"""
    # 閲覧時にも実績解除判定を行っておく
    db_adapter.check_and_unlock_achievements(current_user_id)
    data = db_adapter.get_encyclopedia_data(current_user_id)
    return jsonify(data)

@assistant_bp.route('/settings', methods=['POST'])
@auth_required
def save_settings(current_user_id):
    """
    アシスタント設定（使用キャラ、背景）の保存
    """
    req = request.get_json()
    char_id = req.get('character_id')
    bg_id = req.get('background_id')
    db_adapter.update_assistant_settings(current_user_id, char_id, bg_id)
    return jsonify({'status': 'success'})

@assistant_bp.route('/debug/csv-benchmark', methods=['GET'])
@auth_required
def benchmark_csv_generation(current_user_id):
    """
    RAG用のCSV生成時間を計測するデバッグ用エンドポイント
    ブラウザから直接叩いて確認可能。
    """
    try:
        result = LLMService.measure_csv_generation_time(current_user_id)
        return jsonify({
            "status": "success",
            "message": "CSV Generation completed.",
            "benchmark_result": result
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500
