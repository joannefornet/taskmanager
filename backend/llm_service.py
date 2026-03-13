import os
import requests
import json
import re
import datetime
import time
import csv
from db_adapter import get_character_info, get_recent_chat_logs, save_chat_log, analyze_user_context, fetch_full_data_for_rag

# =============================================================================
# 環境設定 & 定数定義
# =============================================================================

# 【重要】プロキシ環境下でのローカル通信対策
os.environ['NO_PROXY'] = '127.0.0.1,localhost'

# LLMプロバイダーの選択 ('ollama', 'groq', 'bedrock')
LLM_PROVIDER = os.environ.get("LLM_PROVIDER", "ollama")

# 各プロバイダー用の設定値
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434/api/generate")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")

# 使用するモデル名の決定
if LLM_PROVIDER == "groq":
    DEFAULT_MODEL = "llama-3.1-70b-versatile"
elif LLM_PROVIDER == "bedrock":
    DEFAULT_MODEL = "meta.llama3-8b-instruct-v1:0"
else:
    DEFAULT_MODEL = "llama3.1"

MODEL_NAME = os.environ.get("LLM_MODEL", DEFAULT_MODEL)

# ディレクトリパス設定
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOCS_DIR = os.path.join(BASE_DIR, 'docs')
PROMPTS_DIR = os.path.join(BASE_DIR, 'prompts')
TEMP_DIR = os.path.join(BASE_DIR, 'temp') # CSV出力用の一時ディレクトリ
SYSTEM_PROMPT_FILE = os.path.join(PROMPTS_DIR, 'system_prompt.txt')

# 一時ディレクトリがなければ作成
if not os.path.exists(TEMP_DIR):
    os.makedirs(TEMP_DIR)

class LLMService:
    """
    LLM (Large Language Model) との対話、プロンプト構築、RAG検索を管理するサービスクラス。
    CSVベースの簡易RAG機能を搭載しています。
    """

    @staticmethod
    def _read_docs():
        """docsディレクトリ内のマニュアル等を読み込みます（静的ナレッジ）。"""
        docs = []
        if not os.path.isdir(DOCS_DIR):
            return docs
        
        for root, _, files in os.walk(DOCS_DIR):
            for file in files:
                if file.endswith((".md", ".txt")):
                    path = os.path.join(root, file)
                    try:
                        with open(path, "r", encoding="utf-8") as f:
                            docs.append({"filename": file, "content": f.read()})
                    except Exception as e:
                        print(f"Warning: Failed to read doc {file}: {e}")
        return docs

    @staticmethod
    def _manual_rag_search(query: str, max_results=3):
        """マニュアル（docsフォルダ）からの検索機能"""
        if not query: return ""
        docs = LLMService._read_docs()
        if not docs: return ""

        keywords = [w for w in re.split(r'\s+', query) if len(w) > 1]
        if not keywords: return ""

        hits = []
        for doc in docs:
            lines = doc["content"].split('\n')
            for i, line in enumerate(lines):
                score = sum(1 for k in keywords if k.lower() in line.lower())
                if score > 0:
                    start = max(0, i - 2)
                    end = min(len(lines), i + 4)
                    snippet = "\n".join(lines[start:end])
                    hits.append({"score": score, "source": doc["filename"], "text": snippet})

        hits.sort(key=lambda x: x["score"], reverse=True)
        top_hits = hits[:max_results]
        
        if not top_hits: return ""
        context_text = "\n".join([f"Source: {h['source']}\n---\n{h['text']}\n---" for h in top_hits])
        return f"\n[マニュアル参照情報]\n{context_text}\n"

    # =========================================================================
    # CSV RAG 機能 (ユーザーデータ検索)
    # =========================================================================

    @staticmethod
    def _generate_csvs(user_id):
        """
        DBから全データを取得し、RAG検索用のCSVファイルを生成します。
        チャットのたびに呼び出され、最新状態を反映します。
        """
        # 1. DBから全データを取得
        data = fetch_full_data_for_rag(user_id)
        
        # 2. Tasks CSV出力
        tasks = data.get('tasks', [])
        tasks_csv_path = os.path.join(TEMP_DIR, f'user_{user_id}_tasks.csv')
        if tasks:
            keys = tasks[0].keys()
            with open(tasks_csv_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=keys)
                writer.writeheader()
                writer.writerows(tasks)
        
        # 3. Project Settings CSV出力
        settings = data.get('project_settings', [])
        settings_csv_path = os.path.join(TEMP_DIR, f'user_{user_id}_settings.csv')
        if settings:
            keys = settings[0].keys()
            with open(settings_csv_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=keys)
                writer.writeheader()
                writer.writerows(settings)
        
        # 4. Project Reviews CSV出力
        reviews = data.get('project_reviews', [])
        reviews_csv_path = os.path.join(TEMP_DIR, f'user_{user_id}_reviews.csv')
        if reviews:
            keys = reviews[0].keys()
            with open(reviews_csv_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=keys)
                writer.writeheader()
                writer.writerows(reviews)
        
        return tasks_csv_path # 検索で使うメインファイルのパスを返す

    @staticmethod
    def _search_csv_rag(user_id, query, max_results=30):
        """
        生成されたCSVファイルに対して、簡易的なキーワード検索を行います。
        AIには「ヒットした行」のみを渡します。
        """
        csv_path = os.path.join(TEMP_DIR, f'user_{user_id}_tasks.csv')
        if not os.path.exists(csv_path) or not query:
            return ""

        # 検索キーワードの抽出 (スペース区切り)
        keywords = [w for w in re.split(r'\s+', query) if len(w) > 1]
        if not keywords:
            return ""

        hits = []
        try:
            with open(csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # 検索対象のカラム: タスク名(text), ステータス(status), タグ(tags), コメント(comments)
                    content = f"{row.get('text', '')} {row.get('tags', '')} {row.get('status', '')} {row.get('comments', '')}"
                    
                    # 簡易スコアリング: キーワードが含まれる数
                    score = sum(1 for k in keywords if k.lower() in content.lower())
                    
                    if score > 0:
                        # ヒットしたら整形してリストに追加
                        # AIが見やすい形式に変換
                        formatted_text = (
                            f"- [ID:{row.get('id')}] {row.get('text')} "
                            f"(Status: {row.get('status')}, Date: {row.get('start_date')}, Tags: {row.get('tags')})"
                        )
                        hits.append({"score": score, "text": formatted_text, "date": row.get('start_date') or "9999-99-99"})
        except Exception as e:
            print(f"CSV Search Error: {e}")
            return ""

        # スコアが高い順、次に日付が新しい順にソート
        hits.sort(key=lambda x: (x["score"], x["date"]), reverse=True)
        
        # 上位N件を取得
        top_hits = hits[:max_results]

        if not top_hits:
            return ""

        result_text = "\n".join([h["text"] for h in top_hits])
        return f"\n[過去のタスク検索結果 (関連度順)]\n{result_text}\n(※上記は全データではなく、質問に関連する一部のデータです)\n"

    # =========================================================================
    # プロンプト構築 & 生成メイン
    # =========================================================================

    @staticmethod
    def _load_prompt_template():
        if not os.path.exists(SYSTEM_PROMPT_FILE):
            return "あなたは{char_name}です。日本語で答えてください。\n{analysis_block}"
        try:
            with open(SYSTEM_PROMPT_FILE, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            print(f"Error reading prompt file: {e}")
            return "Error loading system prompt."

    @staticmethod
    def _build_system_prompt(user_id, char_id, analysis_data=None, manual_context="", csv_context="", context_rules=""):
        from db_adapter import get_character_info
        
        char = get_character_info(char_id)
        if not char:
            char = {
                "name": "アシスタント",
                "description": "丁寧な口調でユーザーをサポートするAIアシスタント。",
                "likes": "整理整頓",
                "dislikes": "遅延"
            }

        # 短期記憶 (直近の進行中タスク)
        analysis_block = ""
        if analysis_data:
            user = analysis_data.get('user', {})
            tasks = analysis_data.get('tasks', [])
            stats = analysis_data.get('stats', {})

            task_list_str = ""
            if tasks:
                for t in tasks:
                    status_mark = "★" if t['status'] == 'doing' else "・"
                    date_info = f" (開始:{t['start_date']})" if t['start_date'] else ""
                    task_list_str += f"{status_mark} {t['text']} [{t['priority']}]{date_info}\n"
            else:
                task_list_str = "現在、進行中のタスクはありません。"

            analysis_block = f"""
[ユーザー情報]
名前: {user.get('display_name', 'ユーザー')}
所属: {user.get('department', 'なし')}

[現在の状況(短期記憶)]
日時: {analysis_data.get('date', '不明')}
遅延タスク数: {stats.get('delayed_count', 0)}件

[注目のタスクリスト(進行中)]
{task_list_str}
"""

        template = LLMService._load_prompt_template()
        prompt = template.format(
            char_name=char['name'],
            char_description=char['description'],
            char_likes=char['likes'] or 'なし',
            char_dislikes=char['dislikes'] or 'なし',
            current_time=datetime.datetime.now().strftime("%H:%M"),
            analysis_block=analysis_block,
            rag_block=f"{manual_context}\n{csv_context}", # マニュアルとCSV検索結果を結合
            context_rules=context_rules # 【追加】ユーザー行動傾向ルール
        )

        return prompt

    @staticmethod
    def measure_csv_generation_time(user_id):
        """デバッグ用: CSV生成時間を計測して返す"""
        start_time = time.time()
        LLMService._generate_csvs(user_id)
        end_time = time.time()
        return {"elapsed_time": end_time - start_time}

    @staticmethod
    def generate_response(user_id, user_message, context_type='chat', context_rules=""):
        """
        メイン処理:
        1. DBから最新データを取得しCSV生成
        2. ユーザーの質問でCSVを検索 (RAG)
        3. 短期記憶(analyze_user_context)を取得
        4. フロントエンドからの行動傾向(context_rules)を受け取る
        5. プロンプトを構築してLLMに投げる
        """
        
        # 1. 【CSV生成】質問が来た瞬間に最新データをCSV化
        # ※ここが「何万件あってもOK」にするための重要ポイント
        LLMService._generate_csvs(user_id)

        # 2. 【CSV検索】ユーザーのメッセージでCSV内を検索 (RAG)
        csv_rag_context = ""
        if user_message:
            csv_rag_context = LLMService._search_csv_rag(user_id, user_message)

        # 3. 短期記憶(コンテキスト)の分析
        analysis_data = analyze_user_context(user_id)
        from db_adapter import get_user_assistant_status
        status = get_user_assistant_status(user_id)
        
        # 4. マニュアル検索
        manual_context = LLMService._manual_rag_search(user_message) if user_message else ""
        
        # 5. システムプロンプト構築 (CSV検索結果と行動傾向ルールを含める)
        system_prompt = LLMService._build_system_prompt(
            user_id, 
            status['current_character_id'], 
            analysis_data, 
            manual_context,
            csv_rag_context,
            context_rules=context_rules # 【追加】
        )

        messages = [{"role": "system", "content": system_prompt}]
        history = get_recent_chat_logs(user_id, limit=4)
        for log in history:
            messages.append({"role": log['role'], "content": log['content']})

        if user_message:
            messages.append({"role": "user", "content": user_message})
        elif context_type == 'daily_report':
            messages.append({"role": "user", "content": "私のタスク状況を見て、今日の日報（挨拶と予定）をお願い。"})
        elif context_type == 'cheer':
             messages.append({"role": "user", "content": "タスク完了！褒めて！"})

        try:
            ai_content = ""
            if LLM_PROVIDER == 'groq':
                ai_content = LLMService._call_groq(messages)
            elif LLM_PROVIDER == 'bedrock':
                ai_content = LLMService._call_bedrock(messages)
            else:
                ai_content = LLMService._call_ollama(messages)

            if not ai_content:
                return {"error": "AIからの応答が空でした。"}

            if user_message:
                save_chat_log(user_id, 'user', user_message)
            
            meta = json.dumps({"delayed": analysis_data.get('stats', {}).get('delayed_count', 0)})
            save_chat_log(user_id, 'assistant', ai_content, meta)

            return {
                "response": ai_content,
                "character_image": _determine_expression(ai_content, analysis_data)
            }

        except Exception as e:
            print(f"LLM Error ({LLM_PROVIDER}): {e}")
            return {"error": "AI処理中にエラーが発生しました。"}

    # --- 各プロバイダーの実装 ---

    @staticmethod
    def _call_ollama(messages):
        chat_url = OLLAMA_URL.replace("/api/generate", "/api/chat")
        payload = {
            "model": MODEL_NAME,
            "messages": messages,
            "stream": False,
            "options": {"num_predict": 250, "temperature": 0.7}
        }
        print(f"Sending request to Ollama: {chat_url} (Model: {MODEL_NAME})")
        response = requests.post(chat_url, json=payload, timeout=300)
        response.raise_for_status()
        return response.json().get('message', {}).get('content', '')

    @staticmethod
    def _call_groq(messages):
        try: from groq import Groq
        except ImportError: raise ImportError("Groqを使用するには 'groq' ライブラリが必要です。")
        if not GROQ_API_KEY: raise ValueError("Groq API Key is not set.")
        client = Groq(api_key=GROQ_API_KEY)
        completion = client.chat.completions.create(
            messages=messages, model=MODEL_NAME, temperature=0.7, max_tokens=250
        )
        return completion.choices[0].message.content

    @staticmethod
    def _call_bedrock(messages):
        try: import boto3; from botocore.exceptions import ClientError
        except ImportError: raise ImportError("AWS Bedrockを使用するには 'boto3' ライブラリが必要です。")
        client = boto3.client("bedrock-runtime", region_name=AWS_REGION)
        system_prompts = []
        conversation_messages = []
        for msg in messages:
            if msg['role'] == 'system': system_prompts.append({"text": msg['content']})
            else: conversation_messages.append({"role": msg['role'], "content": [{"text": msg['content']}]})
        print(f"Sending request to AWS Bedrock (Model: {MODEL_NAME})")
        try:
            response = client.converse(
                modelId=MODEL_NAME, messages=conversation_messages, system=system_prompts,
                inferenceConfig={"maxTokens": 250, "temperature": 0.7, "topP": 0.9}
            )
            return "".join([block['text'] for block in response['output']['message']['content'] if 'text' in block])
        except ClientError as e: print(f"AWS Bedrock ClientError: {e}"); raise e

def _determine_expression(text, analysis_data):
    if any(w in text for w in ["遅れ", "大変", "無理", "心配", "残念", "エラー", "謝罪"]): return "worry"
    if any(w in text for w in ["怒", "だめ", "ダメ", "警告", "注意"]): return "angry"
    if any(w in text for w in ["泣", "悲しい", "つらい"]): return "wail"
    if any(w in text for w in ["おめでとう", "すごい", "完了", "お疲れ", "素晴らしい"]): return "smile"
    if any(w in text for w in ["わーい", "やった", "大好き", "最高"]): return "laugh"
    stats = analysis_data.get('stats', {})
    workload = analysis_data.get('workload', {})
    if stats.get('delayed_count', 0) > 3: return "worry"
    if workload.get('status') == 'overwork': return "worry"
    return "normal"
