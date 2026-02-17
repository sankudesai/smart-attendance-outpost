from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from config import Config
from database import init_db
from models.user import User
from models.attendance_session import AttendanceSession
from models.attendance import Attendance
from models.notification import Notification
from werkzeug.utils import secure_filename
import os
import qrcode
import io
import base64

app = Flask(__name__)
app.config.from_object(Config)

# Configure Upload Folders
UPLOAD_PROFILE_FOLDER = 'static/uploads/profiles'
UPLOAD_ASSIGNMENT_FOLDER = 'static/uploads/assignments'
app.config['UPLOAD_FOLDER'] = UPLOAD_PROFILE_FOLDER
app.config['UPLOAD_ASSIGNMENT_FOLDER'] = UPLOAD_ASSIGNMENT_FOLDER
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['UPLOAD_ASSIGNMENT_FOLDER'], exist_ok=True)

# Initialize DB connection check
init_db()

@app.route('/')
def index():
    return render_template('index.html')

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
    
    notifications = Notification.get_all_notifications()
    # Filter notifications for this teacher if needed, or show all
    # For now, showing all notifications to teachers as well
    return render_template('teacher_dashboard.html', name=session['name'], notifications=notifications)

@app.route('/student/dashboard')
def student_dashboard():
    if 'user' not in session or session['role'] != 'student':
        return redirect(url_for('login'))
    return render_template('student_dashboard.html', name=session['name'])

@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user' not in session:
        return redirect(url_for('login'))
    
    username = session['user']
    user = User.find_by_username(username)
    
    if request.method == 'POST':
        update_data = {
            "name": request.form.get('name'),
            "email": request.form.get('email'),
            "phone": request.form.get('phone')
        }
        
        if session['role'] == 'teacher':
            update_data['department'] = request.form.get('department')
        elif session['role'] == 'student':
            update_data['roll_number'] = request.form.get('roll_number')

        # Profile Picture
        if 'profile_pic' in request.files:
            file = request.files['profile_pic']
            if file and file.filename != '':
                filename = secure_filename(f"{username}_{file.filename}")
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                update_data['profile_pic'] = f"uploads/profiles/{filename}"

        # Password Change
        new_password = request.form.get('new_password')
        if new_password:
            old_password = request.form.get('old_password')
            confirm_password = request.form.get('confirm_password')
            
            if not old_password or user['password'] != old_password:
                flash("Incorrect or missing current password.")
                return redirect(url_for('profile'))
            if new_password != confirm_password:
                flash("New passwords do not match.")
                return redirect(url_for('profile'))
            update_data['password'] = new_password

        User.update_user(username, update_data)
        session['name'] = update_data['name']
        flash("Profile updated successfully!")
        return redirect(url_for('profile'))
        
    return render_template('profile.html', user=user)


@app.route('/teacher/generate_qr', methods=['GET', 'POST'])
def generate_qr():
    if 'user' not in session or session['role'] != 'teacher':
        return redirect(url_for('login'))
        
    qr_image = None
    duration = 2
    subject = None
    sess_id = request.args.get('session_id')
    is_confirm = request.args.get('confirm') == 'true'

    if request.method == 'POST':
        subject = request.form['subject']
        duration = int(request.form.get('duration', 2))
        sess_id = AttendanceSession.create_session(subject, session['user'], duration)
        return redirect(url_for('generate_qr', session_id=sess_id))

    if sess_id:
        sess = AttendanceSession.get_session(sess_id)
        if not sess: return redirect(url_for('teacher_dashboard'))
        
        qr_data = sess_id
        if is_confirm:
            qr_data = sess.get('confirmation_id') or AttendanceSession.generate_confirmation(sess_id)
        
        qr = qrcode.make(qr_data)
        buffered = io.BytesIO()
        qr.save(buffered, format="PNG")
        qr_image = base64.b64encode(buffered.getvalue()).decode("utf-8")
        subject = sess['subject']
        duration = sess['duration']

    return render_template('generate_qr.html', qr_image=qr_image, duration=duration, session_id=sess_id, is_confirm=is_confirm, subject=subject)

@app.route('/mark_violation', methods=['POST'])
def mark_violation():
    if 'user' not in session:
        return jsonify({"success": False, "message": "Unauthorized"}), 401
        
    data = request.get_json()
    reason = data.get('reason', 'Security Violation')
    
    Attendance.mark_violation(session['user'], reason)
    return jsonify({"success": True, "message": "Violation recorded"})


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
    decoded_text = data.get('session_id') # This is the QR content
    
    if not decoded_text:
        return jsonify({"success": False, "message": "Invalid QR Code"}), 400

    step = data.get('step', 1)
    is_step2 = (step == 2)
    
    # We need the parent session ID regardless. 
    session_id = data.get('original_session_id') if is_step2 else decoded_text
    
    sess = AttendanceSession.get_session(session_id)
    if not sess:
        return jsonify({"success": False, "message": "Session not found"}), 400

    if is_step2:
        success, message = Attendance.mark_attendance(session['user'], sess, step=2, confirmation_code=decoded_text)
    else:
        valid, msg = AttendanceSession.is_valid(session_id)
        if not valid: return jsonify({"success": False, "message": msg}), 400
        success, message = Attendance.mark_attendance(session['user'], sess, step=1)
    
    return jsonify({"success": success, "message": message, "step": 2 if is_step2 else 1, "session_id": session_id})


@app.route('/student/history')
def student_history():
    if 'user' not in session or session['role'] != 'student':
        return redirect(url_for('login'))
        
    history = Attendance.get_student_history(session['user'])
    return render_template('student_history.html', history=history)


@app.route('/teacher/today')
def teacher_today():
    if 'user' not in session or session['role'] != 'teacher':
        return redirect(url_for('login'))
        
    attendance = Attendance.get_todays_attendance()
    return render_template('teacher_today.html', attendance=attendance)


@app.route('/teacher/notify', methods=['GET', 'POST'])
def teacher_notify():
    if 'user' not in session or session['role'] != 'teacher':
        return redirect(url_for('login'))
        
    if request.method == 'POST':
        title = request.form['title']
        message = request.form['message']
        n_type = request.form.get('type', 'announcement')
        Notification.create_notification(title, message, session['user'], n_type)
        flash(f"{n_type.capitalize()} posted successfully!")
        return redirect(url_for('teacher_dashboard'))
        
    return render_template('teacher_notify.html')

@app.route('/student/register_assignment/<string:notification_id>')
def register_assignment(notification_id):
    if 'user' not in session or session['role'] != 'student':
        return redirect(url_for('login'))
        
    Notification.register_student(notification_id, session['user'])
    flash("Successfully registered for the assignment!")
    return redirect(url_for('student_notifications'))

@app.route('/student/submit_assignment/<string:notification_id>', methods=['POST'])
def submit_assignment(notification_id):
    if 'user' not in session or session['role'] != 'student':
        return redirect(url_for('login'))
        
    if 'assignment_file' not in request.files:
        flash("No file selected")
        return redirect(url_for('student_notifications'))
        
    file = request.files['assignment_file']
    if file and file.filename != '':
        filename = secure_filename(f"{session['user']}_{notification_id}_{file.filename}")
        file_path = os.path.join(app.config['UPLOAD_ASSIGNMENT_FOLDER'], filename)
        file.save(file_path)
        
        # Save relative path for display
        relative_path = f"uploads/assignments/{filename}"
        Notification.submit_assignment(notification_id, session['user'], relative_path)
        flash("Assignment submitted successfully!")
    
    return redirect(url_for('student_notifications'))

@app.route('/teacher/assignment_status/<string:notification_id>')
def assignment_status(notification_id):
    if 'user' not in session or session['role'] != 'teacher':
        return redirect(url_for('login'))
        
    notification = Notification.get_notification_by_id(notification_id)
    if not notification:
        flash("Notification not found")
        return redirect(url_for('teacher_dashboard'))
        
    students = User.get_all_students()
    
    # Process students to include registration and submission data
    student_status = []
    for student in students:
        reg_status = student['username'] in notification.get('registrations', [])
        submission = next((s for s in notification.get('submissions', []) if s['student_id'] == student['username']), None)
        
        student_status.append({
            "name": student['name'],
            "username": student['username'],
            "registered": reg_status,
            "submitted": submission is not None,
            "file_path": submission['file_path'] if submission else None,
            "date_submitted": submission['date_submitted'] if submission else None
        })
        
    return render_template('assignment_status.html', notification=notification, student_status=student_status)

@app.route('/student/notifications')
def student_notifications():
    if 'user' not in session or session['role'] != 'student':
        return redirect(url_for('login'))
        

    notifications = Notification.get_all_notifications()
    return render_template('student_notifications.html', notifications=notifications)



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

@app.route('/teacher/update_status/<string:record_id>/<string:status>')
def update_status(record_id, status):
    if 'user' not in session or session['role'] != 'teacher':
        return redirect(url_for('login'))
        
    Attendance.update_status(record_id, status)
    flash(f"Attendance status updated to {status}.")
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
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
