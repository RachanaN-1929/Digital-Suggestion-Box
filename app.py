
import os
from flask import Flask, render_template, request, redirect, url_for, flash, session,send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_db_connection

app = Flask(__name__)
app.secret_key =os.getenv("SECRET_KEY")


@app.route('/')
def home():
    return render_template('index.html')


@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        password = request.form['password']
        confirm_password = request.form['confirm_password']

        if password != confirm_password:
            flash("Passwords do not match!")
            return redirect(url_for('register'))

        hashed_password = generate_password_hash(password)

        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            cursor.execute(
                "INSERT INTO users (name, email, phone, password, role) VALUES (%s, %s, %s, %s, %s)",
                (name, email, phone, hashed_password, 'citizen')
            )

            connection.commit()
            flash("Registration successful! Please login.")
            return redirect(url_for('login'))

        except Exception:
            connection.rollback()
            flash("This email may already be registered. Please try another.")

        finally:
            cursor.close()
            connection.close()

    return render_template('register.html')



@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form['email']
        password = request.form['password']

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM users WHERE email = %s",
            (email,)
        )

        user = cursor.fetchone()

        cursor.close()
        connection.close()

        if user and check_password_hash(user['password'], password):

            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['role'] = user['role']

            flash("Login successful!")

            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('citizen_dashboard'))

        else:
            flash("Invalid email or password!")

    return render_template('login.html')





@app.route('/citizen_dashboard')
def citizen_dashboard():

    if 'user_id' not in session or session.get('role') != 'citizen':
        return redirect(url_for('login'))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM complaints WHERE user_id = %s ORDER BY submitted_at DESC",
        (session['user_id'],)
    )

    complaints = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        'citizen_dashboard.html',
        user_name=session['user_name'],
        complaints=complaints
    )

import os
from werkzeug.utils import secure_filename

app.config['UPLOAD_FOLDER'] = 'uploads'
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return (
        '.' in filename and
        filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
    )


@app.route('/submit_complaint', methods=['GET', 'POST'])
def submit_complaint():

    if 'user_id' not in session or session.get('role') != 'citizen':
        return redirect(url_for('login'))

    if request.method == 'POST':

        title = request.form['title']
        description = request.form['description']
        category = request.form['category']
        location = request.form['location']

        image = request.files.get('image')
        image_path = None

        if image and image.filename:
            if not allowed_file(image.filename):
                flash("Please upload a JPG, JPEG, PNG or GIF image.")
                return redirect(url_for('submit_complaint'))

            os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

            filename = secure_filename(image.filename)
            unique_filename = str(session['user_id']) + '_' + filename
            image.save(os.path.join(app.config['UPLOAD_FOLDER'], unique_filename))

            image_path = unique_filename

        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            cursor.execute(
                """INSERT INTO complaints
                (user_id, title, description, category, location, image_path)
                VALUES (%s, %s, %s, %s, %s, %s)""",
                (session['user_id'], title, description,
                 category, location, image_path)
            )

            connection.commit()
            flash("Complaint submitted successfully!")
            return redirect(url_for('citizen_dashboard'))

        except Exception:
            connection.rollback()
            flash("Unable to submit complaint. Please try again.")
            return redirect(url_for('submit_complaint'))

        finally:
            cursor.close()
            connection.close()

    return render_template('submit_complaint.html')


@app.route('/admin_dashboard')
def admin_dashboard():

    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM complaints ORDER BY submitted_at DESC"
    )

    complaints = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        'admin_dashboard.html',
        complaints=complaints
    )


@app.route('/update_status/<int:complaint_id>', methods=['POST'])
def update_status(complaint_id):

    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))

    new_status = request.form['status']

    allowed_statuses = [
        'Pending',
        'Under Review',
        'In Progress',
        'Resolved'
    ]

    if new_status not in allowed_statuses:
        return redirect(url_for('admin_dashboard'))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        "UPDATE complaints SET status = %s WHERE complaint_id = %s",
        (new_status, complaint_id)
    )

    connection.commit()

    cursor.close()
    connection.close()

    flash("Complaint status updated successfully!")

    return redirect(url_for('admin_dashboard'))

if __name__ == '__main__':
    app.run(debug=True)