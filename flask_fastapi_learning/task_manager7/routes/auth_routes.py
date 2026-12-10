from flask import Blueprint, request
from flask_jwt_extended import create_access_token
from services.user_service import login_user

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json()

    if not data:
        return {"error": "Request body is required"}, 400

    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return {"error": "Username and password are required"}, 400

    try:
        user = login_user(username, password)
        print("------------------------------------>",user)
        access_token = create_access_token(
            identity = str(user["id"])
        )

        return {
            "access_token": access_token
        }, 200
    except ValueError:
        return {"error": "Invalid username or password"}, 401
