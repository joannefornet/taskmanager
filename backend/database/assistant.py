import json
import datetime
from psycopg2.extras import RealDictCursor
from .core import get_connection

# =============================================================================
# アシスタント & AIチャット分析 & RAG用データ取得 (AI Context Analysis)
# =============================================================================

def get_user_assistant_status(user_id):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT * FROM user_assistant_status WHERE user_id = %s", (user_id,))
            row = cur.fetchone()
            if row:
                d = dict(row)
                if d['last_login_date']: d['last_login_date'] = str(d['last_login_date'])
                return d
            else:
                cur.execute("INSERT INTO user_assistant_status (user_id, affection_point, current_character_id, current_background_id) VALUES (%s, 0, 'chara01', 'room')", (user_id,))
                conn.commit()
                return {'user_id': user_id, 'affection_point': 0, 'last_login_date': None, 'current_character_id': 'chara01', 'current_background_id': 'room'}
    finally:
        conn.close()

def update_user_affection(user_id, points_delta, update_login_date=False):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            sql = "UPDATE user_assistant_status SET affection_point = affection_point + %s"
            if update_login_date: sql += ", last_login_date = CURRENT_DATE"
            sql += " WHERE user_id = %s RETURNING affection_point"
            cur.execute(sql, (points_delta, user_id))
            conn.commit()
            row = cur.fetchone()
            return row['affection_point'] if row else 0
    finally:
        conn.close()

def get_character_info(character_id):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT * FROM characters WHERE id = %s", (character_id,))
            row = cur.fetchone()
            return dict(row) if row else None
    finally:
        conn.close()

def update_assistant_settings(user_id, char_id, bg_id):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO user_assistant_status (user_id, current_character_id, current_background_id)
                VALUES (%(uid)s, %(cid)s, %(bid)s)
                ON CONFLICT (user_id) DO UPDATE SET
                current_character_id = EXCLUDED.current_character_id,
                current_background_id = EXCLUDED.current_background_id
            """, {'uid': user_id, 'cid': char_id, 'bid': bg_id})
        conn.commit()
    finally:
        conn.close()

def get_encyclopedia_data(user_id):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT * FROM characters ORDER BY id")
            all_chars = [dict(row) for row in cur.fetchall()]
            cur.execute("SELECT * FROM achievements ORDER BY id")
            all_achievements = [dict(row) for row in cur.fetchall()]
            
            cur.execute("SELECT achievement_id FROM user_achievements WHERE user_id = %s", (user_id,))
            unlocked_achievement_ids = {row['achievement_id'] for row in cur.fetchall()}
            
            processed_achievements = []
            for ach in all_achievements:
                ach['is_unlocked'] = (ach['id'] in unlocked_achievement_ids)
                processed_achievements.append(ach)
            
            unlocked_char_ids = {c['id'] for c in all_chars if c['is_default']}
            for ach in all_achievements:
                if ach['id'] in unlocked_achievement_ids and ach['reward_character_id']:
                    unlocked_char_ids.add(ach['reward_character_id'])
            
            processed_chars = []
            for char in all_chars:
                char['is_unlocked'] = (char['id'] in unlocked_char_ids)
                processed_chars.append(char)
            
            return {"characters": processed_chars, "achievements": processed_achievements}
    finally:
        conn.close()

def check_and_unlock_achievements(user_id):
    conn = get_connection()
    newly_unlocked = []
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT achievement_id FROM user_achievements WHERE user_id = %s", (user_id,))
            unlocked_ids = {row['achievement_id'] for row in cur.fetchall()}
            
            cur.execute("SELECT * FROM achievements")
            achievements = cur.fetchall()
            
            cur.execute("SELECT COUNT(*) as count FROM tasks WHERE (assignee_id = %s OR assignee_id IS NULL) AND status = 'done' AND is_deleted = FALSE", (user_id,))
            task_complete_count = cur.fetchone()['count']
            
            for ach in achievements:
                if ach['id'] in unlocked_ids: continue
                condition_met = False
                if ach['condition_type'] == 'task_complete_count':
                    if task_complete_count >= ach['condition_value']: condition_met = True
                elif ach['condition_type'] == 'login_count':
                    condition_met = True
                
                if condition_met:
                    cur.execute("INSERT INTO user_achievements (user_id, achievement_id) VALUES (%s, %s)", (user_id, ach['id']))
                    newly_unlocked.append(ach)
        conn.commit()
    except Exception:
        conn.rollback()
    finally:
        conn.close()

def check_tag_completion(tag, user_id):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT status, estimated_hours, daily_hours 
                FROM tasks 
                WHERE tags = %s 
                  AND (assignee_id = %s OR assignee_id IS NULL)
                  AND is_deleted = FALSE
            """, (tag, user_id))
            tasks = cur.fetchall()
            
            if not tasks:
                return False, 0, 0, 0
            
            total_count = len(tasks)
            done_count = 0
            total_est = 0.0
            total_actual = 0.0
            
            for t in tasks:
                if t['status'] == 'done':
                    done_count += 1
                total_est += float(t['estimated_hours'] or 0)
                
                dh = t.get('daily_hours')
                if dh:
                    try:
                        logs = json.loads(dh) if isinstance(dh, str) else dh
                        total_actual += sum(float(l.get('hours', 0)) for l in logs)
                    except: pass
            
            is_complete = (total_count > 0 and total_count == done_count)
            return is_complete, total_count, total_est, total_actual
    finally:
        conn.close()

def fetch_full_data_for_rag(user_id):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT 
                    text, status, priority, tags, tag_role, start_date, duration, progress, 
                    parent, comments, daily_hours, process_order, process_name, 
                    estimated_hours, assignee_id, is_locked, is_deleted, work_status, 
                    checklist, visibility
                FROM tasks 
                WHERE (assignee_id = %s OR assignee_id IS NULL)
                ORDER BY id ASC
            """, (user_id,))
            tasks = [dict(row) for row in cur.fetchall()]

            cur.execute("SELECT * FROM project_settings")
            all_settings = [dict(row) for row in cur.fetchall()]

            cur.execute("SELECT * FROM project_reviews")
            all_reviews = [dict(row) for row in cur.fetchall()]

            return {
                "tasks": tasks,
                "project_settings": all_settings,
                "project_reviews": all_reviews
            }
    finally:
        conn.close()

def analyze_user_context(user_id):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT u.display_name, u.bio,
                       (SELECT g.name FROM group_members gm JOIN groups g ON gm.group_id = g.id WHERE gm.user_id = u.user_id AND g.group_type = 'base' LIMIT 1) as base_name
                FROM users u WHERE u.user_id = %s
            """, (user_id,))
            user_profile = cur.fetchone() or {}
            
            # AIへのプロンプト用に互換性として 'department' キーへ値をマップ
            user_profile['department'] = user_profile.get('base_name')

            cur.execute("""
                SELECT text, status, priority, tags, start_date, estimated_hours
                FROM tasks 
                WHERE (assignee_id = %s OR assignee_id IS NULL) 
                  AND status IN ('todo', 'doing') 
                  AND is_deleted = FALSE
                ORDER BY 
                  CASE status WHEN 'doing' THEN 1 ELSE 2 END,
                  CASE priority WHEN 'high' THEN 1 WHEN 'normal' THEN 2 ELSE 3 END,
                  start_date ASC
                LIMIT 15
            """, (user_id,))
            active_tasks = [dict(row) for row in cur.fetchall()]

            related_tags = list(set(t['tags'] for t in active_tasks if t['tags']))

            project_infos = []
            if related_tags:
                cur.execute("""
                    SELECT tag, target_end_date 
                    FROM project_settings 
                    WHERE tag = ANY(%s) AND target_end_date IS NOT NULL
                """, (related_tags,))
                project_infos = [dict(row) for row in cur.fetchall()]

            recent_reviews = []
            if related_tags:
                cur.execute("""
                    SELECT tag, process_name, content 
                    FROM project_reviews 
                    WHERE tag = ANY(%s)
                    ORDER BY updated_at DESC
                    LIMIT 3
                """, (related_tags,))
                recent_reviews = [dict(row) for row in cur.fetchall()]

            today = datetime.date.today()
            delayed_count = 0
            for t in active_tasks:
                if t['start_date']:
                    try:
                        s_dt = datetime.datetime.strptime(str(t['start_date']), '%Y-%m-%d').date()
                        if s_dt < today: delayed_count += 1
                    except: pass
            
            workload_status = "normal"
            if delayed_count >= 3:
                workload_status = "overwork"

            return {
                "date": today.strftime('%Y-%m-%d'),
                "user": user_profile,
                "tasks": active_tasks,
                "projects": project_infos,
                "reviews": recent_reviews,
                "stats": {
                    "total_active": len(active_tasks),
                    "delayed_count": delayed_count
                },
                "workload": {
                    "status": workload_status
                }
            }
    finally:
        conn.close()

def save_chat_log(user_id, role, content, context_summary=None):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO conversation_logs (user_id, role, content, context_summary) VALUES (%s, %s, %s, %s)",
                (user_id, role, content, context_summary)
            )
        conn.commit()
    except Exception as e:
        conn.rollback(); raise e
    finally:
        conn.close()

def get_recent_chat_logs(user_id, limit=6):
    """
    【修正】過去の会話ログを時刻(created_at)付きで取得します。
    """
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT role, content, created_at
                FROM conversation_logs 
                WHERE user_id = %s 
                ORDER BY created_at DESC 
                LIMIT %s
            """, (user_id, limit))
            rows = cur.fetchall()
            
            results = []
            for r in rows:
                d = dict(r)
                if d.get('created_at'):
                    d['created_at'] = str(d['created_at'])
                results.append(d)
                
            return list(reversed(results))
    finally:
        conn.close()
