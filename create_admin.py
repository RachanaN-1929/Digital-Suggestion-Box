
from database import get_db_connection
from werkzeug.security import generate_password_hash
from getpass import getpass

name = input("Enter admin name: ")
email = input("Enter admin email: ")
phone = input("Enter admin phone number: ")
password = getpass("Create admin password: ")

connection = get_db_connection()
cursor = connection.cursor()

cursor.execute(
    "SELECT id FROM users WHERE email = %s",
    (email,)
)

existing_user = cursor.fetchone()

if existing_user:
    print("This email is already registered. Use another email.")

else:
    hashed_password = generate_password_hash(password)

    cursor.execute(
        """INSERT INTO users
        (name, email, phone, password, role)
        VALUES (%s, %s, %s, %s, %s)""",
        (name, email, phone, hashed_password, 'admin')
    )

    connection.commit()
    print("Admin account created successfully!")

cursor.close()
connection.close()
