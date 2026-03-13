import json
from psycopg2.extras import RealDictCursor
from .core import get_connection

# =============================================================================
# 支出管理 API (Expenditure Management)
# =============================================================================

def get_expenditures(user_id=None):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            sql = "SELECT * FROM expenditures"
            params = []
            if user_id:
                sql += " WHERE user_id = %s"
                params.append(user_id)
            sql += " ORDER BY date DESC, id DESC"
            cur.execute(sql, tuple(params))
            results = []
            for row in cur.fetchall():
                d = dict(row)
                d['date'] = str(d['date'])
                results.append(d)
            return results
    finally:
        conn.close()

def add_expenditure(data):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute('INSERT INTO expenditures (id, user_id, type, date, amount, description, tags, is_deductible, expense_category) VALUES (%(id)s, %(user_id)s, %(type)s, %(date)s, %(amount)s, %(description)s, %(tags)s, %(is_deductible)s, %(expense_category)s)', data)
        conn.commit()
    except Exception as e:
        conn.rollback(); raise e
    finally:
        conn.close()

def update_expenditure(exp_id, data):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute('UPDATE expenditures SET type = %(type)s, date = %(date)s, amount = %(amount)s, description = %(description)s, tags = %(tags)s, is_deductible = %(is_deductible)s, expense_category = %(expense_category)s WHERE id = %(id)s', data)
        conn.commit()
    except Exception as e:
        conn.rollback(); raise e
    finally:
        conn.close()

def delete_expenditure(exp_id):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM expenditures WHERE id = %s", (exp_id,))
        conn.commit()
    except Exception as e:
        conn.rollback(); raise e
    finally:
        conn.close()

# =============================================================================
# プロジェクト振り返り (Tools & Reviews)
# =============================================================================

def get_project_reviews(tag):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT * FROM project_reviews WHERE tag = %s", (tag,))
            return [dict(row) for row in cur.fetchall()]
    finally:
        conn.close()

def save_project_review(tag, process_name, content):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO project_reviews (tag, process_name, content, updated_at)
                VALUES (%(tag)s, %(pname)s, %(content)s, CURRENT_TIMESTAMP)
                ON CONFLICT (tag, process_name) 
                DO UPDATE SET content = EXCLUDED.content, updated_at = CURRENT_TIMESTAMP
            """, {'tag': tag, 'pname': process_name, 'content': content})
        conn.commit()
    except Exception as e:
        conn.rollback(); raise e
    finally:
        conn.close()

# =============================================================================
# ポモドーロ・メモ・各種ツール設定
# =============================================================================

def get_pomodoro_templates(user_id):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT id, name, sequence FROM pomodoro_templates WHERE user_id = %s ORDER BY id", (user_id,))
            results = []
            for row in cur.fetchall():
                tmpl = dict(row)
                try: tmpl['sequence'] = json.loads(tmpl['sequence'])
                except: tmpl['sequence'] = []
                results.append(tmpl)
            return results
    finally:
        conn.close()

def add_pomodoro_template(user_id, name, sequence):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("INSERT INTO pomodoro_templates (user_id, name, sequence) VALUES (%s, %s, %s)", (user_id, name, json.dumps(sequence)))
        conn.commit()
    except Exception as e:
        conn.rollback(); raise e
    finally:
        conn.close()

def delete_pomodoro_template(template_id, user_id):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM pomodoro_templates WHERE id = %s AND user_id = %s", (template_id, user_id))
        conn.commit()
    except Exception as e:
        conn.rollback(); raise e
    finally:
        conn.close()

def get_memos(user_id, search_query=None):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            sql = "SELECT id, title, content, created_at, updated_at FROM memos WHERE user_id = %s"
            params = [user_id]
            if search_query:
                sql += " AND (title ILIKE %s OR content ILIKE %s)"
                pattern = f"%{search_query}%"
                params.extend([pattern, pattern])
            sql += " ORDER BY updated_at DESC"
            cur.execute(sql, tuple(params))
            results = []
            for row in cur.fetchall():
                row['created_at'] = str(row['created_at'])
                row['updated_at'] = str(row['updated_at'])
                results.append(dict(row))
            return results
    finally:
        conn.close()

def save_memo(user_id, title, content, memo_id=None):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            if memo_id: cur.execute("UPDATE memos SET title = %s, content = %s, updated_at = CURRENT_TIMESTAMP WHERE id = %s AND user_id = %s", (title, content, memo_id, user_id))
            else: cur.execute("INSERT INTO memos (user_id, title, content) VALUES (%s, %s, %s)", (user_id, title, content))
        conn.commit()
    except Exception as e:
        conn.rollback(); raise e
    finally:
        conn.close()

def delete_memo(user_id, memo_id):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM memos WHERE id = %s AND user_id = %s", (memo_id, user_id))
        conn.commit()
    except Exception as e:
        conn.rollback(); raise e
    finally:
        conn.close()

def get_tool_data(user_id, tool_type):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT content FROM user_tools_data WHERE user_id = %s AND tool_type = %s", (user_id, tool_type))
            row = cur.fetchone()
            return row['content'] if row else None
    finally:
        conn.close()

def save_tool_data(user_id, tool_type, content):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO user_tools_data (user_id, tool_type, content, updated_at)
                VALUES (%(uid)s, %(type)s, %(cont)s, CURRENT_TIMESTAMP)
                ON CONFLICT (user_id, tool_type)
                DO UPDATE SET content = EXCLUDED.content, updated_at = CURRENT_TIMESTAMP
            """, {'uid': user_id, 'type': tool_type, 'cont': content})
        conn.commit()
    except Exception as e:
        conn.rollback(); raise e
    finally:
        conn.close()

def get_calendar_events(user_id):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT * FROM calendar_events WHERE user_id = %s ORDER BY event_date ASC", (user_id,))
            results = []
            for row in cur.fetchall():
                d = dict(row)
                d['event_date'] = str(d['event_date'])
                results.append(d)
            return results
    finally:
        conn.close()

def save_calendar_event(user_id, event_data):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            if event_data.get('id'): cur.execute("UPDATE calendar_events SET event_date = %(event_date)s, title = %(title)s, description = %(description)s, color = %(color)s WHERE id = %(id)s AND user_id = %(user_id)s", {**event_data, 'user_id': user_id})
            else: cur.execute("INSERT INTO calendar_events (user_id, event_date, title, description, color) VALUES (%(user_id)s, %(event_date)s, %(title)s, %(description)s, %(color)s)", {**event_data, 'user_id': user_id})
        conn.commit()
    except Exception as e:
        conn.rollback(); raise e
    finally:
        conn.close()

def delete_calendar_event(user_id, event_id):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM calendar_events WHERE id = %s AND user_id = %s", (event_id, user_id))
        conn.commit()
    except Exception as e:
        conn.rollback(); raise e
    finally:
        conn.close()
