import os
import sys
import cv2
import base64
import numpy as np
import io
from PIL import Image
from flask import Flask, render_template, request, redirect, session, flash
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector
from deepface import DeepFace
import matplotlib.pyplot as plt
import pandas as pd
from datetime import timedelta
from sklearn.linear_model import LinearRegression

# Fix Unicode output in Windows console
sys.stdout.reconfigure(encoding='utf-8')

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'
app.config['UPLOAD_FOLDER'] = 'static/uploads/'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Connect to MySQL database
conn = mysql.connector.connect(
    host='localhost',
    user='root',
    password='Vspriya@11',  # ⚠️ Change this for production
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
                img = Image.open(io.BytesIO(img_bytes))
                img_np = np.array(img)
                img_cv = cv2.cvtColor(img_np, cv2.COLOR_RGB2BGR)
            except Exception as e:
                flash("❌ Invalid image data.", "danger")
                print(f"❌ Error loading captured image: {e}")
                return render_template("login.html")

            registered_img_path = user[5]
            if not os.path.exists(registered_img_path):
                flash("❌ Registered photo not found.", "danger")
                print("❌ Registered photo path invalid")
                return render_template("login.html")

            try:
                result = DeepFace.verify(
                    registered_img_path,
                    img_cv,
                    model_name="Facenet",
                    enforce_detection=False
                )
                print(f"✅ DeepFace score: {result['distance']:.2f}, match: {result['verified']}")
                if result["verified"]:
                    session['user'] = user[1]
                    print(f"✅ Face login success: {user[1]}")
                    return redirect('/dashboard')
                else:
                    flash("❌ Face does not match.", "danger")
                    print("❌ Face mismatch")
            except Exception as e:
                flash(f"❌ DeepFace error: {str(e)}", "danger")
                print(f"❌ DeepFace error: {e}")

    return render_template("login.html")

@app.route('/dashboard')
def dashboard():
    if 'user' in session:
        print(f"✅ Dashboard accessed by: {session['user']}")
        return render_template('dashboard.html', name=session['user'])
    else:
        print("⚠️ No user in session, redirecting to login")
        return redirect('/login')

@app.route('/logout', methods=['POST'])
def logout():
    session.pop('user', None)
    print("👋 User logged out")
    return redirect('/login')

@app.route('/index')
def index():
    if 'user' not in session:
        print("⚠️ Unauthorized access to index, redirecting to login")
        return redirect('/login')
    return render_template('index.html', name=session['user'])

@app.route('/splitter')
def splitter():
    if 'user' not in session:
        print("⚠️ Unauthorized access to splitter, redirecting to login")
        return redirect('/login')
    return render_template('splitter.html')

@app.route('/tracker')
def tracker():
    if 'user' not in session:
        print("⚠️ Unauthorized access to tracker, redirecting to login")
        return redirect('/login')
    return render_template('tracker.html')

@app.route('/calendar')
def calendar():
    if 'user' not in session:
        print("⚠️ Unauthorized access to calendar, redirecting to login")
        return redirect('/login')
    return render_template('calendar.html', name=session['user'])

@app.route('/monthly')
def monthly():
    if 'user' not in session:
        print("⚠️ Unauthorized access to monthly, redirecting to login")
        return redirect('/login')
    return render_template('monthly.html', name=session['user'])

@app.route('/calculator')
def calculator():
    if 'user' not in session:
        print("⚠️ Unauthorized access to calculator, redirecting to login")
        return redirect('/login')
    return render_template('calculator.html', name=session['user'])

@app.route('/split', methods=['POST'])
def split():
    if 'user' not in session:
        print("⚠️ Unauthorized access to split, redirecting to login")
        return redirect('/login')

    salaries = {}
    for key in request.form:
        if key.startswith("name_"):
            idx = key.split("_")[1]
            name = request.form[key]
            salary = request.form.get(f"salary_{idx}", "0")
            if name and salary:
                try:
                    salaries[name] = float(salary)
                except ValueError:
                    flash("Error: Invalid salary value.", "danger")
                    return render_template('splitter.html')

    category = request.form.get('category')
    total_amount = request.form.get('amount')

    if not category or not total_amount:
        flash("Error: Category and total amount are required.", "danger")
        return render_template('splitter.html')

    try:
        total_amount = float(total_amount)
    except ValueError:
        flash("Error: Invalid total amount.", "danger")
        return render_template('splitter.html')

    total_salary = sum(salaries.values())

    if total_salary == 0:
        flash("Error: Total salary cannot be zero.", "danger")
        return render_template('splitter.html')

    splits = {name: round((salary / total_salary) * total_amount, 2) for name, salary in salaries.items()}

    plt.figure(figsize=(6, 6))
    plt.pie(list(splits.values()), labels=list(splits.keys()), autopct='%1.1f%%', startangle=90)
    plt.title(f'{category} Expense Split')
    plt.tight_layout()

    img = io.BytesIO()
    plt.savefig(img, format='png')
    img.seek(0)
    plt.close()
    pie_url = base64.b64encode(img.getvalue()).decode()

    return render_template('result_split.html', category=category, total=total_amount, splits=splits, pie_url=pie_url)

@app.route('/predict', methods=['POST'])
def predict():
    if 'user' not in session:
        print("⚠️ Unauthorized access to predict, redirecting to login")
        return redirect('/login')

    try:
        monthly_budget = float(request.form.get('budget'))
    except (ValueError, TypeError):
        flash("Error: Invalid monthly budget.", "danger")
        return render_template('tracker.html')

    daily_budget = monthly_budget / 30

    dates = []
    amounts = []

    for key in request.form:
        if key.startswith('date_'):
            idx = key.split('_')[1]
            amount_key = f'amount_{idx}'
            date = request.form.get(key)
            amount = request.form.get(amount_key)
            if date and amount:
                try:
                    dates.append(pd.to_datetime(date))
                    amounts.append(float(amount))
                except (ValueError, TypeError):
                    flash("Error: Invalid date or amount.", "danger")
                    return render_template('tracker.html')

    if not dates or not amounts:
        flash("Error: At least one valid date and amount entry is required.", "danger")
        return render_template('tracker.html')

    df = pd.DataFrame({
        'Date': dates,
        'Amount': amounts
    })

    df['Day'] = df['Date'].dt.day
    df['Overspent'] = df['Amount'] - daily_budget
    df['Overspent_Flag'] = df['Amount'] > daily_budget
    df['Impact (%)'] = (df['Amount'] / monthly_budget) * 100

    # Linear Regression for predictions
    X = df['Day'].values.reshape(-1, 1)
    y = df['Amount'].values

    try:
        model = LinearRegression().fit(X, y)
        last_date = df['Date'].max()
        next_5_days = [last_date + timedelta(days=i) for i in range(1, 6)]
        next_5_days_numbers = [(df['Day'].max() + i) for i in range(1, 6)]
        future_predictions = model.predict(np.array(next_5_days_numbers).reshape(-1, 1))
        five_day_predictions = pd.DataFrame({
            'Date': next_5_days,
            'Predicted_Amount': future_predictions
        })
        five_day_predictions['Predicted_Amount'] = five_day_predictions['Predicted_Amount'].round(2)

        future_days = np.arange(df['Day'].max() + 1, 31).reshape(-1, 1)
        if len(future_days) == 0:
            monthly_predictions = np.array([])
            predicted_total = df['Amount'].sum()
        else:
            monthly_predictions = model.predict(future_days)
            predicted_total = df['Amount'].sum() + sum(monthly_predictions)
    except ValueError:
        flash("Error: Insufficient data for prediction.", "danger")
        return render_template('tracker.html')

    overspend = predicted_total - monthly_budget

    plt.figure(figsize=(10, 5))
    plt.plot(df['Date'], df['Amount'], marker='o', label='Daily Spending')
    plt.plot(five_day_predictions['Date'], five_day_predictions['Predicted_Amount'], marker='x', linestyle='--', label='Predicted Spending (Next 5 Days)')
    plt.axhline(daily_budget, color='red', linestyle='--', label=f'Daily Budget ₹{daily_budget:.0f}')
    plt.title('Spending vs Daily Budget with 5-Day Prediction')
    plt.xlabel('Date')
    plt.ylabel('Amount (₹)')
    plt.xticks(rotation=45)
    plt.grid(True)
    plt.legend()
    plt.tight_layout()

    img = io.BytesIO()
    plt.savefig(img, format='png')
    img.seek(0)
    plt.close()
    plot_url = base64.b64encode(img.getvalue()).decode()

    return render_template(
        'result.html',
        df=df,
        budget=monthly_budget,
        predicted=predicted_total if not np.isnan(predicted_total) else 0,
        overspend=overspend if not np.isnan(overspend) else 0,
        plot_url=plot_url,
        five_day_predictions=five_day_predictions
    )

if __name__ == '__main__':
    app.run(debug=True, use_reloader=False)