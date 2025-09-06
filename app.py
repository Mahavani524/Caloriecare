from flask import Flask, request, jsonify, render_template, session
from flask_cors import CORS
import random
import smtplib
from email.message import EmailMessage
from datetime import datetime, timedelta
import mysql.connector

def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",        # default user in XAMPP
        password="",        # usually empty for XAMPP
        database="caloriecare"
    )

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'
CORS(app)

# Static calorie data
calorie_data = {
    "idli": 60, "dosa": 120, "upma": 100, "pongal": 150, "poori": 200,
    "appam": 130, "uthappam": 140, "vadai": 80, "kesari": 100, "puttu": 100,
    "rice with sambar": 300, "rice with rasam": 250, "curd rice": 200, "veg biryani": 250,
    "vegetable pulao": 220, "lemon rice": 230, "nonveg briyani": 240, "rice with kuruma": 270,
    "sambar sadam": 280, "parotta with salna": 189,
    "sundal": 100, "bhel puri": 150, "cutlet": 120, "fruit bowl": 90,
    "samosa": 140, "bread omelette": 180, "boiled corn": 100, "banana bajji": 90, "murukku": 100, "mixture": 110,
    "chapathi with kuruma": 250, "veg soup": 210,
    "chappathi": 250, "lemon rice": 190, "khichdi": 160, "idiyappam": 230, "boiled rice": 140
}

@app.route('/')
def home():
    return render_template("index.html")



@app.route('/thankyou')
def thankyou():
    return render_template("thankyou.html")

@app.route('/send-otp', methods=['POST'])
def send_otp():
    email = request.form.get('email')
    otp = str(random.randint(1000, 9999))
    session['otp'] = otp
    session['email'] = email
    session['otp_expiry'] = (datetime.now() + timedelta(minutes=2)).timestamp()
    session.permanent = True

    msg = EmailMessage()
    msg['Subject'] = 'Your CalorieCare OTP'
    msg['From'] = 'mahavanikb@gmail.com'
    msg['To'] = email
    msg.set_content(f'Your OTP is: {otp}')

    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login('mahavanikb@gmail.com', 'zjhz ghrl igwf ueao')
            smtp.send_message(msg)
        return jsonify(success=True)
    except Exception as e:
        print("Email error:", e)
        return jsonify(success=False, message="Failed to send OTP.")

@app.route('/verify-otp', methods=['POST'])
def verify_otp():
    entered_otp = request.form.get('otp')
    expiry = session.get('otp_expiry', 0)
    if datetime.now().timestamp() > expiry:
        return jsonify(success=False, message="OTP expired. Please request a new one.")
    if entered_otp == session.get('otp'):
        return jsonify(success=True)
    return jsonify(success=False, message="Invalid OTP")

@app.route('/get_calories', methods=['POST'])
def get_calories():
    data = request.get_json()
    items = data.get('foodItems', [])
    total_calories = 0
    found_items = []

    for item in items:
        cleaned = item.strip().lower()
        if cleaned in calorie_data:
            cal = calorie_data[cleaned]
            total_calories += cal
            found_items.append({"item": item.strip(), "calories": cal})
        else:
            found_items.append({"item": item.strip(), "calories": "Not Found"})

    return jsonify(success=True, totalCalories=total_calories, items=found_items)
@app.route('/get_suggestions', methods=['POST'])
def get_suggestions():
    data = request.get_json()
    email = session.get('email', 'unknown@example.com')
    age = data.get('age')
    height = data.get('height')
    weight = data.get('weight')
    bmi = data.get('bmi')
    calories = data.get('calories')
    advice = data.get('advice')
    suggestions = data.get('suggestions')
    if age < 5 or age > 110:
        return jsonify(success=False, message="Age must be between 5 and 110 to use CalorieCare."), 400

    bmi = 0
    advice = ""

    if height > 0:
        bmi = weight / ((height / 100) ** 2)

    if bmi < 18.5:
        advice = "You are underweight. Consider calorie-rich foods."
    elif 18.5 <= bmi <= 24.9:
        advice = "You have a healthy BMI. Maintain a balanced diet."
    elif 25 <= bmi <= 29.9:
        advice = "You are overweight. Focus on low-calorie, nutrient-dense meals."
    else:
        advice = "Obese range. Please consider medical guidance."

    # Suggestions and ranges
    suggestions = []
    healthy_bmi = ""
    ideal_height = ""
    ideal_weight = ""

    if 5 <= age <= 10:
        suggestions = ["Fruit Purees", "Boiled Veg", "Idli", "Dal Rice"]
        healthy_bmi = "14 – 17"
        ideal_height = "105 – 140 cm"
        ideal_weight = "16 – 32 kg"
    elif 11 <= age <= 20:
        suggestions = ["Paneer Wrap", "Fruit Bowl", "Sandwich", "Egg Dosa"]
        healthy_bmi = "16.5 – 22"
        ideal_height = "140 – 175 cm"
        ideal_weight = "35 – 65 kg"
    elif 21 <= age <= 40:
        suggestions = ["Brown Rice", "Grilled Chicken", "Chapati", "Veg Soup"]
        healthy_bmi = "18.5 – 24.9"
        ideal_height = "155 – 180 cm"
        ideal_weight = "50 – 75 kg"
    elif 41 <= age <= 60:
        suggestions = ["Oats", "Soup", "Chapati", "Curd Rice"]
        healthy_bmi = "19 – 25"
        ideal_height = "150 – 175 cm"
        ideal_weight = "55 – 80 kg"
    elif 61 <= age <= 110:
        suggestions = ["Khichdi", "Boiled Rice", "Juices", "Upma"]
        healthy_bmi = "21 – 27"
        ideal_height = "145 – 170 cm"
        ideal_weight = "50 – 75 kg"

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO users (email, age, height, weight, bmi, calories, advice, suggestions)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """, (email, age, height, weight, bmi, calories, advice, suggestions))
    conn.commit()
    cursor.close()
    conn.close()

    return jsonify({'message': 'Data saved successfully!'})


# Admin login (POST) - no authentication
@app.route('/admin', methods=['POST'])
def admin_login():
    email = request.form.get('admin_email')
    return f"""
    <h2>Welcome Admin</h2>
    <p>Email: {email}</p>
    <p>You are now in the admin panel (no authentication).</p>
    <p><a href='/admin_panel'>→ Click here to view user data</a></p>
    """

# Admin data panel (GET)
@app.route('/admin_panel')
def admin_panel():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users ORDER BY id DESC")
    users = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admin_panel.html', users=users)

    html = """
    <h2 style='text-align:center;'>All User Data</h2>
    <table border='1' style='width:100%; border-collapse: collapse; text-align:center;'>
        <tr>
            <th>Email</th><th>Age</th><th>BMI</th><th>Calories</th>
            <th>Advice</th><th>Suggestions</th>
        </tr>
    """
    for user in users:
        html += f"""
        <tr>
            <td>{user['email']}</td>
            <td>{user['age']}</td>
            <td>{user['bmi']}</td>
            <td>{user['calories']}</td>
            <td>{user['advice']}</td>
            <td>{user['suggestions']}</td>
            <td>{user['created_at']}</td>
        </tr>
        """
    html += "</table>"
    return html

if __name__ == '__main__':
    app.run(debug=True)   