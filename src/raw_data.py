"""How to read the three raw CSV files: fixed column types, nothing is guessed.

All *_date / joined / last_* columns are Unix timestamps (seconds since 1970, UTC).
"""

USERS_COLUMNS = {
    "name": "VARCHAR", "joined": "BIGINT", "leecherValue": "DOUBLE", "last_post": "BIGINT",
    "ban_reason": "VARCHAR", "member_id": "BIGINT", "member_group_id": "BIGINT",
    "last_visit": "BIGINT", "last_activity": "BIGINT", "temp_ban": "VARCHAR", "g_title": "VARCHAR",
}
POSTS_COLUMNS = {
    "pid": "BIGINT", "author_id": "BIGINT", "post_date": "BIGINT", "post": "VARCHAR",
    "topic_id": "BIGINT", "new_topic": "BIGINT", "title": "VARCHAR", "title_seo": "VARCHAR",
    "title_right": "VARCHAR", "subforum_name": "VARCHAR",
}
PMS_COLUMNS = {
    "msg_id": "BIGINT", "msg_topic_id": "BIGINT", "msg_date": "BIGINT", "msg_post": "VARCHAR",
    "msg_author_id": "BIGINT", "msg_is_first_post": "BIGINT", "mt_title": "VARCHAR",
    "mt_starter_id": "BIGINT", "mt_to_member_id": "BIGINT",
}


def csv_source(path, columns):
    """SQL snippet that reads one raw CSV with fixed column types.

    parallel=false: post texts contain line breaks inside quotes, and reading the file
    in one piece is the safe way to keep such rows together.
    """
    cols = ", ".join(f"'{name}': '{dtype}'" for name, dtype in columns.items())
    return (f"read_csv('{path.as_posix()}', header=true, delim=',', quote='\"', escape='\"', "
            f"parallel=false, columns={{{cols}}})")
