from werkzeug.security import generate_password_hash, check_password_hash
from models.user_model import get_user_by_email, create_user

def login_user(email, password):
    user = get_user_by_email(email)
    if not user or not check_password_hash(user["password"], password):
        return None
    return user


def register_user(email, password, confirm_password, username):
    if password != confirm_password:
        raise ValueError("Passwords do not match")

    role = "admin" if email.endswith("@turabit.com") else "customer"
    hashed_password = generate_password_hash(password)

    return create_user(email, hashed_password, username, role)
