from werkzeug.security import generate_password_hash, check_password_hash

from repositories.user_repository import (
    create_user,
    get_user_by_username,
    get_user_by_email
)

def register_user(username, email, password):
    existing_user = get_user_by_username(username)
    if existing_user:
        raise ValueError("Username already exists")

    user = get_user_by_email(email)
    if user:
        raise ValueError("Email id already exists")

    password_hash = generate_password_hash(password)

    user_id = create_user(
        username,
        email,
        password_hash
    )
    return user_id

# 1. Fetch user by username
# 2. If user doesn't exist, raise ValueError
# 3. Verify password using check_password_hash()
# 4. If password is incorrect, raise ValueError
# 5. Return user details
def login_user(username, password):
    user = get_user_by_username(username)
    if user is None:
        raise ValueError("Invalid username or password")

    valid = check_password_hash(user["password_hash"], password)
    if not valid:
        raise ValueError("Invalid username or password")

    return {
        "id": user["id"],
        "username": user["username"],
        "email": user["email"]
    }
