from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from config import Config
from database import init_db
from models.user import User
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config.from_object(Config)

# Configure Upload Folder
UPLOAD_FOLDER = 'static/uploads/profiles'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Initialize DB connection check
init_db()

@app.route('/')
def index():
    if 'user' in session:
        role = session['role']
        if role == 'teacher':
            return redirect(url_for('teacher_dashboard'))
        elif role == 'student':
            return redirect(url_for('student_dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.find_by_username(username)
        
        if user and user['password'] == password:
            session['user'] = username
            session['role'] = user['role']
            session['name'] = user['name']
            
            if user['role'] == 'teacher':
                return redirect(url_for('teacher_dashboard'))
            elif user['role'] == 'student':
                return redirect(url_for('student_dashboard'))
        else:
            flash('Invalid username or password')
            
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/teacher/dashboard')
def teacher_dashboard():
    if 'user' not in session or session['role'] != 'teacher':
        return redirect(url_for('login'))
    return render_template('teacher_dashboard.html', name=session['name'])

@app.route('/student/dashboard')
def student_dashboard():
    if 'user' not in session or session['role'] != 'student':
        return redirect(url_for('login'))
    return render_template('student_dashboard.html', name=session['name'])

@app.route('/profile/edit')
def edit_profile():
    if 'user' not in session:
        return redirect(url_for('login'))
    
    user_data = User.find_by_username(session['user'])
    if not user_data:
        return redirect(url_for('logout'))
        
    return render_template('edit_profile.html', user=user_data)

@app.route('/profile/update', methods=['POST'])
def update_profile():
    if 'user' not in session:
        return redirect(url_for('login'))
        
    username = session['user']
    user = User.find_by_username(username)
    
    # 1. Basic Details
    update_data = {
        "name": request.form.get('name'),
        "email": request.form.get('email'),
        "phone": request.form.get('phone')
    }
    
    if session['role'] == 'teacher':
        update_data['department'] = request.form.get('department')
    elif session['role'] == 'student':
        update_data['roll_number'] = request.form.get('roll_number')

    # 2. Profile Picture
    if 'profile_pic' in request.files:
        file = request.files['profile_pic']
        if file and file.filename != '':
            filename = secure_filename(f"{username}_{file.filename}")
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            update_data['profile_pic'] = f"uploads/profiles/{filename}"

    # 3. Password Change
    old_password = request.form.get('old_password')
    new_password = request.form.get('new_password')
    confirm_password = request.form.get('confirm_password')
    
    if new_password:
        if not old_password:
            flash("Please enter current password to set a new one.")
            return redirect(url_for('edit_profile'))
            
        if user['password'] != old_password:
            flash("Incorrect current password.")
            return redirect(url_for('edit_profile'))
            
        if new_password != confirm_password:
            flash("New passwords do not match.")
            return redirect(url_for('edit_profile'))
            
        update_data['password'] = new_password

    # Update DB
    User.update_user(username, update_data)
    
    # Update Session
    session['name'] = update_data['name']
    
    flash("Profile updated successfully!")
    
    if session['role'] == 'teacher':
        return redirect(url_for('teacher_dashboard'))
    else:
        return redirect(url_for('student_dashboard'))


from models.attendance_session import AttendanceSession
import qrcode
import io
import base64

@app.route('/teacher/generate_qr', methods=['GET', 'POST'])
def generate_qr():
    if 'user' not in session or session['role'] != 'teacher':
        return redirect(url_for('login'))
        
    qr_image = None
    duration = 2 # Default
    
    if request.method == 'POST':
        subject = request.form['subject']
        duration = int(request.form.get('duration', 2))
        session_id = AttendanceSession.create_session(subject, session['user'], duration)
        
        # Generate QR
        qr = qrcode.make(session_id)
        buffered = io.BytesIO()
        qr.save(buffered, format="PNG")
        qr_image = base64.b64encode(buffered.getvalue()).decode("utf-8")
        
    return render_template('generate_qr.html', qr_image=qr_image, duration=duration)

@app.route('/mark_violation', methods=['POST'])
def mark_violation():
    if 'user' not in session:
        return jsonify({"success": False, "message": "Unauthorized"}), 401
        
    data = request.get_json()
    reason = data.get('reason', 'Security Violation')
    
    Attendance.mark_violation(session['user'], reason)
    return jsonify({"success": True, "message": "Violation recorded"})


from models.attendance import Attendance

@app.route('/student/scan')
def scan_qr():
    if 'user' not in session or session['role'] != 'student':
        return redirect(url_for('login'))
    return render_template('scan_qr.html')

@app.route('/student/mark_attendance', methods=['POST'])
def mark_attendance():
    if 'user' not in session or session['role'] != 'student':
        return jsonify({"success": False, "message": "Unauthorized"}), 401
        
    data = request.json
    session_id = data.get('session_id')
    
    if not session_id:
        return jsonify({"success": False, "message": "Invalid QR Code"}), 400
        
    # Verify session validity
    sess = AttendanceSession.get_session(session_id)
    if not sess:
        return jsonify({"success": False, "message": "Invalid Session"}), 400
        
    valid, message = AttendanceSession.is_valid(session_id)
    if not valid:
        return jsonify({"success": False, "message": message}), 400
        
    # Mark attendance
    success, message = Attendance.mark_attendance(session['user'], sess)
    
    return jsonify({"success": success, "message": message})


@app.route('/student/history')
def student_history():
    if 'user' not in session or session['role'] != 'student':
        return redirect(url_for('login'))
        
    history = Attendance.get_student_history(session['user'])
    return render_template('student_history.html', history=history)

    return render_template('student_history.html', history=history)

@app.route('/teacher/today')
def teacher_today():
    if 'user' not in session or session['role'] != 'teacher':
        return redirect(url_for('login'))
        
    attendance = Attendance.get_todays_attendance()
    return render_template('teacher_today.html', attendance=attendance)


    attendance = Attendance.get_todays_attendance()
    return render_template('teacher_today.html', attendance=attendance)

from models.notification import Notification

@app.route('/teacher/notify', methods=['GET', 'POST'])
def teacher_notify():
    if 'user' not in session or session['role'] != 'teacher':
        return redirect(url_for('login'))
        
    if request.method == 'POST':
        title = request.form['title']
        message = request.form['message']
        Notification.create_notification(title, message, session['user'])
        flash("Notification posted successfully!")
        return redirect(url_for('teacher_dashboard'))
        
    return render_template('teacher_notify.html')

@app.route('/student/notifications')
def student_notifications():
    if 'user' not in session or session['role'] != 'student':
        return redirect(url_for('login'))
        

    notifications = Notification.get_all_notifications()
    return render_template('student_notifications.html', notifications=notifications)

@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user' not in session:
        return redirect(url_for('login'))
        
    user = User.find_by_username(session['user'])
    
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        
        update_data = {
            "name": name,
            "email": email,
            "password": password # In production, hash this!
        }
        
        User.update_user(session['user'], update_data)
        session['name'] = name # Update session
        flash("Profile updated successfully!")
        return redirect(url_for('profile'))
        
    return render_template('profile.html', user=user)

    return render_template('profile.html', user=user)

@app.route('/teacher/analytics')
def teacher_analytics():
    if 'user' not in session or session['role'] != 'teacher':
        return redirect(url_for('login'))
        
    subject_data = Attendance.get_subject_counts()
    status_data = Attendance.get_status_counts()
    
    # Prepare data for Chart.js
    subjects = [item['_id'] for item in subject_data]
    subject_counts = [item['count'] for item in subject_data]
    
    return render_template('teacher_analytics.html', 
                         subjects=subjects, 
                         subject_counts=subject_counts)

@app.route('/teacher/delete_attendance/<string:record_id>')
def delete_attendance(record_id):
    if 'user' not in session or session['role'] != 'teacher':
        return redirect(url_for('login'))
        
    Attendance.delete_record(record_id)
    flash("Attendance record deleted (Proxy removed).")
    return redirect(url_for('teacher_today'))

@app.route('/student/analytics')
def student_analytics():
    if 'user' not in session or session['role'] != 'student':
        return redirect(url_for('login'))
        
    stats = Attendance.get_student_stats(session['user'])
    subjects = [item['_id'] for item in stats]
    counts = [item['count'] for item in stats]
    
    return render_template('student_analytics.html', subjects=subjects, counts=counts)

if __name__ == '__main__':
    app.run(debug=True)
