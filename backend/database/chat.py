import uuid
from psycopg2.extras import RealDictCursor
from .core import get_connection

# =============================================================================
# フレンド機能 (Friend/Follow System)
# =============================================================================

def search_users_by_id(query):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT u.user_id, u.display_name, u.bio, u.icon_path,
                       (SELECT g.name FROM group_members gm JOIN groups g ON gm.group_id = g.id WHERE gm.user_id = u.user_id AND g.group_type = 'base' LIMIT 1) as base_name
                FROM users u 
                WHERE u.user_id = %s
                ORDER BY u.user_id
                LIMIT 20
            """, (query,))
            return [dict(row) for row in cur.fetchall()]
    finally:
        conn.close()

def get_friendship_status(requester_id, target_id):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT * FROM friendships 
                WHERE (requester_id = %s AND addressee_id = %s)
                   OR (requester_id = %s AND addressee_id = %s)
            """, (requester_id, target_id, target_id, requester_id))
            return cur.fetchone()
    finally:
        conn.close()

def send_friend_request(requester_id, target_id):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO friendships (requester_id, addressee_id, status)
                VALUES (%s, %s, 'pending')
                ON CONFLICT (requester_id, addressee_id) DO NOTHING
            """, (requester_id, target_id))
        conn.commit()
    except Exception as e:
        conn.rollback(); raise e
    finally:
        conn.close()

def accept_friend_request(requester_id, addressee_id):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE friendships 
                SET status = 'accepted'
                WHERE requester_id = %s AND addressee_id = %s AND status = 'pending'
            """, (requester_id, addressee_id))
        conn.commit()
    except Exception as e:
        conn.rollback(); raise e
    finally:
        conn.close()

def get_friends_list(user_id):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT u.user_id, u.display_name, u.icon_path, u.bio,
                       (SELECT g.name FROM group_members gm JOIN groups g ON gm.group_id = g.id WHERE gm.user_id = u.user_id AND g.group_type = 'base' LIMIT 1) as base_name
                FROM users u
                JOIN friendships f ON (f.requester_id = u.user_id OR f.addressee_id = u.user_id)
                WHERE (f.requester_id = %s OR f.addressee_id = %s)
                  AND f.status = 'accepted'
                  AND u.user_id != %s
            """, (user_id, user_id, user_id))
            return [dict(row) for row in cur.fetchall()]
    finally:
        conn.close()

def get_incoming_requests(user_id):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT u.user_id, u.display_name, u.icon_path, f.created_at,
                       (SELECT g.name FROM group_members gm JOIN groups g ON gm.group_id = g.id WHERE gm.user_id = u.user_id AND g.group_type = 'base' LIMIT 1) as base_name
                FROM users u
                JOIN friendships f ON f.requester_id = u.user_id
                WHERE f.addressee_id = %s
                  AND f.status = 'pending'
            """, (user_id,))
            return [dict(row) for row in cur.fetchall()]
    finally:
        conn.close()

def get_outgoing_requests(user_id):
    """
    自分が送信して相手がまだ承認していないフレンド申請の一覧を取得します。
    """
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT u.user_id, u.display_name, u.icon_path, f.created_at,
                       (SELECT g.name FROM group_members gm JOIN groups g ON gm.group_id = g.id WHERE gm.user_id = u.user_id AND g.group_type = 'base' LIMIT 1) as base_name
                FROM users u
                JOIN friendships f ON f.addressee_id = u.user_id
                WHERE f.requester_id = %s
                  AND f.status = 'pending'
            """, (user_id,))
            return [dict(row) for row in cur.fetchall()]
    finally:
        conn.close()

# =============================================================================
# チャット機能 (Discord-like Chat)
# =============================================================================

def get_chat_channels(user_id):
    """
    ユーザーが参加しているチャンネル一覧を取得します。
    """
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            # 参加中のチャンネル情報を取得 (updated_at でソート)
            cur.execute("""
                SELECT 
                    c.id, c.type, c.name, c.created_at, c.updated_at,
                    m.last_read_at,
                    (SELECT content FROM chat_messages WHERE channel_id = c.id ORDER BY id DESC LIMIT 1) as last_message,
                    (SELECT created_at FROM chat_messages WHERE channel_id = c.id ORDER BY id DESC LIMIT 1) as last_message_at
                FROM chat_channels c
                JOIN chat_members m ON c.id = m.channel_id
                WHERE m.user_id = %s
                ORDER BY c.updated_at DESC
            """, (user_id,))
            channels = [dict(row) for row in cur.fetchall()]

            # 各チャンネルのメンバー情報などを付加
            for ch in channels:
                if ch['last_message_at']: ch['last_message_at'] = str(ch['last_message_at'])
                if ch['created_at']: ch['created_at'] = str(ch['created_at'])
                if ch['last_read_at']: ch['last_read_at'] = str(ch['last_read_at'])

                # メンバーリストを取得
                cur.execute("""
                    SELECT u.user_id, u.display_name, u.icon_path
                    FROM chat_members cm
                    JOIN users u ON cm.user_id = u.user_id
                    WHERE cm.channel_id = %s
                """, (ch['id'],))
                ch['members'] = [dict(row) for row in cur.fetchall()]

                # DMの場合は相手の名前をチャンネル名として設定
                if ch['type'] == 'dm':
                    partner = next((m for m in ch['members'] if m['user_id'] != user_id), None)
                    if partner:
                        ch['name'] = partner['display_name']
                        ch['icon_path'] = partner.get('icon_path')
                    else:
                        ch['name'] = "不明なユーザー"

                # 未読数の計算
                last_read = ch['last_read_at'] or '1970-01-01'
                cur.execute("""
                    SELECT COUNT(*) as unread_count 
                    FROM chat_messages 
                    WHERE channel_id = %s AND created_at > %s
                """, (ch['id'], last_read))
                ch['unread_count'] = cur.fetchone()['unread_count']

            return channels
    finally:
        conn.close()

def create_dm_channel(user_id, target_id):
    """1対1のDMチャンネルを作成（または既存取得）します。"""
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            # 既存のDMチャンネルがあるか確認
            cur.execute("""
                SELECT c.id FROM chat_channels c
                WHERE c.type = 'dm'
                AND EXISTS (SELECT 1 FROM chat_members m WHERE m.channel_id = c.id AND m.user_id = %s)
                AND EXISTS (SELECT 1 FROM chat_members m WHERE m.channel_id = c.id AND m.user_id = %s)
            """, (user_id, target_id))
            existing = cur.fetchone()
            
            if existing:
                return existing['id']

            # なければ新規作成
            new_id = str(uuid.uuid4())
            cur.execute("""
                INSERT INTO chat_channels (id, type, created_by)
                VALUES (%s, 'dm', %s)
            """, (new_id, user_id))
            
            # メンバー追加
            cur.execute("INSERT INTO chat_members (channel_id, user_id) VALUES (%s, %s)", (new_id, user_id))
            cur.execute("INSERT INTO chat_members (channel_id, user_id) VALUES (%s, %s)", (new_id, target_id))
            
            conn.commit()
            return new_id
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def create_group_channel(user_id, member_ids, name):
    """グループチャンネルを作成します。"""
    conn = get_connection()
    try:
        new_id = str(uuid.uuid4())
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO chat_channels (id, type, name, created_by)
                VALUES (%s, 'group', %s, %s)
            """, (new_id, name, user_id))
            
            # 作成者自身とメンバーを追加
            members_to_add = set(member_ids)
            members_to_add.add(user_id)
            
            for mid in members_to_add:
                cur.execute("INSERT INTO chat_members (channel_id, user_id) VALUES (%s, %s)", (new_id, mid))
        
        conn.commit()
        return new_id
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def post_message(user_id, channel_id, content):
    """メッセージを送信します。"""
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            # チャンネル参加確認
            cur.execute("SELECT 1 FROM chat_members WHERE channel_id = %s AND user_id = %s", (channel_id, user_id))
            if not cur.fetchone():
                raise Exception("Unauthorized to post in this channel")

            cur.execute("""
                INSERT INTO chat_messages (channel_id, user_id, content)
                VALUES (%s, %s, %s)
                RETURNING id, created_at
            """, (channel_id, user_id, content))
            msg = cur.fetchone()
            
            # 送信者は既読状態を最新に更新
            cur.execute("""
                UPDATE chat_members 
                SET last_read_at = %s 
                WHERE channel_id = %s AND user_id = %s
            """, (msg['created_at'], channel_id, user_id))
            
            # チャンネルの更新日時も更新
            cur.execute("UPDATE chat_channels SET updated_at = %s WHERE id = %s", (msg['created_at'], channel_id))
            
        conn.commit()
        
        # APIレスポンス用にdatetimeを文字列に変換
        if msg and msg.get('created_at'):
            msg['created_at'] = str(msg['created_at'])
            
        return msg
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def get_messages(channel_id, limit=50, after_id=None):
    """メッセージ履歴を取得します。"""
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            sql = """
                SELECT m.id, m.content, m.created_at, m.user_id, u.display_name, u.icon_path
                FROM chat_messages m
                JOIN users u ON m.user_id = u.user_id
                WHERE m.channel_id = %s
            """
            params = [channel_id]
            
            if after_id:
                sql += " AND m.id > %s"
                params.append(after_id)
            
            sql += " ORDER BY m.id DESC LIMIT %s"
            params.append(limit)
            
            cur.execute(sql, tuple(params))
            messages = [dict(row) for row in cur.fetchall()]
            
            for m in messages:
                m['created_at'] = str(m['created_at'])
            
            return list(reversed(messages))
    finally:
        conn.close()

def mark_channel_read(user_id, channel_id):
    """チャンネルの既読日時を現在時刻に更新します。"""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE chat_members 
                SET last_read_at = CURRENT_TIMESTAMP 
                WHERE channel_id = %s AND user_id = %s
            """, (channel_id, user_id))
        conn.commit()
    finally:
        conn.close()

def search_users_for_chat(current_user_id, query):
    """
    チャット用にユーザーを検索します。
    - 知人（フレンドまたは同じグループのメンバー）: 部分一致検索
    - それ以外: 完全一致検索
    """
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            like_query = f"%{query}%"
            
            sql = """
                WITH known_users AS (
                    SELECT f.requester_id AS uid FROM friendships f WHERE f.addressee_id = %s AND f.status = 'accepted'
                    UNION
                    SELECT f.addressee_id AS uid FROM friendships f WHERE f.requester_id = %s AND f.status = 'accepted'
                    UNION
                    SELECT cm.user_id AS uid
                    FROM chat_members cm
                    WHERE cm.channel_id IN (
                        SELECT channel_id FROM chat_members WHERE user_id = %s
                    ) AND cm.user_id != %s
                )
                SELECT u.user_id, u.display_name, u.icon_path,
                       (SELECT g.name FROM group_members gm JOIN groups g ON gm.group_id = g.id WHERE gm.user_id = u.user_id AND g.group_type = 'base' LIMIT 1) as base_name,
                       CASE WHEN k.uid IS NOT NULL THEN TRUE ELSE FALSE END as is_known
                FROM users u
                LEFT JOIN known_users k ON u.user_id = k.uid
                WHERE u.user_id != %s
                  AND (
                    (k.uid IS NOT NULL AND (u.user_id ILIKE %s OR u.display_name ILIKE %s))
                    OR
                    (k.uid IS NULL AND u.user_id = %s)
                  )
                LIMIT 20
            """
            
            params = (
                current_user_id, current_user_id,  # friendships
                current_user_id, current_user_id,  # chat_members
                current_user_id,                   # WHERE user_id !=
                like_query, like_query,            # ILIKE (known)
                query                              # = (unknown)
            )
            
            cur.execute(sql, params)
            return [dict(row) for row in cur.fetchall()]
    finally:
        conn.close()
