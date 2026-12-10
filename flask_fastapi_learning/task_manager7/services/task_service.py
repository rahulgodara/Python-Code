from repositories.task_repository import (
    create_task, get_task_by_id, update_task_by_id, delete_task_by_id, 
    get_task_history_repo, get_all_tasks_for_user, get_task_by_id_for_user)
from exceptions import BusinessRuleError
import logging

logger = logging.getLogger(__name__)

def create_task_service(title, user_id):
    status = "pending"
    logger.info("Task creation requested")
    task = create_task(title, status, user_id)
    if task:
       logger.info("Task creation successful")
    return task

def update_task_service(task_id, title, status, user_id):
    task = get_task_by_id(task_id)
    
    existing_status = task["status"]

    requested_status = status if status is not None else existing_status

    if existing_status=='completed' and requested_status !="completed":
        raise BusinessRuleError("Completed task cannot move back backwards")
    if existing_status=='in_progress' and requested_status not in {"in_progress", "completed"}:
        raise BusinessRuleError("In_progress task cannot move back to pending")

    return update_task_by_id(task_id, title, status, user_id)

def delete_task_service(task_id, user_id):
    return delete_task_by_id(task_id, user_id)

def get_task_history_service(task_id, user_id):
    return get_task_history_repo(task_id, user_id)

def get_tasks_for_user_service(user_id):
    return get_all_tasks_for_user(user_id)

def get_task_for_user_service(task_id, user_id):
    return get_task_by_id_for_user(task_id, user_id)
