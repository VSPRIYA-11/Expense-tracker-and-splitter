import os
import cv2
import base64
import numpy as np
from io import BytesIO
from PIL import Image
from flask import Flask, render_template, request, redirect, session, flash
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'  # Change in production
app.config['UPLOAD_FOLDER'] = 'static/uploads/'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Load Haar Cascade for face detection
face_cascade = cv2.CascadeClassifier('haarcascade_frontalface_default.xml')
if face_cascade.empty():
    raise IOError("❌ Haar cascade file not loaded. Check the path.")

# Connect to MySQL database
conn = mysql.connector.connect(
    host='localhost',
    user='root',
    password='s.tamizh@2005',  # ⚠️ Change to your MySQL password
    database='user_auth'
)
cursor = conn.cursor()

@app.route('/')
def home():
    return redirect('/login')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        phone = request.form['phone']
        email = request.form['email']
        password = generate_password_hash(request.form['password'])
        photo = request.files['photo']

        if photo:
            filename = secure_filename(email + "_" + photo.filename)
            photo_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            photo.save(photo_path)

            try:
                cursor.execute("INSERT INTO users (name, phone, email, password, photo_path) VALUES (%s, %s, %s, %s, %s)",
                               (name, phone, email, password, photo_path))
                conn.commit()
                flash("✅ Registration successful!", "success")
                return redirect("/login")
            except mysql.connector.errors.IntegrityError:
                flash("⚠️ Email already exists.", "danger")
        else:
            flash("⚠️ Please upload a photo.", "warning")
    return render_template("register.html")

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        login_type = request.form['login_type']
        print(f"📥 Login attempt via {login_type} for email: {email}")

        cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
        user = cursor.fetchone()

        if not user:
            flash("❌ Email not found.", "danger")
            print("❌ Email not found in DB")
            return render_template("login.html")

        if login_type == 'password':
            input_password = request.form['password']
            if check_password_hash(user[4], input_password):
                session['user'] = user[1]
                print(f"✅ Password login success: {user[1]}")
                return redirect('/dashboard')
            else:
                flash("❌ Incorrect password.", "danger")
                print("❌ Incorrect password")

        elif login_type == 'face':
            base64_image = request.form['captured_image']
            if not base64_image:
                flash("⚠️ No face image captured.", "danger")
                print("❌ No face image captured")
                return render_template("login.html")

            try:
                header, encoded = base64_image.split(",", 1)
                img_bytes = base64.b64decode(encoded)
                img = Image.open(BytesIO(img_bytes))
                img_np = np.array(img)
                img_cv = cv2.cvtColor(img_np, cv2.COLOR_RGB2BGR)
            except Exception as e:
                flash("❌ Invalid image data.", "danger")
                print(f"❌ Error loading captured image: {e}")
                return render_template("login.html")

            faces = face_cascade.detectMultiScale(cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY), 1.1, 4)
            if len(faces) == 0:
                flash("❌ No face detected in webcam image.", "danger")
                print("❌ No face detected in captured image")
                return render_template("login.html")

            registered_img = cv2.imread(user[5])
            if registered_img is None:
                flash("❌ Registered photo not found.", "danger")
                print("❌ Registered photo could not be loaded")
                return render_template("login.html")

            try:
                registered_gray = cv2.cvtColor(registered_img, cv2.COLOR_BGR2GRAY)
                captured_gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)

                registered_resized = cv2.resize(registered_gray, (100, 100))
                captured_resized = cv2.resize(captured_gray, (100, 100))

                diff = cv2.absdiff(registered_resized, captured_resized)
                score = np.mean(diff)

                print(f"🧠 Face match score: {score}")
                if score < 30:  # Adjustable threshold
                    session['user'] = user[1]
                    print(f"✅ Face login success: {user[1]}")
                    return redirect('/dashboard')
                else:
                    flash("❌ Face does not match.", "danger")
                    print("❌ Face mismatch")
            except Exception as e:
                flash(f"⚠️ Error comparing faces: {str(e)}", "danger")
                print(f"❌ Face comparison error: {e}")

    return render_template("login.html")

@app.route('/dashboard')
def dashboard():
    if 'user' in session:
        print(f"✅ Dashboard accessed by: {session['user']}")
        return render_template('dashboard.html', name=session['user'])
    else:
        print("❌ No user in session, redirecting to login")
        return redirect('/login')

@app.route('/logout', methods=['POST'])
def logout():
    session.pop('user', None)
    print("✅ User logged out")
    return redirect('/login')

if __name__ == '__main__':
    app.run(debug=True)