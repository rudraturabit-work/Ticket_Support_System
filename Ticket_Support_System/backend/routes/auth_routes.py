from flask import Blueprint, jsonify, session
from flask_pydantic import validate
from schemas.auth_schemas import LoginValidation, RegisterValidation
from services.auth_services import login_user, register_user
from utils.decorators import login_required, admin_required

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/login", methods=["POST"])
@validate()
def login(body: LoginValidation):
    user = login_user(body.email, body.password)
    if not user:
        return jsonify({"error": "Invalid credentials"}), 401

    session["user_id"] = user["id"]
    session["role"] = user["role"]

    return jsonify({
        "message": "Login successful",
        "role": user["role"]
    })


@auth_bp.route("/register", methods=["POST"])
@validate()
def register(body: RegisterValidation):
    try:
        user_id = register_user(
            body.email,
            body.password,
            body.confirm_password,
            body.username
        )
        return jsonify({"message": "User created", "user_id": user_id}), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@auth_bp.route("/dashboard")
@login_required
def dashboard():
    return jsonify({"message": "Welcome user"})


@auth_bp.route("/admin/dashboard")
@admin_required
def admin_dashboard():
    return jsonify({"message": "Welcome admin"})


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"message": "Logged out"})
