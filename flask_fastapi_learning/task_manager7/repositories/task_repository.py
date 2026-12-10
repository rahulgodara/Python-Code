from tm_database import get_db_connection
from exceptions import TaskNotFoundError
import logging

logger = logging.getLogger(__name__)

def get_task_by_id(task_id):
    connection = get_db_connection()
    
    try:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT * FROM tasks WHERE id=?",
            (task_id,)
        )

        row = cursor.fetchone()

        if row is None:
            raise TaskNotFoundError("Task not found")

        return row_to_task(row)

    finally:
        connection.close()

def get_all_tasks():
    connection = get_db_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT * FROM tasks")
        rows = cursor.fetchall()

        tasks = []

        for row in rows:
            tasks.append(row_to_task(row))

        return tasks

    finally:
        connection.close()

def row_to_task(row):
    if row is None:
        return None

    return {
        "id": row[0],
        "title": row[1],
        "status": row[2],
        "user_id": row[3]
    }

def create_task(title, status, user_id):
    connection = get_db_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            "insert into tasks (title, status, user_id) values(?,?,?)",
            (title, status, user_id)
        )
        task_id = cursor.lastrowid
        
        cursor.execute(
            """
            INSERT INTO task_history
            (task_id, old_status, new_status)
            VALUES (?, ?, ?)
            """,
            (task_id, "None", status)
        )

        connection.commit()
        return {
            "id": task_id,
            "title":title,
            "status":status,
            "user_id":user_id
        }
    except Exception:
        logger.exception("Error while creating task")
        connection.rollback()
        raise
    finally:
        connection.close()


def update_task_by_id(task_id, title, status, user_id):
    connection = get_db_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT * FROM tasks where id=? and user_id=?",
            (task_id,user_id)
        )
        task = cursor.fetchone()
        if task is None:
            return None

        old_status = task[2]

        if title is None:
            title = task[1]

        if status is None:
            status = old_status

        cursor.execute(
            "update tasks set title=?, status=? where id=? and user_id=?",
            (title, status, task_id, user_id)
        )

        if old_status != status:
            cursor.execute(
                "INSERT INTO task_history (task_id, old_status, new_status) VALUES (?, ?, ?)",
                (task_id, old_status, status)
            )

        connection.commit()
        return {
            "id": task_id,
            "title":title,
            "status":status
        }
    
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

def delete_task_by_id(task_id, user_id):
    connection = get_db_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            "DELETE FROM tasks WHERE id=? and user_id=? RETURNING *",
            (task_id, user_id)
        )
        task = cursor.fetchone()
        if task is None:
            return None

        connection.commit()
        
        return {
            "id": task[0],
            "title": task[1],
            "status": task[2]
        }
    finally:
        connection.close()


def get_task_history_repo(task_id, user_id):
    connection = get_db_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT t.id, t.title, t.status, h.id AS history_id, h.old_status, h.new_status " \
            "FROM tasks t LEFT JOIN task_history h ON t.id = h.task_id WHERE t.id = ? and t.user_id = ? ORDER BY h.id ",
            (task_id,user_id)
        )
        rows = cursor.fetchall()

        if not rows:
            return None
        
        history = []
        for row in rows:
            if row[3] is not None:
                history.append({
                    "history_id": row[3],
                    "old_status": row[4],
                    "new_status": row[5]
                })
        
        row = rows[0]
        
        return{
            "id": row[0],
            "title": row[1],
            "status": row[2],
            "history": history
        }
    finally:
        connection.close()

def get_all_tasks_for_user(user_id):
    connection = get_db_connection()

    try:
        cursor = connection.execute(
            "SELECT * FROM tasks WHERE user_id = ?",
            (user_id,)
        )

        return [row_to_task(row) for row in cursor.fetchall()]

    finally:
        connection.close()


def get_task_by_id_for_user(task_id, user_id):
    connection = get_db_connection()

    try:
        cursor = connection.execute(
            """
            SELECT * FROM tasks
            WHERE id = ? AND user_id = ?
            """,
            (task_id, user_id)
        )

        row = cursor.fetchone()

        if row is None:
            raise TaskNotFoundError("Task not found")

        return row_to_task(row)

    finally:
        connection.close()
