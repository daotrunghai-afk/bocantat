from flask_sqlalchemy import SQLAlchemy
db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'user'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    fullname = db.Column(db.String(100), nullable=False)
    gender = db.Column(db.String(10), nullable=False)
    birthdate = db.Column(db.Date, nullable=False)
    phone = db.Column(db.String(15), nullable=False)
    password = db.Column(db.String(255), nullable=False)

    def __repr__(self):
        return f'<User {self.username}>'

class CareerTest(db.Model):
    __tablename__ = 'career_test'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    question_answers = db.Column(db.Text, nullable=False)
    mbti_type = db.Column(db.String(4), nullable=True)  # Thêm trường này
    prediction_result = db.Column(db.Text, nullable=False)
    user = db.relationship('User', backref=db.backref('career_tests', lazy=True))

    def __repr__(self):
        return f'<CareerTest {self.id}>'