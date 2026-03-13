import uuid
from psycopg2.extras import RealDictCursor
from werkzeug.security import generate_password_hash, check_password_hash
from .core import get_connection

# =============================================================================
# 1. ユーザー認証・管理 (User Management)
# =============================================================================

def _sync_user_base(cur, user_id, base_name):
    """
    ユーザーのBase所属を同期する内部関数。
    Adminによる作成・編集時に呼び出されます。
    """
    # 既存のBase所属をすべて解除
    cur.execute("""
        DELETE FROM group_members 
        WHERE user_id = %s AND group_id IN (
            SELECT id FROM groups WHERE group_type = 'base'
        )
    """, (user_id,))
    
    if not base_name or not base_name.strip():
        return
        
    base_name = base_name.strip()
    
    # 指定された名前のBaseが存在するか確認
    cur.execute("SELECT id FROM groups WHERE group_type = 'base' AND name = %s", (base_name,))
    grp = cur.fetchone()
    
    if grp:
        # [修正] RealDictCursorと通常のCursorのどちらでも動作するように対応
        # 通常のカーソルの場合はタプルが返るため、TypeErrorが発生する不具合を修正
        group_id = grp['id'] if isinstance(grp, dict) else grp[0]
    else:
        # なければ新規作成 (オーナーはadminとする)
        group_id = str(uuid.uuid4())
        cur.execute("""
            INSERT INTO groups (id, name, group_type, description, created_by)
            VALUES (%s, %s, 'base', '', 'admin')
        """, (group_id, base_name))
        
    # メンバーとして追加 (一般権限: 0)
    cur.execute("""
        INSERT INTO group_members (group_id, user_id, role_level)
        VALUES (%s, %s, 0)
    """, (group_id, user_id))


def init_admin_user():
    """
    初回起動時に管理者ユーザー(admin)が存在しなければ作成します。
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT count(*) FROM users WHERE user_id = 'admin'")
            if cur.fetchone()[0] == 0:
                p_hash = generate_password_hash('admin')
                # Adminは最強権限(Tier 1)で作成。departmentカラムは廃止予定のためNULL
                cur.execute(
                    "INSERT INTO users (user_id, display_name, department, password_hash, tier, visibility) VALUES (%s, %s, NULL, %s, 1, 'public')",
                    ('admin', '管理者用アカウント', p_hash)
                )
        conn.commit()
    except Exception:
        conn.rollback()
    finally:
        conn.close()

def authenticate_user(user_id, password):
    """ユーザーIDとパスワードで認証を行い、成功すればユーザー情報を返します。"""
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            # 既存の department カラムの代わりに、所属している Base グループの名前を取得
            cur.execute("""
                SELECT u.*, 
                       (SELECT g.name FROM group_members gm JOIN groups g ON gm.group_id = g.id WHERE gm.user_id = u.user_id AND g.group_type = 'base' LIMIT 1) as base_name
                FROM users u WHERE u.user_id = %s
            """, (user_id,))
            user = cur.fetchone()
            if user and check_password_hash(user['password_hash'], password):
                return {
                    "user_id": user['user_id'],
                    "display_name": user['display_name'],
                    "base_name": user['base_name'], # departmentからbase_nameへ完全変更
                    "bio": user.get('bio', ''),
                    "icon_path": user.get('icon_path', ''),
                    "tier": user.get('tier', 4),
                    "visibility": user.get('visibility', 'public'),
                    "is_admin": (user['user_id'] == 'admin')
                }
    finally:
        conn.close()
    return None

def get_user_info(user_id):
    """指定されたユーザーIDの公開プロフィール情報を取得します。"""
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT u.user_id, u.display_name, u.bio, u.icon_path, u.tier, u.visibility,
                       (SELECT g.name FROM group_members gm JOIN groups g ON gm.group_id = g.id WHERE gm.user_id = u.user_id AND g.group_type = 'base' LIMIT 1) as base_name
                FROM users u WHERE u.user_id = %s
            """, (user_id,))
            return cur.fetchone()
    finally:
        conn.close()

def update_user_profile(user_id, display_name, bio, icon_path=None, visibility=None):
    """ユーザープロフィールを更新します。"""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            update_fields = ["display_name = %s", "bio = %s"]
            params = [display_name, bio]

            if icon_path is not None:
                update_fields.append("icon_path = %s")
                params.append(icon_path)
                
            if visibility is not None:
                update_fields.append("visibility = %s")
                params.append(visibility)

            params.append(user_id)
            sql = f"UPDATE users SET {', '.join(update_fields)} WHERE user_id = %s"
            cur.execute(sql, tuple(params))
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def update_admin_user(target_user_id, tier=None, visibility=None, base_name=None):
    """管理者による他ユーザーの権限設定・所属Base更新用"""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            update_fields = []
            params = []
            if tier is not None:
                update_fields.append("tier = %s")
                params.append(tier)
            if visibility is not None:
                update_fields.append("visibility = %s")
                params.append(visibility)
                
            if update_fields:
                params.append(target_user_id)
                sql = f"UPDATE users SET {', '.join(update_fields)} WHERE user_id = %s"
                cur.execute(sql, tuple(params))

            # 所属Baseの更新処理
            if base_name is not None:
                _sync_user_base(cur, target_user_id, base_name)

        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def update_user_password(user_id, new_password):
    """パスワードを変更します。"""
    conn = get_connection()
    try:
        p_hash = generate_password_hash(new_password)
        with conn.cursor() as cur:
            cur.execute("UPDATE users SET password_hash = %s WHERE user_id = %s", (p_hash, user_id))
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def get_all_users():
    """全ユーザーリストを取得します。"""
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT u.user_id, u.display_name, u.icon_path, u.tier, u.visibility,
                       (SELECT g.name FROM group_members gm JOIN groups g ON gm.group_id = g.id WHERE gm.user_id = u.user_id AND g.group_type = 'base' LIMIT 1) as base_name
                FROM users u ORDER BY u.user_id
            """)
            return [dict(row) for row in cur.fetchall()]
    finally:
        conn.close()

def create_user(user_id, display_name, base_name, password, tier=4):
    """新規ユーザーを作成し、指定されたBaseに参加させます。"""
    conn = get_connection()
    try:
        p_hash = generate_password_hash(password)
        with conn.cursor() as cur:
            # usersテーブルのdepartmentは今後使用しないためNULLを設定
            cur.execute(
                "INSERT INTO users (user_id, display_name, department, password_hash, tier, visibility) VALUES (%s, %s, NULL, %s, %s, 'public')", 
                (user_id, display_name, p_hash, tier)
            )
            # Baseグループへの参加同期
            _sync_user_base(cur, user_id, base_name)
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def delete_user(user_id):
    """ユーザーを削除します。"""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM users WHERE user_id = %s", (user_id,))
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()
