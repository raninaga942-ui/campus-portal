from flask import Flask, render_template, request, redirect, session
from flask_sqlalchemy import SQLAlchemy
from textblob import TextBlob

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///smart_campus.db'
app.secret_key = "super_secret_password" 
db = SQLAlchemy(app)

class Complaint(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    text = db.Column(db.String(200), nullable=False)
    mood = db.Column(db.String(50))
    category = db.Column(db.String(50), default='General') 
    status = db.Column(db.String(20), default='Pending')

with app.app_context():
    db.create_all()

@app.route('/', methods=['GET', 'POST'])
def home():
    if request.method == 'POST':
        user_text = request.form['complaint']
        
        score = TextBlob(user_text).sentiment.polarity
        detected_mood = "Negative" if score < -0.2 else "Positive" if score > 0.2 else "Neutral"
        
        text_lower = user_text.lower()
        if "wifi" in text_lower or "internet" in text_lower or "computer" in text_lower:
            detected_cat = "IT Dept"
        elif "ac" in text_lower or "water" in text_lower or "broken" in text_lower:
            detected_cat = "Facilities"
        elif "class" in text_lower or "schedule" in text_lower or "exam" in text_lower:
            detected_cat = "Academics"
        else:
            detected_cat = "General"
        
        new_complaint = Complaint(text=user_text, mood=detected_mood, category=detected_cat)
        db.session.add(new_complaint)
        db.session.commit()
        
        return redirect('/admin') 
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        if request.form['password'] == 'admin123':
            session['logged_in'] = True
            return redirect('/admin')
        else:
            return "<h3>Wrong Password!</h3> <a href='/login'>Try Again</a>"
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    return redirect('/')

@app.route('/admin')
def admin():
    if not session.get('logged_in'):
        return redirect('/login')
        
    all_complaints = Complaint.query.all()
    
    # --- NEW: COUNTING LOGIC FOR THE PIE CHART ---
    it_count = sum(1 for c in all_complaints if c.category == 'IT Dept')
    fac_count = sum(1 for c in all_complaints if c.category == 'Facilities')
    acad_count = sum(1 for c in all_complaints if c.category == 'Academics')
    gen_count = sum(1 for c in all_complaints if c.category == 'General')
    
    # Pack the numbers into a list to send to the HTML
    chart_numbers = [it_count, fac_count, acad_count, gen_count]
    
    return render_template('admin.html', complaints=all_complaints, chart_data=chart_numbers)

@app.route('/resolve/<int:id>', methods=['POST'])
def resolve(id):
    if not session.get('logged_in'):
        return redirect('/login')
        
    complaint_to_resolve = db.session.get(Complaint, id)
    if complaint_to_resolve:
        complaint_to_resolve.status = 'Resolved'
        db.session.commit()
    return redirect('/admin')

if __name__ == '__main__':
    app.run(debug=True)