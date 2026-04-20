from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from groq import Groq  
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os
import re

app = Flask(__name__)
app.secret_key = "test"

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///career_app.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

from models import db, User, CareerTest
db.init_app(app)

# Sử dụng Groq API thay vì OpenAI
GROQ_API_KEY = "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"
groq_client = Groq(api_key=GROQ_API_KEY)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid credentials', 'danger')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        fullname = request.form['fullname']
        gender = request.form['gender']
        birthdate_str = request.form['birthdate']
        phone = request.form['phone']
        password = request.form['password']
        birthdate = datetime.strptime(birthdate_str, '%Y-%m-%d').date()
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
        new_user = User(username=username, fullname=fullname, gender=gender,
                        birthdate=birthdate, phone=phone, password=hashed_password)
        db.session.add(new_user)
        db.session.commit()
        flash('Registration successful!', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('dashboard.html')

@app.route('/career-guidance', methods=['GET', 'POST'])
def career_guidance():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        answers = {f'q{i}': request.form.get(f'q{i}') for i in range(1, 71)}
        additional_info = request.form.get('additional_info')

        # Phân tích MBTI
        EI = [1, 8, 15, 22, 29, 36, 43, 50, 57, 64]
        SN = [2, 3, 9, 10, 16, 17, 23, 24, 30, 31, 38, 39, 44, 45, 51, 52, 58, 59, 65, 66]
        TF = [4, 5, 11, 12, 18, 19, 25, 26, 32, 33, 40, 41, 46, 47, 53, 54, 60, 61, 67, 68]
        JP = [6, 7, 13, 14, 20, 21, 27, 28, 34, 35, 42, 48, 49, 55, 56, 62, 63, 69, 70]

        def count_mbti(group):
            a_count = sum(1 for q in group if answers.get(f'q{q}', '').endswith('a'))
            b_count = sum(1 for q in group if answers.get(f'q{q}', '').endswith('b'))
            return a_count, b_count

        e, i = count_mbti(EI)
        s, n = count_mbti(SN)
        t, f = count_mbti(TF)
        j, p = count_mbti(JP)

        mbti = ''
        mbti += 'E' if e > i else 'I'
        mbti += 'S' if s > n else 'N'
        mbti += 'T' if t > f else 'F'
        mbti += 'J' if j > p else 'P'

        prompt = f'''
        Người dùng có kết quả trắc nghiệm MBTI là: {mbti}.
        Thông tin bổ sung: {additional_info}.
        Hãy phân tích và đưa ra định hướng nghề nghiệp với các nội dung sau (trả lời bằng tiếng Việt):
        1. Giải thích tại sao lại thuộc nhóm MBTI {mbti} (dựa trên đặc điểm nhóm đó).
        2. Gợi ý các nghề nghiệp phù hợp (3-5 nghề).
        3. Ưu nhược điểm của từng nghề.
        4. Mô tả chi tiết nghề nghiệp, cơ hội, kĩ năng cần thiết, lộ trình học tập.
        5. Đánh giá tương lai nghề đó trong 5-10 năm tới.
        
        Lưu ý: Trình bày rõ ràng, có cấu trúc với các tiêu đề nhỏ.
        '''

        try:
            # Sử dụng Groq API thay vì OpenAI
            response = groq_client.chat.completions.create(
                model="llama-3.1-8b-instant",  # Hoặc "llama3-8b-8192", "mixtral-8x7b-32768"
                messages=[
                    {"role": "system", "content": "Bạn là chuyên gia định hướng nghề nghiệp với kiến thức sâu rộng về MBTI và thị trường lao động. Hãy trả lời bằng tiếng Việt."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=4000
            )
            result = response.choices[0].message.content.strip()
            
        except Exception as e:
            flash(f"Lỗi khi kết nối AI service: {e}", 'danger')
            return redirect(url_for('career_guidance'))

        if result:
            new_test = CareerTest(
                user_id=session['user_id'],
                question_answers=", ".join(answers.values()),
                mbti_type=mbti,
                prediction_result=result
            )
        
            db.session.add(new_test)
            db.session.commit()
            session['last_test_id'] = new_test.id
            session['last_result'] = result
            session['mbti_type'] = mbti
            return redirect(url_for('career_result'))

    return render_template('career_guidance.html')
@app.route('/history')
def history():
    """Trang lịch sử làm bài đơn giản"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Lấy tất cả bài test của user hiện tại
    user_id = session['user_id']
    tests = CareerTest.query.filter_by(user_id=user_id)\
        .order_by(CareerTest.id.desc())\
        .all()
    
    return render_template('history.html', tests=tests)
@app.route("/video")
def video():
    return render_template("video.html")

@app.route("/course")
def course():
    return render_template("course.html")

@app.route("/cv")
def cv():
    return render_template("cv.html")

@app.route("/career_guidance1")
def career_guidance1():
    return render_template("career_guidance1.html")

@app.route("/career_guidance2")
def career_guidance2():
    return render_template("career_guidance2.html")

@app.route('/career-result')
def career_result():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if 'last_result' not in session:
        flash('Không tìm thấy kết quả. Vui lòng thực hiện bài test trước.', 'warning')
        return redirect(url_for('career_guidance'))
    
    result = session['last_result']
    mbti_type = session.get('mbti_type')
    image_exists = False
    if mbti_type:
        image_path = os.path.join(app.static_folder, 'images', 'mbti', f'{mbti_type}.png')
        image_exists = os.path.exists(image_path)

    return render_template('career_result.html', 
                         result=result, 
                         mbti_type=mbti_type,
                         image_exists=image_exists)

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('last_result', None)
    session.pop('mbti_type', None)
    flash('Bạn đã đăng xuất.', 'success')
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)

# Thêm route này vào app.py (sau route /career-result)

@app.route('/history')
def history():
    """Trang lịch sử làm bài đơn giản"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Lấy tất cả bài test của user hiện tại
    user_id = session['user_id']
    tests = CareerTest.query.filter_by(user_id=user_id)\
        .order_by(CareerTest.id.desc())\
        .all()
    
    return render_template('history.html', tests=tests)


    
   