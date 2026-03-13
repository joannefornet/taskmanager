"""
Database Adapter (Facade)
各機能に分割されたデータベース操作モジュールを統合し、
既存の呼び出し元との互換性を保つためのFacade（窓口）です。
"""

from database.users import (
    init_admin_user,
    authenticate_user,
    get_user_info,
    update_user_profile,
    update_admin_user,
    update_user_password,
    get_all_users,
    create_user,
    delete_user
)

from database.tasks import (
    read_data,
    save_data_transaction,
    save_project_settings,
    logically_delete_tasks,
    cleanup_expired_recurring_tasks
)

from database.chat import (
    search_users_by_id,
    get_friendship_status,
    send_friend_request,
    accept_friend_request,
    get_friends_list,
    get_incoming_requests,
    get_outgoing_requests,
    get_chat_channels,
    create_dm_channel,
    create_group_channel,
    post_message,
    get_messages,
    mark_channel_read,
    search_users_for_chat
)

from database.assistant import (
    get_user_assistant_status,
    update_user_affection,
    get_character_info,
    update_assistant_settings,
    get_encyclopedia_data,
    check_and_unlock_achievements,
    check_tag_completion,
    fetch_full_data_for_rag,
    analyze_user_context,
    save_chat_log,
    get_recent_chat_logs
)

from database.tools import (
    get_expenditures,
    add_expenditure,
    update_expenditure,
    delete_expenditure,
    get_project_reviews,
    save_project_review,
    get_pomodoro_templates,
    add_pomodoro_template,
    delete_pomodoro_template,
    get_memos,
    save_memo,
    delete_memo,
    get_tool_data,
    save_tool_data,
    get_calendar_events,
    save_calendar_event,
    delete_calendar_event
)

# -----------------------------------------------------------------------------
# グループ管理 (Base / Tent) 用の関数エクスポートを追加
# -----------------------------------------------------------------------------
from database.groups import (
    create_group,
    update_group,
    delete_group,
    get_group_info,
    get_user_groups,
    search_groups,
    get_group_members,
    join_group,
    request_join_base,
    handle_join_request,
    leave_group,
    remove_member,
    update_member_role,
    get_group_requests
)
