from flask import Blueprint, request, abort
import sqlite3
from repositories.task_repository import get_task_by_id, get_all_tasks
from services.task_service import create_task_service, update_task_service, delete_task_service, get_task_history_service
from flask_jwt_extended import jwt_required

task_bp = Blueprint("tasks", __name__)

@task_bp.route("/tasks",methods=["GET"])
@jwt_required()
def get_tasks():
    tasks = get_all_tasks()
    return {
        "tasks": tasks
    }

@task_bp.route("/tasks/<int:task_id>", methods=["GET"])
@jwt_required()
def get_task(task_id):
    task = get_task_by_id(task_id)

    if task is None:
        abort(404)

    return {"task": task}, 200

@task_bp.route("/tasks", methods=["POST"])
@jwt_required()
def create_task():
    data = request.get_json(silent=True)
    
    if data is None:
        return {"error":"Invalid JSON"},400
    
    if not isinstance(data, dict):
        return {"error": "Invalid JSON"}, 400

    allowed_fields = {"title", "status"}
    if not set(data.keys()).issubset(allowed_fields):
        return {"error": "Unsupported fields"}, 400
    
    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        return {"error":"Title is invalid"}, 400
    title = title.strip()
    
    try:
        new_task = create_task_service(title)
    except sqlite3.Error:
        return {
            "error": "Unable to create task due to a database error"
        }, 500
    
    return {
        "message": "Task created successfully",
        "task": new_task
    }, 201
    
@task_bp.route("/tasks/<int:task_id>", methods=["PUT"])
@jwt_required()
def update_task(task_id):
    data = request.get_json(silent=True)
    
    if data is None:
        return {"error":"Invalid JSON"},400
    
    if not isinstance(data, dict):
        return {"error": "Invalid JSON"}, 400

    allowed_fields = {"title", "status"}
    if not set(data.keys()).issubset(allowed_fields):
        return {"error": "Unsupported fields"}, 400
    
    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        return {"error":"Title is invalid"}, 400
    title = title.strip()

    allowed_status = {"pending","completed","in_progress"}
    status = data.get("status")
    if not isinstance(status, str) or status not in allowed_status:
        return {"error": "Status is not valid"}, 400
    
    try:
        task = update_task_service(task_id, title, status)
    except ValueError as e:
        return {
            "message": str(e)
        }, 400

    if task is None:
        abort(404)
            
    return {
        "message": "Task updated successfully",
        "task": task
    }, 200

@task_bp.route("/tasks/<int:task_id>", methods=["PATCH"])
@jwt_required()
def patch_task(task_id):
    data = request.get_json(silent=True)
    
    if data is None:
        return {"error":"Invalid Json"},400

    if not isinstance(data, dict):
        return {"error": "Invalid JSON"}, 400

    if not data:
        return {"error": "At least one field is required"}, 400

    allowed_fields = {"title", "status"}
    if not set(data.keys()).issubset(allowed_fields):
        return {"error": "Unsupported fields"}, 400
    
    title = data.get("title")
    if "title" in data:
        if not isinstance(title, str) or not title.strip():
            return {"error":"Title is invalid"}, 400
        title = title.strip()
    else:    
        title = None

    status = data.get("status")
    allowed_status = {"pending","completed","in_progress"}

    if "status" in data:
        if not isinstance(status, str) or status not in allowed_status:
            return {"error": "Status is not valid"}, 400
    else:
        status = None

    try:
        task = update_task_service(task_id, title, status)
    except ValueError as e:
        return {
            "message": str(e)
        }, 400

    if task is None:
        abort(404)
    
    return {
        "message": "Task updated successfully",
        "task": task
    }, 200

@task_bp.route("/tasks/<int:task_id>", methods=["DELETE"])
@jwt_required()
def delete_task(task_id):
    deleted_task = delete_task_service(task_id)
    if deleted_task is None:
        abort(404)

    return {
        "message": "Task deleted successfully",
        "task": deleted_task
    }, 200


@task_bp.route("/tasks/<int:task_id>/history", methods=["GET"])
@jwt_required()
def get_task_history(task_id):
    result = get_task_history_service(task_id)
    if result is None:
        abort(404)

    return {
        "task": result
    }, 200