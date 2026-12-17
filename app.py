from flask import Flask, render_template, request, redirect, url_for, session, flash
import pymysql
import bcrypt
import joblib
import json
import os
import numpy as np

app = Flask(__name__)

database_url = os.getenv('DATABASE_URL')
secret_key = os.getenv('SECRET_KEY')
if database_url and not secret_key:
    raise RuntimeError('Set SECRET_KEY when using DATABASE_URL.')
app.secret_key = secret_key or 'local-development-only-change-before-deploying'
app.config['SESSION_COOKIE_SECURE'] = bool(database_url)
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

app.jinja_env.filters['from_json'] = json.loads

try:
    if database_url:
        import psycopg

        db_connection = psycopg.connect(
            database_url,
            sslmode='require',
            prepare_threshold=None
        )
        print("PostgreSQL connection established successfully")
    else:
        # Local XAMPP/MySQL configuration. Override these with environment variables as needed.
        db_connection = pymysql.connect(
            host=os.getenv('MYSQL_HOST', 'localhost'),
            user=os.getenv('MYSQL_USER', 'root'),
            password=os.getenv('MYSQL_PASSWORD', ''),
            database=os.getenv('MYSQL_DB', 'spas_db')
        )
        print("MySQL connection established successfully")
except Exception as e:
    print(f"Error connecting to the database: {str(e)}")
    exit(1)

# Load the trained model
MODEL_PATH = os.path.join(os.path.dirname(__file__), 'student_grade_model.pkl')
print(f"Attempting to load model from: {MODEL_PATH}")
if not os.path.exists(MODEL_PATH):
    print(f"Model file not found at: {MODEL_PATH}")
    model = None
else:
    try:
        model = joblib.load(MODEL_PATH)
        print("Model loaded successfully:", model)
    except Exception as e:
        print(f"Error loading model: {str(e)}")
        model = None

# Home Page
@app.route('/')
def home():
    return render_template('home.html')

# About Page
@app.route('/about')
def about():
    return render_template('about.html')

# Gallery Page
@app.route('/gallery')
def gallery():
    return render_template('gallery.html')

# Contact Page
@app.route('/contact')
def contact():
    return render_template('contact.html')

# Register
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        print("Form data received:", request.form)
        first_name = request.form.get('first_name')
        last_name = request.form.get('last_name')
        dob = request.form.get('dob')
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')

        if not all([first_name, last_name, dob, username, email, password, confirm_password]):
            flash('All fields are required!', 'danger')
            return render_template('register.html')

        if password != confirm_password:
            flash('Passwords do not match!', 'danger')
            return render_template('register.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters long!', 'danger')
            return render_template('register.html')

        password_encoded = password.encode('utf-8')
        hashed_password = bcrypt.hashpw(password_encoded, bcrypt.gensalt()).decode('utf-8')
        role = 'user'

        try:
            cursor = db_connection.cursor()
            cursor.execute(
                'INSERT INTO users (first_name, last_name, dob, username, email, password, role) VALUES (%s, %s, %s, %s, %s, %s, %s)',
                (first_name, last_name, dob, username, email, hashed_password, role)
            )
            db_connection.commit()
            cursor.close()
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            flash(f'Registration failed: {str(e)}', 'danger')
            print(f"Database error: {str(e)}")
    return render_template('register.html')

# Login
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if not all([username, password]):
            flash('Username and password are required!', 'danger')
            return render_template('login.html')

        try:
            cursor = db_connection.cursor()
            cursor.execute('SELECT * FROM users WHERE username = %s', (username,))
            user = cursor.fetchone()
            cursor.close()

            if user and bcrypt.checkpw(password.encode('utf-8'), user[6].encode('utf-8')):
                session['user_id'] = user[0]
                session['username'] = user[4]
                session['role'] = user[7]
                flash('Logged in successfully!', 'success')
                return redirect(url_for('home'))
            else:
                flash('Invalid credentials', 'danger')
        except Exception as e:
            flash(f'Login failed: {str(e)}', 'danger')
    return render_template('login.html')

# Admin Login
@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if not all([username, password]):
            flash('Username and password are required.', 'danger')
            return render_template('admin_login.html')

        try:
            cursor = db_connection.cursor()
            cursor.execute(
                'SELECT * FROM users WHERE username = %s AND role = %s',
                (username, 'admin')
            )
            admin = cursor.fetchone()
            cursor.close()
            if admin and bcrypt.checkpw(password.encode('utf-8'), admin[6].encode('utf-8')):
                session['user_id'] = admin[0]
                session['username'] = admin[4]
                session['role'] = admin[7]
                flash('Signed in successfully.', 'success')
                return redirect(url_for('admin_users'))
            flash('Invalid administrator credentials.', 'danger')
        except Exception as e:
            flash(f'Administrator sign-in failed: {str(e)}', 'danger')
    return render_template('admin_login.html')

# Logout
@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully!', 'success')
    return redirect(url_for('home'))

# Prediction Form
@app.route('/prediction', methods=['GET', 'POST'])
def prediction():
    if 'user_id' not in session:
        flash('Please log in to access predictions.', 'danger')
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        try:
            age = request.form.get('age', type=int)
            gender = request.form.get('gender', type=int)
            ethnicity = request.form.get('ethnicity', type=int)
            parental_education = request.form.get('parental_education', type=int)
            study_time_weekly = request.form.get('study_time_weekly', type=float)
            absences = request.form.get('absences', type=int)
            tutoring = request.form.get('tutoring', type=int)
            parental_support = request.form.get('parental_support', type=int)
            extracurricular = request.form.get('extracurricular', type=int)
            sports = request.form.get('sports', type=int)
            music = request.form.get('music', type=int)
            volunteering = request.form.get('volunteering', type=int)

            if not all([age, gender is not None, ethnicity is not None, parental_education is not None,
                        study_time_weekly is not None, absences is not None, tutoring is not None,
                        parental_support is not None, extracurricular is not None, sports is not None,
                        music is not None, volunteering is not None]):
                flash('All fields are required!', 'danger')
                return render_template('prediction_form.html')

            if not (15 <= age <= 18):
                flash('Age must be between 15 and 18!', 'danger')
                return render_template('prediction_form.html')
            if gender not in [0, 1]:
                flash('Gender must be 0 (Female) or 1 (Male)!', 'danger')
                return render_template('prediction_form.html')
            if ethnicity not in [0, 1, 2, 3]:
                flash('Ethnicity must be between 0 and 3!', 'danger')
                return render_template('prediction_form.html')
            if parental_education not in [0, 1, 2, 3, 4]:
                flash('Parental Education must be between 0 and 4!', 'danger')
                return render_template('prediction_form.html')
            if not (0 <= study_time_weekly <= 20):
                flash('Study Time Weekly must be between 0 and 20 hours!', 'danger')
                return render_template('prediction_form.html')
            if not (0 <= absences <= 30):
                flash('Absences must be between 0 and 30!', 'danger')
                return render_template('prediction_form.html')
            if tutoring not in [0, 1]:
                flash('Tutoring must be 0 (No) or 1 (Yes)!', 'danger')
                return render_template('prediction_form.html')
            if parental_support not in [0, 1, 2, 3, 4]:
                flash('Parental Support must be between 0 and 4!', 'danger')
                return render_template('prediction_form.html')
            if extracurricular not in [0, 1]:
                flash('Extracurricular must be 0 (No) or 1 (Yes)!', 'danger')
                return render_template('prediction_form.html')
            if sports not in [0, 1]:
                flash('Sports must be 0 (No) or 1 (Yes)!', 'danger')
                return render_template('prediction_form.html')
            if music not in [0, 1]:
                flash('Music must be 0 (No) or 1 (Yes)!', 'danger')
                return render_template('prediction_form.html')
            if volunteering not in [0, 1]:
                flash('Volunteering must be 0 (No) or 1 (Yes)!', 'danger')
                return render_template('prediction_form.html')

            input_data = np.array([[age, gender, ethnicity, parental_education, study_time_weekly,
                                    absences, tutoring, parental_support, extracurricular,
                                    sports, music, volunteering]])
            print("Input data for prediction:", input_data)

            if model is None:
                flash('Model not loaded. Please contact the administrator.', 'danger')
                return render_template('prediction_form.html')

            try:
                prediction = model.predict(input_data)[0]
                print("Raw prediction:", prediction)
                grade_mapping = {
                    0.0: 'A (90-100%)',
                    1.0: 'B (80-89%)',
                    2.0: 'C (70-79%)',
                    3.0: 'D (60-69%)',
                    4.0: 'F (<60%)'
                }
                result = grade_mapping.get(float(prediction), 'Unknown Grade')
                print("Mapped result:", result)
            except Exception as e:
                flash(f'Prediction failed: {str(e)}', 'danger')
                print(f"Prediction error: {str(e)}")
                return render_template('prediction_form.html')

            input_dict = {
                'age': age,
                'gender': gender,
                'ethnicity': ethnicity,
                'parental_education': parental_education,
                'study_time_weekly': study_time_weekly,
                'absences': absences,
                'tutoring': tutoring,
                'parental_support': parental_support,
                'extracurricular': extracurricular,
                'sports': sports,
                'music': music,
                'volunteering': volunteering
            }
            input_data_str = json.dumps(input_dict)

            try:
                cursor = db_connection.cursor()
                cursor.execute(
                    'INSERT INTO predictions (user_id, input_data, result) VALUES (%s, %s, %s)',
                    (session['user_id'], input_data_str, result)
                )
                db_connection.commit()
                cursor.close()
                flash(f'Prediction successful! Your predicted grade: {result}', 'success')
                return redirect(url_for('my_predictions'))
            except Exception as e:
                flash(f'Failed to save prediction: {str(e)}', 'danger')
                print(f"Database error: {str(e)}")
        except ValueError as e:
            flash('Invalid input format! Please check your inputs.', 'danger')
            print(f"Input error: {str(e)}")

    return render_template('prediction_form.html')

# My Predictions
@app.route('/my_predictions')
def my_predictions():
    if 'user_id' not in session:
        flash('Please log in to view predictions.', 'danger')
        return redirect(url_for('login'))
    
    try:
        cursor = db_connection.cursor()
        cursor.execute(
            'SELECT u.username, p.input_data, p.result, p.created_at FROM predictions p JOIN users u ON p.user_id = u.id WHERE p.user_id = %s ORDER BY p.created_at DESC',
            (session['user_id'],)
        )
        predictions = cursor.fetchall()
        cursor.execute('SELECT COUNT(*) FROM predictions WHERE user_id = %s', (session['user_id'],))
        total_predictions = cursor.fetchone()[0]
        cursor.close()
        return render_template('my_predictions.html', predictions=predictions, total_predictions=total_predictions)
    except Exception as e:
        flash(f'Error fetching predictions: {str(e)}', 'danger')
        return redirect(url_for('home'))

# Admin Dashboard - View Users
@app.route('/admin/users')
def admin_users():
    if 'user_id' not in session or session['role'] != 'admin':
        flash('Access denied!', 'danger')
        return redirect(url_for('home'))
    
    try:
        cursor = db_connection.cursor()
        cursor.execute('SELECT username, email, created_at FROM users')
        users = cursor.fetchall()
        cursor.close()
        return render_template('admin_users.html', users=users)
    except Exception as e:
        flash(f'Error fetching users: {str(e)}', 'danger')
        return redirect(url_for('home'))

# Admin Dashboard - View Predictions
@app.route('/admin/predictions')
def admin_predictions():
    if 'user_id' not in session or session['role'] != 'admin':
        flash('Access denied!', 'danger')
        return redirect(url_for('home'))
    
    try:
        cursor = db_connection.cursor()
        cursor.execute('SELECT u.username, p.input_data, p.result, p.created_at FROM predictions p JOIN users u ON p.user_id = u.id ORDER BY p.created_at DESC')
        predictions = cursor.fetchall()
        cursor.close()
        return render_template('admin_predictions.html', predictions=predictions)
    except Exception as e:
        flash(f'Error fetching predictions: {str(e)}', 'danger')
        return redirect(url_for('home'))

if __name__ == '__main__':
    app.run(debug=os.getenv('FLASK_DEBUG') == '1')