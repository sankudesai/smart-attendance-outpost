from database import attendance_collection, users_collection
from datetime import datetime

class Attendance:
    @staticmethod
    def mark_attendance(student_username, session_data):
        # Check if already marked for this session
        existing = attendance_collection.find_one({
            "student_username": student_username,
            "session_id": session_data['session_id']
        })
        
        if existing:
            return False, "Attendance already marked."

        record = {
            "student_username": student_username,
            "session_id": session_data['session_id'],
            "subject": session_data['subject'],
            "date": datetime.now().strftime("%Y-%m-%d"),
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "status": "Present",
            "is_flagged": False,
            "violation_reason": None,
            "teacher_id": session_data['teacher_id']
        }
        
        attendance_collection.insert_one(record)
        return True

    @staticmethod
    def mark_violation(student_username, reason="Unknown Violation"):
        # Check if already marked present
        today = datetime.now().strftime("%Y-%m-%d")
        existing = attendance_collection.find_one({
            "student_username": student_username,
            "date": today
        })
        
        if existing and existing.get("status") == "Present":
            return False # Already marked present, don't override with violation
            
        record = {
            "student_username": student_username,
            "subject": "General", # Ideally we'd know the subject, but violation might happen before scan
            "date": today,
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "status": "Absent (Flagged)",
            "is_flagged": True,
            "violation_reason": reason
        }
        # Avoid duplicate violation logs for same day
        if not existing: 
            attendance_collection.insert_one(record)
        return True
    
    @staticmethod
    def get_student_history(username):
        return list(attendance_collection.find({"student_username": username}))

    @staticmethod
    def get_todays_attendance():
        today = datetime.now().strftime("%Y-%m-%d")
        return list(attendance_collection.find({"date": today}))
        
    @staticmethod
    def get_subject_counts():
        pipeline = [
            {"$group": {"_id": "$subject", "count": {"$sum": 1}}}
        ]
        return list(attendance_collection.aggregate(pipeline))
        
    @staticmethod
    def get_status_counts():
        pipeline = [
             {"$group": {"_id": "$status", "count": {"$sum": 1}}}
        ]
        return list(attendance_collection.aggregate(pipeline))
