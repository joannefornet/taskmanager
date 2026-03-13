import json
import datetime
import re
from psycopg2.extras import RealDictCursor
from .core import get_connection

# =============================================================================
# タスクデータ操作 (Core Data)
# =============================================================================

def read_data(request_user_id=None, include_deleted=False):
    """
    アプリケーションの初期ロードデータを一括取得します。
    アクセス権限判定の基準および担当者グループ名を「Baseグループ」に変更しています。
    """
    conn = get_connection()
    data = {"tasks": [], "links": [], "settings": [], "users": []} 
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            is_admin = False
            req_tier = 4
            req_base_id = None

            if request_user_id:
                cur.execute("SELECT user_id, tier FROM users WHERE user_id = %s", (request_user_id,))
                u = cur.fetchone()
                if u:
                    if u['user_id'] == 'admin': is_admin = True
                    req_tier = u.get('tier', 4)

                # リクエストしたユーザーの Base グループIDを取得
                cur.execute("""
                    SELECT gm.group_id 
                    FROM group_members gm 
                    JOIN groups g ON gm.group_id = g.id 
                    WHERE gm.user_id = %s AND g.group_type = 'base' 
                    LIMIT 1
                """, (request_user_id,))
                base_row = cur.fetchone()
                if base_row:
                    req_base_id = base_row['group_id']

            # タスク取得SQL (user_deptをbase_nameに置き換え)
            sql = """
                SELECT t.*, u.display_name as user_name, 
                       (SELECT g.name FROM group_members gm JOIN groups g ON gm.group_id = g.id WHERE gm.user_id = t.assignee_id AND g.group_type = 'base' LIMIT 1) as base_name
                FROM tasks t 
                LEFT JOIN users u ON t.assignee_id = u.user_id
                WHERE 1=1
            """
            params = []
            
            if not include_deleted:
                sql += " AND t.is_deleted = FALSE"
            
            # アクセス権限フィルタリング
            # 1. 自分が担当
            # 2. 未割り当て
            # 3. 同じBaseグループに所属 ＋ (public または internalでTier条件を満たす)
            # 4. フレンド関係 ＋ (public または friend_only)
            if request_user_id and not is_admin:
                sql += """
                    AND (
                        t.assignee_id = %s
                        OR t.assignee_id IS NULL
                        OR (
                            (
                                SELECT gm.group_id 
                                FROM group_members gm 
                                JOIN groups g ON gm.group_id = g.id 
                                WHERE gm.user_id = t.assignee_id AND g.group_type = 'base' 
                                LIMIT 1
                            ) = %s
                            AND (
                                COALESCE(t.visibility, u.visibility, 'public') = 'public'
                                OR (
                                    COALESCE(t.visibility, u.visibility, 'public') = 'internal' 
                                    AND %s <= u.tier
                                )
                            )
                        )
                        OR (
                            EXISTS (
                                SELECT 1 FROM friendships f 
                                WHERE status = 'accepted' 
                                AND ((f.requester_id = %s AND f.addressee_id = t.assignee_id)
                                  OR (f.requester_id = t.assignee_id AND f.addressee_id = %s))
                            )
                            AND COALESCE(t.visibility, u.visibility, 'public') IN ('public', 'friend_only')
                        )
                    )
                """
                # パラメータの順序: t.assignee_id, req_base_id, req_tier, request_user_id, request_user_id
                params.extend([request_user_id, req_base_id, req_tier, request_user_id, request_user_id])
            
            sql += " ORDER BY t.sort_order ASC, t.id ASC"
            
            cur.execute(sql, tuple(params))
            tasks = cur.fetchall()
            
            visible_task_ids = set()
            for task in tasks:
                t = dict(task)
                t['assignee'] = t['user_name'] if t['user_name'] else ''
                t['group'] = t['base_name'] if t['base_name'] else ''
                if 'user_name' in t: del t['user_name']
                if 'base_name' in t: del t['base_name']
                
                try: t['comments'] = json.loads(t['comments']) if t['comments'] else []
                except: t['comments'] = []
                try: t['daily_hours'] = json.loads(t['daily_hours']) if t['daily_hours'] else []
                except: t['daily_hours'] = []
                try: t['checklist'] = json.loads(t['checklist']) if t.get('checklist') else []
                except: t['checklist'] = []
                
                if t.get('start_date'): t['start_date'] = str(t['start_date'])
                t['is_locked'] = bool(t.get('is_locked', 0))
                t['is_deleted'] = bool(t.get('is_deleted', False))
                t['work_status'] = t.get('work_status') or 'active'
                t['sort_order'] = t.get('sort_order', 0)
                
                data["tasks"].append(t)
                visible_task_ids.add(t['id'])

            # リンク取得
            link_sql = "SELECT * FROM links WHERE 1=1"
            if not include_deleted: link_sql += " AND is_deleted = FALSE"
            cur.execute(link_sql)
            all_links = [dict(row) for row in cur.fetchall()]
            
            if request_user_id and not is_admin:
                data["links"] = [l for l in all_links if l['source'] in visible_task_ids and l['target'] in visible_task_ids]
            else:
                data["links"] = all_links

            # 設定取得
            cur.execute("SELECT * FROM project_settings")
            for row in cur.fetchall():
                s = dict(row)
                if s.get('target_start_date'): s['target_start_date'] = str(s['target_start_date'])
                if s.get('target_end_date'): s['target_end_date'] = str(s['target_end_date'])
                data["settings"].append(s)
            
            # ユーザーリスト取得 (base_nameとして取得する)
            cur.execute("""
                SELECT u.user_id, u.display_name, u.bio, u.icon_path, u.tier, u.visibility,
                       (SELECT g.name FROM group_members gm JOIN groups g ON gm.group_id = g.id WHERE gm.user_id = u.user_id AND g.group_type = 'base' LIMIT 1) as base_name
                FROM users u ORDER BY u.user_id
            """)
            data["users"] = [dict(row) for row in cur.fetchall()]
    finally:
        conn.close()
    return data

def save_data_transaction(tasks, links, current_user_id=None):
    if not tasks and current_user_id: return
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            input_task_ids = []
            target_tags = set()

            for task in tasks:
                task_id = task['id']
                input_task_ids.append(task_id)
                if task.get('tags'): target_tags.add(task['tags'])
                s_date = task.get('start_date') if task.get('start_date') != '' else None
                
                params = {
                    'id': task_id, 'text': task['text'], 'status': task.get('status', 'todo'),
                    'priority': task.get('priority', 'normal'), 'tags': task.get('tags', ''),
                    'tag_role': task.get('tag_role', 'child'), 'start_date': s_date,
                    'duration': task.get('duration', 1), 'progress': task.get('progress', 0),
                    'parent': task.get('parent', 0), 'comments': json.dumps(task.get('comments', [])),
                    'daily_hours': json.dumps(task.get('daily_hours', [])), 'checklist': json.dumps(task.get('checklist', [])),
                    'process_order': task.get('process_order', 0), 'process_name': task.get('process_name', ''),
                    'estimated_hours': task.get('estimated_hours', 0), 'assignee_id': task.get('assignee_id'),
                    'is_locked': 1 if task.get('is_locked') else 0, 'work_status': task.get('work_status', 'active'),
                    'sort_order': task.get('sort_order', 0), 'visibility': task.get('visibility')
                }
                
                cur.execute('''
                    INSERT INTO tasks (
                        id, text, status, priority, tags, tag_role, start_date, duration, 
                        progress, parent, comments, daily_hours, checklist, process_order, process_name, 
                        estimated_hours, assignee_id, is_locked, is_deleted, work_status, sort_order, visibility
                    ) VALUES (
                        %(id)s, %(text)s, %(status)s, %(priority)s, %(tags)s, %(tag_role)s, 
                        %(start_date)s, %(duration)s, %(progress)s, %(parent)s, %(comments)s, 
                        %(daily_hours)s, %(checklist)s, %(process_order)s, %(process_name)s, %(estimated_hours)s, 
                        %(assignee_id)s, %(is_locked)s, FALSE, %(work_status)s, %(sort_order)s, %(visibility)s
                    )
                    ON CONFLICT (id) DO UPDATE SET
                        text = EXCLUDED.text, status = EXCLUDED.status, priority = EXCLUDED.priority,
                        tags = EXCLUDED.tags, tag_role = EXCLUDED.tag_role, start_date = EXCLUDED.start_date,
                        duration = EXCLUDED.duration, progress = EXCLUDED.progress, parent = EXCLUDED.parent,
                        comments = EXCLUDED.comments, daily_hours = EXCLUDED.daily_hours, checklist = EXCLUDED.checklist,
                        process_order = EXCLUDED.process_order, process_name = EXCLUDED.process_name,
                        estimated_hours = EXCLUDED.estimated_hours, assignee_id = EXCLUDED.assignee_id,
                        is_locked = EXCLUDED.is_locked, is_deleted = FALSE, work_status = EXCLUDED.work_status,
                        sort_order = EXCLUDED.sort_order, visibility = EXCLUDED.visibility
                ''', params)

            if target_tags:
                sql_del = "UPDATE tasks SET is_deleted = TRUE WHERE tags IN %s"
                params_del = [tuple(target_tags)]
                if input_task_ids:
                    sql_del += " AND id NOT IN %s"
                    params_del.append(tuple(input_task_ids))
                if current_user_id and current_user_id != 'admin':
                    sql_del += " AND (assignee_id = %s OR assignee_id IS NULL)"
                    params_del.append(current_user_id)
                cur.execute(sql_del, tuple(params_del))

            input_link_ids = []
            for link in links:
                input_link_ids.append(link['id'])
                cur.execute('''
                    INSERT INTO links (id, source, target, type, is_deleted) 
                    VALUES (%(id)s, %(source)s, %(target)s, %(type)s, FALSE)
                    ON CONFLICT (id) DO UPDATE SET
                        source = EXCLUDED.source, target = EXCLUDED.target, 
                        type = EXCLUDED.type, is_deleted = FALSE
                ''', link)

            if input_link_ids:
                cur.execute("UPDATE links SET is_deleted = TRUE WHERE id NOT IN %s", (tuple(input_link_ids),))
        conn.commit()
    except Exception as e:
        conn.rollback(); raise e
    finally:
        conn.close()

def save_project_settings(settings_data):
    conn = get_connection()
    try:
        s_date = settings_data.get('target_start_date') if settings_data.get('target_start_date') != '' else None
        e_date = settings_data.get('target_end_date') if settings_data.get('target_end_date') != '' else None
        with conn.cursor() as cur:
            cur.execute('''
                INSERT INTO project_settings (
                    tag, target_start_date, target_end_date, work_hours_weekday, 
                    work_hours_holiday, rest_days, job_rest_days
                ) VALUES (
                    %(tag)s, %(target_start_date)s, %(target_end_date)s, %(work_hours_weekday)s, 
                    %(work_hours_holiday)s, %(rest_days)s, %(job_rest_days)s
                ) ON CONFLICT (tag) DO UPDATE SET 
                    target_start_date = EXCLUDED.target_start_date, target_end_date = EXCLUDED.target_end_date, 
                    work_hours_weekday = EXCLUDED.work_hours_weekday, work_hours_holiday = EXCLUDED.work_hours_holiday, 
                    rest_days = EXCLUDED.rest_days, job_rest_days = EXCLUDED.job_rest_days
            ''', {**settings_data, 'target_start_date': s_date, 'target_end_date': e_date})
        conn.commit()
    except Exception as e:
        conn.rollback(); raise e
    finally:
        conn.close()

def logically_delete_tasks(task_ids, user_id):
    if not task_ids: return
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            sql = "UPDATE tasks SET is_deleted = TRUE WHERE id IN %s"
            params = [tuple(task_ids)]
            if user_id and user_id != 'admin':
                sql += " AND (assignee_id = %s OR assignee_id IS NULL)"
                params.append(user_id)
            cur.execute(sql, tuple(params))
        conn.commit()
    except Exception as e:
        conn.rollback(); raise e
    finally:
        conn.close()

def cleanup_expired_recurring_tasks(user_id):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT id, text, status FROM tasks 
                WHERE assignee_id = %s 
                AND status IN ('todo', 'doing') 
                AND is_deleted = FALSE
            """, (user_id,))
            tasks = cur.fetchall()
            expired_ids = []
            today = datetime.date.today()
            pattern = re.compile(r'_REG_(\d{4}-\d{2}-\d{2})$')
            for t in tasks:
                match = pattern.search(t['text'])
                if match:
                    date_str = match.group(1)
                    try:
                        task_date = datetime.datetime.strptime(date_str, '%Y-%m-%d').date()
                        if (today - task_date).days >= 7:
                            expired_ids.append(t['id'])
                    except ValueError: continue
            if expired_ids:
                cur.execute("UPDATE tasks SET status = 'withdraw' WHERE id IN %s", (tuple(expired_ids),))
        conn.commit()
    except Exception:
        conn.rollback()
    finally:
        conn.close()
