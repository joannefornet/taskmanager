import uuid
import json
from psycopg2.extras import RealDictCursor
from .core import get_connection

# =============================================================================
# グループ管理 (Base / Tent) API
# =============================================================================

def create_group(user_id, name, group_type, description='', icon_path=None, header_path=None, visibility='public'):
    """
    新しいグループ(Base/Tent)を作成し、作成者を管理者(Lv3)として登録します。
    """
    if group_type not in ['base', 'tent']:
        raise ValueError("Invalid group type")
        
    conn = get_connection()
    try:
        new_id = str(uuid.uuid4())
        with conn.cursor() as cur:
            # Base作成の場合、ユーザーがすでに他のBaseに所属していないかチェック
            if group_type == 'base':
                cur.execute("""
                    SELECT 1 FROM group_members gm
                    JOIN groups g ON gm.group_id = g.id
                    WHERE gm.user_id = %s AND g.group_type = 'base'
                """, (user_id,))
                if cur.fetchone():
                    raise Exception("ユーザーはすでに別のBaseに所属しています")

            # グループ作成
            cur.execute("""
                INSERT INTO groups (id, name, group_type, description, icon_path, header_path, visibility, created_by)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (new_id, name, group_type, description, icon_path, header_path, visibility, user_id))
            
            # 作成者を管理者(Lv3)としてメンバーに追加
            cur.execute("""
                INSERT INTO group_members (group_id, user_id, role_level, custom_title)
                VALUES (%s, %s, 3, 'オーナー')
            """, (new_id, user_id))
            
        conn.commit()
        return new_id
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def update_group(group_id, user_id, updates):
    """
    グループ情報を更新します。（権限Lv2以上が必要）
    """
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            # 権限チェック
            cur.execute("SELECT role_level FROM group_members WHERE group_id = %s AND user_id = %s", (group_id, user_id))
            member = cur.fetchone()
            if not member or member['role_level'] < 2:
                raise Exception("グループ情報を編集する権限がありません")

            update_fields = []
            params = []
            for field in ['name', 'description', 'icon_path', 'header_path', 'visibility']:
                if field in updates and updates[field] is not None:
                    update_fields.append(f"{field} = %s")
                    params.append(updates[field])
            
            if not update_fields:
                return

            params.append(group_id)
            sql = f"UPDATE groups SET {', '.join(update_fields)} WHERE id = %s"
            cur.execute(sql, tuple(params))
            
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def delete_group(group_id, user_id):
    """
    グループを削除します。（権限Lv3が必要）
    """
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT role_level FROM group_members WHERE group_id = %s AND user_id = %s", (group_id, user_id))
            member = cur.fetchone()
            if not member or member['role_level'] < 3:
                raise Exception("グループを削除する権限がありません")

            cur.execute("DELETE FROM groups WHERE id = %s", (group_id,))
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def get_group_info(group_id, user_id=None):
    """
    グループの基本情報と統計情報(稼働時間等)を取得します。
    """
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT * FROM groups WHERE id = %s", (group_id,))
            group = cur.fetchone()
            if not group:
                return None
                
            # 非公開チェック (所属していなければ弾く)
            if group['visibility'] == 'private' and user_id:
                cur.execute("SELECT 1 FROM group_members WHERE group_id = %s AND user_id = %s", (group_id, user_id))
                if not cur.fetchone():
                    return None # 見えないようにする
                    
            if group['created_at']:
                group['created_at'] = str(group['created_at'])

            # メンバー数と統計情報の計算
            cur.execute("SELECT user_id FROM group_members WHERE group_id = %s", (group_id,))
            members = [row['user_id'] for row in cur.fetchall()]
            group['member_count'] = len(members)

            # 所属メンバーのタスク完了実績時間を集計
            total_actual_hours = 0.0
            if members:
                cur.execute("SELECT daily_hours FROM tasks WHERE assignee_id = ANY(%s) AND is_deleted = FALSE", (members,))
                tasks = cur.fetchall()
                for t in tasks:
                    if t['daily_hours']:
                        try:
                            logs = json.loads(t['daily_hours']) if isinstance(t['daily_hours'], str) else t['daily_hours']
                            total_actual_hours += sum(float(l.get('hours', 0)) for l in logs)
                        except:
                            pass
            
            group['total_actual_hours'] = round(total_actual_hours, 1)
            group['average_actual_hours'] = round(total_actual_hours / len(members), 1) if members else 0.0

            # 自分が所属している場合、自分の権限を付加
            if user_id:
                cur.execute("SELECT role_level, custom_title FROM group_members WHERE group_id = %s AND user_id = %s", (group_id, user_id))
                my_role = cur.fetchone()
                if my_role:
                    group['my_role_level'] = my_role['role_level']
                    group['my_custom_title'] = my_role['custom_title']
                    group['is_member'] = True
                else:
                    group['is_member'] = False
                    
            return group
    finally:
        conn.close()

def get_user_groups(user_id):
    """
    ユーザーが所属しているグループ一覧を取得します。
    """
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT g.*, gm.role_level, gm.custom_title, gm.joined_at 
                FROM groups g
                JOIN group_members gm ON g.id = gm.group_id
                WHERE gm.user_id = %s
                ORDER BY g.group_type ASC, gm.joined_at DESC
            """, (user_id,))
            groups = [dict(row) for row in cur.fetchall()]
            for g in groups:
                if g['created_at']: g['created_at'] = str(g['created_at'])
                if g['joined_at']: g['joined_at'] = str(g['joined_at'])
            return groups
    finally:
        conn.close()

def search_groups(query, group_type=None):
    """
    公開グループを検索します。
    """
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            sql = "SELECT id, name, group_type, description, icon_path, visibility FROM groups WHERE visibility = 'public'"
            params = []
            if query:
                sql += " AND (name ILIKE %s OR description ILIKE %s)"
                pattern = f"%{query}%"
                params.extend([pattern, pattern])
            if group_type:
                sql += " AND group_type = %s"
                params.append(group_type)
            
            sql += " ORDER BY created_at DESC LIMIT 50"
            cur.execute(sql, tuple(params))
            return [dict(row) for row in cur.fetchall()]
    finally:
        conn.close()

def get_group_members(group_id, req_user_id=None):
    """
    グループのメンバー一覧を取得します。
    """
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            # 非公開グループの場合は所属チェック
            cur.execute("SELECT visibility FROM groups WHERE id = %s", (group_id,))
            grp = cur.fetchone()
            if not grp: return []
            
            if grp['visibility'] == 'private' and req_user_id:
                cur.execute("SELECT 1 FROM group_members WHERE group_id = %s AND user_id = %s", (group_id, req_user_id))
                if not cur.fetchone():
                    return [] # 権限なし

            cur.execute("""
                SELECT u.user_id, u.display_name, u.icon_path, u.tier, 
                       gm.role_level, gm.custom_title, gm.joined_at
                FROM group_members gm
                JOIN users u ON gm.user_id = u.user_id
                WHERE gm.group_id = %s
                ORDER BY gm.role_level DESC, gm.joined_at ASC
            """, (group_id,))
            members = [dict(row) for row in cur.fetchall()]
            for m in members:
                if m['joined_at']: m['joined_at'] = str(m['joined_at'])
            return members
    finally:
        conn.close()

def join_group(group_id, user_id):
    """
    Tentグループに直接入会します。
    Baseの場合は request_join_base() を使用してください。
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT group_type, visibility FROM groups WHERE id = %s", (group_id,))
            grp = cur.fetchone()
            if not grp:
                raise Exception("グループが存在しません")
            if grp[0] == 'base':
                raise Exception("Baseへの入会は申請が必要です")
            
            cur.execute("""
                INSERT INTO group_members (group_id, user_id, role_level)
                VALUES (%s, %s, 0)
                ON CONFLICT (group_id, user_id) DO NOTHING
            """, (group_id, user_id))
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def request_join_base(group_id, user_id):
    """
    Baseへの入会申請を行います。
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT group_type FROM groups WHERE id = %s", (group_id,))
            grp = cur.fetchone()
            if not grp or grp[0] != 'base':
                raise Exception("申請対象がBaseではありません")

            # すでに他のBaseに所属していないかチェック
            cur.execute("""
                SELECT 1 FROM group_members gm
                JOIN groups g ON gm.group_id = g.id
                WHERE gm.user_id = %s AND g.group_type = 'base'
            """, (user_id,))
            if cur.fetchone():
                raise Exception("すでに他のBaseに所属しています")

            cur.execute("""
                INSERT INTO group_requests (group_id, user_id, status)
                VALUES (%s, %s, 'pending')
                ON CONFLICT (group_id, user_id) DO UPDATE SET status = 'pending', requested_at = CURRENT_TIMESTAMP
            """, (group_id, user_id))
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def handle_join_request(request_id, operator_id, action):
    """
    Base入会申請を承認(approve)または拒否(reject)します。（権限Lv1以上必要）
    """
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT * FROM group_requests WHERE id = %s", (request_id,))
            req = cur.fetchone()
            if not req or req['status'] != 'pending':
                raise Exception("無効なリクエストです")
                
            group_id = req['group_id']
            target_user_id = req['user_id']

            cur.execute("SELECT role_level FROM group_members WHERE group_id = %s AND user_id = %s", (group_id, operator_id))
            operator = cur.fetchone()
            if not operator or operator['role_level'] < 1:
                raise Exception("承認/拒否する権限がありません")

            if action == 'approve':
                # Base重複チェックをここでも行う
                cur.execute("""
                    SELECT 1 FROM group_members gm
                    JOIN groups g ON gm.group_id = g.id
                    WHERE gm.user_id = %s AND g.group_type = 'base'
                """, (target_user_id,))
                if cur.fetchone():
                    raise Exception("対象ユーザーはすでに別のBaseに所属しています")

                cur.execute("INSERT INTO group_members (group_id, user_id, role_level) VALUES (%s, %s, 0)", (group_id, target_user_id))
                cur.execute("UPDATE group_requests SET status = 'approved' WHERE id = %s", (request_id,))
            elif action == 'reject':
                cur.execute("UPDATE group_requests SET status = 'rejected' WHERE id = %s", (request_id,))
            
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def leave_group(group_id, user_id):
    """
    グループから退会します。
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM group_members WHERE group_id = %s AND user_id = %s", (group_id, user_id))
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def remove_member(group_id, target_user_id, operator_id):
    """
    メンバーを強制退会させます。（権限Lv3が必要）
    """
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT role_level FROM group_members WHERE group_id = %s AND user_id = %s", (group_id, operator_id))
            operator = cur.fetchone()
            if not operator or operator['role_level'] < 3:
                raise Exception("強制退会させる権限がありません")
            
            # 管理者は退会させられないようにする（オーナー保護）
            cur.execute("SELECT role_level FROM group_members WHERE group_id = %s AND user_id = %s", (group_id, target_user_id))
            target = cur.fetchone()
            if target and target['role_level'] >= 3:
                 raise Exception("管理者(Lv3)を強制退会させることはできません")

            cur.execute("DELETE FROM group_members WHERE group_id = %s AND user_id = %s", (group_id, target_user_id))
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def update_member_role(group_id, target_user_id, role_level, custom_title, operator_id):
    """
    メンバーの権限と役職を更新します。（自分の権限レベル以下の操作のみ許可）
    """
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT role_level FROM group_members WHERE group_id = %s AND user_id = %s", (group_id, operator_id))
            operator = cur.fetchone()
            if not operator or operator['role_level'] < 2:
                raise Exception("権限を編集する権限がありません")
                
            if role_level is not None and int(role_level) > operator['role_level']:
                raise Exception("自分より上位の権限を付与することはできません")

            update_fields = []
            params = []
            if role_level is not None:
                update_fields.append("role_level = %s")
                params.append(role_level)
            if custom_title is not None:
                update_fields.append("custom_title = %s")
                params.append(custom_title)
                
            if not update_fields:
                return

            params.extend([group_id, target_user_id])
            sql = f"UPDATE group_members SET {', '.join(update_fields)} WHERE group_id = %s AND user_id = %s"
            cur.execute(sql, tuple(params))
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def get_group_requests(group_id, user_id):
    """
    グループ宛ての入会申請一覧を取得します。（権限Lv1以上）
    """
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT role_level FROM group_members WHERE group_id = %s AND user_id = %s", (group_id, user_id))
            member = cur.fetchone()
            if not member or member['role_level'] < 1:
                return []

            cur.execute("""
                SELECT r.id, r.user_id, u.display_name, u.icon_path, r.requested_at
                FROM group_requests r
                JOIN users u ON r.user_id = u.user_id
                WHERE r.group_id = %s AND r.status = 'pending'
                ORDER BY r.requested_at ASC
            """, (group_id,))
            reqs = [dict(row) for row in cur.fetchall()]
            for r in reqs:
                if r['requested_at']: r['requested_at'] = str(r['requested_at'])
            return reqs
    finally:
        conn.close()
