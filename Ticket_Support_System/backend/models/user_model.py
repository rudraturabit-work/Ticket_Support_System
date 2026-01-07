from config.database import db

def get_user_by_email(email):
    cursor = db.cursor(dictionary=True, buffered=True)
    sql = "SELECT id, role, password FROM Register WHERE email=%s"
    cursor.execute(sql, (email,))
    user = cursor.fetchone()
    cursor.close()
    return user


def create_user(email, password, username, role):
    cursor = db.cursor()
    sql = """
        INSERT INTO Register (email, password, username, role)
        VALUES (%s, %s, %s, %s)
    """
    cursor.execute(sql, (email, password, username, role))
    db.commit()
    user_id = cursor.lastrowid
    cursor.close()
    return user_id
