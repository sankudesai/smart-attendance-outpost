import uuid
from datetime import datetime, timedelta
from database import db

sessions_collection = db.sessions

class AttendanceSession:
    @staticmethod
    def create_session(subject, teacher_username, duration=2):
        session_data = {
            "session_id": str(uuid.uuid4()),
            "subject": subject,
            "teacher_username": teacher_username,
            "created_at": datetime.now(),
            "duration": int(duration), # Store duration in minutes
            "is_active": True
        }
        sessions_collection.insert_one(session_data)
        return session_data["session_id"]

    @staticmethod
    def get_session(session_id):
        return sessions_collection.find_one({"session_id": session_id})

    @staticmethod
    def is_valid(session_id):
        session = AttendanceSession.get_session(session_id)
        if not session:
            return False, "Invalid QR Code"
            
        time_limit = timedelta(minutes=session.get('duration', 2))
        if datetime.now() - session['created_at'] > time_limit:
            return False, "QR Code Expired"
        return True
