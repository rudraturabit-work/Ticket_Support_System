import json

from flask import Blueprint, jsonify, request, session
from flask_pydantic import validate
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector

from Ticket_Support_System.backend.config.database import db
from Ticket_Support_System.backend.schemas.auth_schemas import (
    LoginValidation,
    RegisterValidation,
    TicketValidation,
    TicketUpdateValidation,
    TicketDeleteValidation,

    AssignAgentSchema,
    AdminTicketUpdate, TicketStatusUpdate
)
from Ticket_Support_System.backend.utils.decorators import (
    login_required, admin_required, agent_required
)
from Ticket_Support_System.backend.redis_client import redis_client

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["POST"])
@validate()
def login(body: LoginValidation):
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT id, role, password FROM Register WHERE email=%s",
            (body.email,)
        )
        user = cursor.fetchone()

        if not user or not check_password_hash(user["password"], body.password):
            return jsonify({"error": "Invalid credentials"}), 401

        session["user_id"] = user["id"]
        session["role"] = user["role"]

        return jsonify({"role": user["role"]}), 200

    except mysql.connector.Error as e:
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()


@auth_bp.route("/register", methods=["POST"])
@validate()
def register(body: RegisterValidation):
    if body.password != body.confirm_password:
        return jsonify({"error": "Passwords do not match"}), 400

    role = "admin" if body.email.endswith("@turabit.com") else "customer"
    cursor = db.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO Register (email, password, username, role)
            VALUES (%s, %s, %s, %s)
            """,
            (
                body.email,
                generate_password_hash(body.password),
                body.username,
                role
            )
        )
        db.commit()
        return jsonify({"message": "Registered"}), 201

    except mysql.connector.Error as e:
        db.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()


@auth_bp.route("/ticket", methods=["POST"])
@login_required
@validate()
def create_ticket(body: TicketValidation):
    cursor = db.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO Tickets (user_id, title, description, priority)
            VALUES (%s, %s, %s, %s)
            """,
            (
                session["user_id"],
                body.title,
                body.description,
                body.priority.value
            )
        )
        db.commit()
        return jsonify({"message": "Ticket created"}), 201

    except mysql.connector.Error as e:
        db.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()


@auth_bp.route("/ticket/view", methods=["GET"])
@login_required
def view_my_tickets():
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT ticket_id, title, description, priority, status, created_at
            FROM Tickets
            WHERE user_id=%s
            ORDER BY created_at DESC
            """,
            (session["user_id"],)
        )
        return jsonify({"tickets": cursor.fetchall()}), 200

    except mysql.connector.Error as e:
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()





@auth_bp.route("/ticket/update", methods=["POST"])
@login_required
@validate()
def update_my_ticket(body: TicketUpdateValidation):
    cursor = db.cursor()
    try:
        cursor.execute(
            """
            UPDATE Tickets
            SET title=%s, description=%s, priority=%s
            WHERE ticket_id=%s AND user_id=%s
            """,
            (
                body.title,
                body.description,
                body.Priority,
                body.ticket_id,
                session["user_id"]
            )
        )

        if cursor.rowcount == 0:
            return jsonify({"error": "Unauthorized"}), 403

        db.commit()
        return jsonify({"message": "Updated"}), 200

    except mysql.connector.Error as e:
        db.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()


@auth_bp.route("/ticket/delete", methods=["POST"])
@login_required
@validate()
def delete_my_ticket(body: TicketDeleteValidation):
    cursor = db.cursor()
    try:
        cursor.execute(
            "DELETE FROM Tickets WHERE ticket_id=%s AND user_id=%s",
            (body.ticket_id, session["user_id"])
        )
        db.commit()
        return jsonify({"message": "Deleted"}), 200

    except mysql.connector.Error as e:
        db.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()


@auth_bp.route("/agent/tickets", methods=["GET"])
@login_required
@agent_required
def agent_tickets():
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT ticket_id, title, priority, status, created_at
            FROM Tickets
            WHERE department_id=%s
            """,
            (session["department_id"],)
        )
        return jsonify({"tickets": cursor.fetchall()}), 200

    except mysql.connector.Error as e:
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()


@auth_bp.route("/agent/ticket/update", methods=["POST"])
@login_required
@agent_required
@validate()
def agent_update_ticket_status (body: TicketStatusUpdate):
    cursor = db.cursor()
    try:
        cursor.execute(
            """
            UPDATE Tickets
            SET priority=%s, department_id=%s
            WHERE ticket_id=%s
            """,
            (
                body.Priority.value,
                body.department_id,
                body.ticket_id
            )
        )
        db.commit()
        return jsonify({"message": "Updated by agent"}), 200

    except mysql.connector.Error as e:
        db.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()


@auth_bp.route("/agent/ticket/status", methods=["POST"])
@login_required
@agent_required
@validate()
def update_ticket_status(body: TicketStatusUpdate):
    cursor = db.cursor()
    try:
        cursor.execute(
            """
            UPDATE Tickets
            SET status = %s
            WHERE ticket_id = %s
            """,
            (body.status.value, body.ticket_id)
        )

        if cursor.rowcount == 0:
            return jsonify({"error": "Ticket not found"}), 404

        db.commit()

        if redis_client:
            redis_client.delete("admin:stats")
            redis_client.delete("admin:tickets")

        return jsonify({
            "message": "Ticket status updated",
            "new_status": body.status
        }), 200

    except mysql.connector.Error as e:
        db.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()


@auth_bp.route("/admin/tickets", methods=["GET"])
@login_required
@admin_required
def admin_all_tickets():
    cache_key = "admin:tickets"

    if redis_client:
        cached = redis_client.get(cache_key)
        if cached:
            return jsonify({
                "tickets": json.loads(cached),
                "source": "redis"
            }), 200
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT ticket_id, title, description, priority, status,
                   user_id, agent_id, created_at
            FROM Tickets
            ORDER BY created_at DESC
            """
        )
        tickets = cursor.fetchall()
        if redis_client:
            redis_client.setex(
                cache_key,
                60,
                json.dumps(tickets, default=str)
            )

        return jsonify({"tickets": tickets, "cached": False}), 200

    except mysql.connector.Error as e:
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()


@auth_bp.route("/admin/ticket/update", methods=["POST"])
@login_required
@admin_required
@validate()
def admin_update_ticket(body: AdminTicketUpdate):
    print(request.json)
    cursor = db.cursor()
    try:
        cursor.execute(
            "UPDATE Tickets SET priority=%s WHERE ticket_id=%s",
            (body.priority, body.ticket_id)
        )
        db.commit()
        return jsonify({"message": "Admin updated ticket"}), 200

    except mysql.connector.Error as e:
        db.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()


@auth_bp.route("/admin/ticket/delete", methods=["POST"])
@login_required
@admin_required
@validate()
def admin_delete_ticket(body: TicketDeleteValidation):
    cursor = db.cursor()
    try:
        cursor.execute(
            "DELETE FROM Tickets WHERE ticket_id=%s",
            (body.ticket_id,)
        )
        db.commit()
        return jsonify({"message": "Deleted by admin"}), 200

    except mysql.connector.Error as e:
        db.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()


@auth_bp.route("/admin/customers", methods=["GET"])
@login_required
@admin_required
def list_customers():
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT id, email, username, created_at
            FROM Register
            WHERE role = 'customer'
            ORDER BY created_at DESC
            """
        )
        customers = cursor.fetchall()
        return jsonify({"customers": customers}), 200
    finally:
        cursor.close()


@auth_bp.route("/admin/stats", methods=["GET"])
@login_required
@admin_required
def admin_stats():
    cache_key = "admin:stats"

    if redis_client:
        cached = redis_client.get(cache_key)
        if cached:
            return jsonify(json.loads(cached)), 200

    cursor = db.cursor()
    try:
        cursor.execute("SELECT COUNT(*) FROM Register WHERE role='customer'")
        row = cursor.fetchone()
        total_customers = row[0] if row else 0

        cursor.execute("SELECT COUNT(*) FROM Tickets")
        row = cursor.fetchone()
        total_tickets = row[0] if row else 0

        cursor.execute("SELECT COUNT(*) FROM Tickets WHERE status='OPEN'")
        row = cursor.fetchone()
        open_tickets = row[0] if row else 0

        cursor.execute("SELECT COUNT(*) FROM Tickets WHERE priority='High'")
        row = cursor.fetchone()
        high_priority = row[0] if row else 0

        stats = {
            "total_customers": total_customers,
            "total_tickets": total_tickets,
            "open_tickets": open_tickets,
            "high_priority_tickets": high_priority
        }

        if redis_client:
            redis_client.setex(cache_key, 60, json.dumps(stats))

        return jsonify(stats), 200

    except Exception as e:
        print("STATS ERROR:", e)
        return jsonify({"error": "Failed to compute stats"}), 500
    finally:
        cursor.close()


@auth_bp.route("/admin/assign-agent-role", methods=["POST"])
@login_required
@admin_required
@validate()
def promote_user_to_agent(body: AssignAgentSchema):
    cursor = db.cursor()
    try:
        cursor.execute(
            "UPDATE Register SET role='agent' WHERE id=%s",
            (body.agent_id,)
        )
        db.commit()
        return jsonify({"message": "User promoted to agent"}), 200

    except mysql.connector.Error as e:
        db.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"message": "Logged out"}), 200
