
from flask import Flask, request, jsonify
import mysql.connector
import os

app = Flask(__name__)

# Database configuration
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", "root"),
    "database": os.getenv("DB_NAME", "employee_db"),
    "port": int(os.getenv("DB_PORT", 3306))
}


# Connect to MySQL
def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


# Create employees table
def initialize_database():
    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            employee_id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            email VARCHAR(100) UNIQUE NOT NULL,
            department VARCHAR(100),
            salary DECIMAL(10,2)
        )
    """)

    connection.commit()
    cursor.close()
    connection.close()


# Home route
@app.route("/")
def home():
    return jsonify({
        "message": "Welcome to Employee Management API"
    })


# Health check
@app.route("/health")
def health():
    try:
        connection = get_db_connection()
        connection.close()

        return jsonify({
            "status": "healthy",
            "database": "connected"
        }), 200

    except mysql.connector.Error:
        return jsonify({
            "status": "unhealthy",
            "database": "disconnected"
        }), 503


# Add an employee
@app.route("/employees", methods=["POST"])
def add_employee():
    data = request.get_json(silent=True) or {}

    required_fields = ["name", "email"]

    if not all(data.get(field) for field in required_fields):
        return jsonify({
            "error": "Name and email are required"
        }), 400

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        query = """
            INSERT INTO employees (name, email, department, salary)
            VALUES (%s, %s, %s, %s)
        """

        values = (
            data["name"],
            data["email"],
            data.get("department"),
            data.get("salary")
        )

        cursor.execute(query, values)
        connection.commit()

        return jsonify({
            "message": "Employee added successfully",
            "employee_id": cursor.lastrowid
        }), 201

    except mysql.connector.IntegrityError:
        return jsonify({
            "error": "Email already exists"
        }), 409

    finally:
        cursor.close()
        connection.close()


# Get all employees
@app.route("/employees", methods=["GET"])
def get_employees():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("SELECT * FROM employees")
    employees = cursor.fetchall()

    cursor.close()
    connection.close()

    return jsonify(employees), 200


# Get employee by ID
@app.route("/employees/<int:employee_id>", methods=["GET"])
def get_employee(employee_id):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM employees WHERE employee_id = %s",
        (employee_id,)
    )

    employee = cursor.fetchone()

    cursor.close()
    connection.close()

    if employee is None:
        return jsonify({"error": "Employee not found"}), 404

    return jsonify(employee), 200


# Update employee
@app.route("/employees/<int:employee_id>", methods=["PUT"])
def update_employee(employee_id):
    data = request.get_json(silent=True) or {}

    required_fields = ["name", "email"]

    if not all(data.get(field) for field in required_fields):
        return jsonify({
            "error": "Name and email are required"
        }), 400

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        query = """
            UPDATE employees
            SET name = %s,
                email = %s,
                department = %s,
                salary = %s
            WHERE employee_id = %s
        """

        values = (
            data["name"],
            data["email"],
            data.get("department"),
            data.get("salary"),
            employee_id
        )

        cursor.execute(query, values)
        connection.commit()

        if cursor.rowcount == 0:
            return jsonify({"error": "Employee not found"}), 404

        return jsonify({
            "message": "Employee updated successfully"
        }), 200

    except mysql.connector.IntegrityError:
        return jsonify({"error": "Email already exists"}), 409

    finally:
        cursor.close()
        connection.close()


# Delete employee
@app.route("/employees/<int:employee_id>", methods=["DELETE"])
def delete_employee(employee_id):
    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        "DELETE FROM employees WHERE employee_id = %s",
        (employee_id,)
    )

    connection.commit()

    if cursor.rowcount == 0:
        cursor.close()
        connection.close()
        return jsonify({"error": "Employee not found"}), 404

    cursor.close()
    connection.close()

    return jsonify({
        "message": "Employee deleted successfully"
    }), 200


if __name__ == "__main__":
    initialize_database()

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )