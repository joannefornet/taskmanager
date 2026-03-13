from __future__ import annotations
import datetime
import uuid
import json
import holiday_manager  # 【追加】

# --- ヘルパー関数 ---

def _matches_date_in_set(date_obj, s: set[str]) -> bool:
    """
    指定された日付が、休日設定セット（YYYY-MM-DD や MM/DD 形式）に含まれるか判定します。
    """
    yyyy_mm_dd = date_obj.strftime("%Y-%m-%d")
    m, d = date_obj.month, date_obj.day
    variants = {
        yyyy_mm_dd,
        f"{m}/{d}",
        f"{m:02}/{d:02}",
        f"{m}/{d:02}",
        f"{m:02}/{d}",
    }
    return not variants.isdisjoint(s)

def is_weekend(date_obj: datetime.date) -> bool:
    """土曜日(5)または日曜日(6)であるか判定します。"""
    return date_obj.weekday() >= 5

def get_safe_float(val, default: float) -> float:
    """値を安全に浮動小数点数に変換します。"""
    if val is None or val == "":
        return default
    try:
        return float(val)
    except (TypeError, ValueError):
        return default

# 【修正】祝日リスト(holidays)を引数に追加
def get_day_capacity(date_obj: datetime.date, settings: dict, rest_days_set: set[str], job_rest_days_set: set[str], holidays: dict) -> float:
    """
    特定の日付における稼働可能時間を算出します。
    1. 案件休日(rest_days)なら 0
    2. 仕事の休日(job_rest_days)なら 休日稼働時間
    3. 日本の祝日なら 休日稼働時間 【追加】
    4. 土日なら 休日稼働時間
    5. それ以外は 平日稼働時間
    """
    date_str = date_obj.strftime("%Y-%m-%d")
    
    # 案件個別の休みを最優先
    if _matches_date_in_set(date_obj, rest_days_set):
        return 0.0
    
    # 仕事の休日、日本の祝日、または土日は「休日稼働時間」を適用
    if (_matches_date_in_set(date_obj, job_rest_days_set) or 
        date_str in holidays or 
        is_weekend(date_obj)):
        return get_safe_float(settings.get("work_hours_holiday"), 0.0)
    
    # 通常の平日
    return get_safe_float(settings.get("work_hours_weekday"), 8.0)

# --- メインロジック ---

def calculate_schedule(
    settings: dict, 
    processes: list[dict], 
    existing_tasks: list[dict], 
    assignee_id: str | None = None
) -> list[dict]:
    """
    【リファクタリング版】
    指定された案件（タグ）のスケジュールを自動生成・再計算します。
    """
    tag = settings.get("tag")
    if not tag:
        raise ValueError("settings.tag is required")
        
    start_date_str = settings.get("target_start_date")
    if not start_date_str:
        raise ValueError("settings.target_start_date is required")
        
    # 開始日のパース
    if isinstance(start_date_str, datetime.date):
        cursor_date = start_date_str
    else:
        cursor_date = datetime.datetime.strptime(str(start_date_str), "%Y-%m-%d").date()

    # 祝日データの取得 【追加】
    holidays = holiday_manager.get_holidays()

    # 休日セットの準備
    rest_days_raw = (settings.get("rest_days") or "").replace("\n", ",")
    rest_days_set = {x.strip() for x in rest_days_raw.split(",") if x.strip()}
    job_rest_days_raw = (settings.get("job_rest_days") or "").replace("\n", ",")
    job_rest_days_set = {x.strip() for x in job_rest_days_raw.split(",") if x.strip()}

    # ID重複回避用の管理
    used_ids = {t.get("id") for t in existing_tasks if t.get("id") is not None}
    
    # 日付ごとの消費済みキャパシティを管理
    consumed_capacity: dict[str, float] = {} # "YYYY-MM-DD": hours
    
    # 今回計算対象となるタグのタスクプール (削除済みを含む)
    task_pool: dict[str, list[dict]] = {}
    
    # 1. 既存データの分類
    for t in existing_tasks:
        if t.get("tags") != tag:
            continue
            
        p_name = t.get("process_name") or t.get("process") or ""
        if not p_name:
            continue
        
        # ロックされたタスク（かつ削除されていないもの）の消費時間を記録
        if t.get("is_locked") and not t.get("is_deleted", False):
            dh_list = t.get("daily_hours", [])
            if isinstance(dh_list, list):
                for entry in dh_list:
                    if isinstance(entry, dict):
                        d_str = entry.get("date")
                        h = get_safe_float(entry.get("hours"), 0.0)
                        if d_str:
                            consumed_capacity[d_str] = consumed_capacity.get(d_str, 0) + h
        
        # 工程ごとにタスクをプール
        task_pool.setdefault(p_name, []).append(t)

    # 2. 他案件のタスク（現在有効なもののみ）を結果リストのベースにする
    new_tasks_list: list[dict] = [t for t in existing_tasks if t.get("tags") != tag and not t.get("is_deleted", False)]
    
    # 工程の定義順に処理
    sorted_processes = sorted(processes, key=lambda x: x["order"])
    
    for proc in sorted_processes:
        p_name = proc["name"]
        p_count = int(get_safe_float(proc.get("count"), 0))
        p_hours = get_safe_float(proc.get("hours"), 0.0)
        
        # 現在のプール（既存・削除済み問わず）からこの工程のタスクを取得
        current_proc_pool = task_pool.get(p_name, [])
        
        # 有効なタスクと削除済みタスクを分ける
        active_tasks = [t for t in current_proc_pool if not t.get("is_deleted", False)]
        deleted_tasks = [t for t in current_proc_pool if t.get("is_deleted", False)]
        
        # 今回使用するタスクのリストを作成
        tasks_to_assign = []
        tasks_to_assign.extend(active_tasks)
        tasks_to_assign.extend(deleted_tasks)

        # 足りなければ新規生成
        while len(tasks_to_assign) < p_count:
            while True:
                new_id = uuid.uuid4().int & ((1 << 53) - 1)
                if new_id != 0 and new_id not in used_ids:
                    used_ids.add(new_id)
                    break
            
            new_task = {
                "id": new_id,
                "text": f"{p_name}-{len(tasks_to_assign) + 1}",
                "status": "todo",
                "tags": tag,
                "process_name": p_name,
                "process_order": proc.get("order", 0),
                "estimated_hours": p_hours,
                "start_date": None,
                "duration": 1,
                "daily_hours": [],
                "comments": [],
                "assignee_id": assignee_id,
                "is_locked": False,
                "is_deleted": False
            }
            tasks_to_assign.append(new_task)
        
        final_proc_tasks = tasks_to_assign[:p_count]
        
        for task in final_proc_tasks:
            task["is_deleted"] = False
            new_tasks_list.append(task)

            # ロック済みタスクは日付計算をスキップ
            if task.get("is_locked"):
                continue
            
            task["status"] = "todo"
            task["progress"] = 0

            # --- スケジューリング・シミュレーション ---
            needed = float(task.get("estimated_hours") or p_hours)
            daily_allocations: list[dict] = []
            first_allocated_date: datetime.date | None = None

            safety_counter = 0
            MAX_DAYS_LOOKAHEAD = 365

            while needed > 0 and safety_counter < MAX_DAYS_LOOKAHEAD:
                safety_counter += 1
                date_str = cursor_date.strftime("%Y-%m-%d")
                
                # その日の総キャパシティを取得 【修正】祝日データを渡す
                base_cap = get_day_capacity(cursor_date, settings, rest_days_set, job_rest_days_set, holidays)
                
                used = consumed_capacity.get(date_str, 0)
                available = max(0.0, base_cap - used)

                if available <= 0:
                    cursor_date += datetime.timedelta(days=1)
                    continue
                
                if first_allocated_date is None:
                    first_allocated_date = cursor_date

                allocate = min(needed, available)
                daily_allocations.append({
                    "date": date_str,
                    "hours": float(allocate)
                })
                
                consumed_capacity[date_str] = used + allocate
                needed -= allocate
                
                if needed > 0:
                    cursor_date += datetime.timedelta(days=1)

            if first_allocated_date:
                task["start_date"] = first_allocated_date.strftime("%Y-%m-%d")
                task["duration"] = max(1, len(daily_allocations))

    return new_tasks_list
