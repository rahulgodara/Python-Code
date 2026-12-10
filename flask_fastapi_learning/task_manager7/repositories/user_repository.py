from tm_database import get_db_connection
import logging
import sqlite3

logger = logging.getLogger(__name__)

def	create_user(username, email, password_hash):
    connection = get_db_connection()
    try:
        cursor = connection.cursor()

        cursor.execute(
            "insert into users (username, email, password_hash) values (?, ?, ?)",
            (username, email, password_hash)
        )
        connection.commit()
        return cursor.lastrowid
    except sqlite3.IntegrityError:
        connection.rollback()
        raise
    except Exception:
        connection.rollback()
        logger.exception("Error while adding user")
        raise
    finally:
        connection.close()

def get_user_by_username(username):
    connection = get_db_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            "select * from users where username =?",
            (username,)
        )

        row = cursor.fetchone()
        
        return dict(row) if row else None
    finally:
        connection.close()


def get_user_by_email(email):
    connection = get_db_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            "select * from users where email =?",
            (email,)
        )

        row = cursor.fetchone()
        
        return dict(row) if row else None
    finally:
        connection.close()
