
import re
import getpass

from werkzeug.security import generate_password_hash
from backend.database import get_db_connection


def main():
    print("\n========== ROADWATCH ADMIN SETUP ==========\n")

    email = input("Administrator email: ").strip().lower()

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        print("Invalid email address.")
        return

    password = getpass.getpass("Create administrator password: ")
    confirm = getpass.getpass("Confirm administrator password: ")

    if len(password) < 12:
        print("Password must contain at least 12 characters.")
        return

    if password != confirm:
        print("Passwords do not match.")
        return

    connection = get_db_connection()

    try:
        existing_admin = connection.execute(
            """
            SELECT employee_id
            FROM municipal_employees
            WHERE role = 'admin'
            LIMIT 1
            """
        ).fetchone()

        if existing_admin:
            print("An administrator already exists.")
            print("Use the administrator account to manage employees.")
            return

        connection.execute(
            """
            INSERT INTO municipal_employees
            (email, password_hash, role, is_active)
            VALUES (?, ?, 'admin', 1)
            """,
            (email, generate_password_hash(password))
        )

        connection.commit()

        print("\nAdministrator account created successfully.")
        print("Email:", email)
        print("You can now use this account to log in.")

    except Exception as error:
        connection.rollback()

        if "UNIQUE constraint failed" in str(error):
            print("An account with this email already exists.")
        else:
            print("Administrator creation failed:", error)

    finally:
        connection.close()


if __name__ == "__main__":
    main()
