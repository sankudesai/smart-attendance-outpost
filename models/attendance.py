from database import attendance_collection, users_collection
from datetime import datetime

class Attendance:
    @staticmethod
    def mark_attendance(student_username, session_data, step=1, confirmation_code=None):
        # Check if already marked for this session
        existing = attendance_collection.find_one({
            "student_username": student_username,
            "session_id": session_data['session_id']
        })
        
        if step == 1:
            if existing:
                return False, "Process already started or completed."
            
            record = {
                "student_username": student_username,
                "session_id": session_data['session_id'],
                "subject": session_data['subject'],
                "date": datetime.now().strftime("%Y-%m-%d"),
                "timestamp": datetime.now().strftime("%H:%M:%S"),
                "status": "Scanning (Locked)",
                "is_flagged": False,
                "is_locked": True,
                "teacher_id": session_data['teacher_id']
            }
            attendance_collection.insert_one(record)
            return True, "Locked. Waiting for confirmation scan."

        elif step == 2:
            if not existing:
                return False, "Please scan the primary QR first."
            
            if existing['status'] == "Present":
                return False, "Attendance already confirmed."

            if confirmation_code != session_data.get('confirmation_id'):
                return False, "Invalid Confirmation Code."

            attendance_collection.update_one(
                {"_id": existing['_id']},
                {"$set": {
                    "status": "Present",
                    "is_locked": False,
                    "timestamp": datetime.now().strftime("%H:%M:%S")
                }}
            )
            return True, "Attendance Verified Successfully!"

        return False, "Invalid step."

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

    @staticmethod
    def delete_record(record_id):
        from bson import ObjectId
        attendance_collection.delete_one({"_id": ObjectId(record_id)})

    @staticmethod
    def update_status(record_id, status):
        from bson import ObjectId
        attendance_collection.update_one(
            {"_id": ObjectId(record_id)},
            {"$set": {"status": status, "is_flagged": "Flagged" in status}}
        )

    @staticmethod
    def get_student_stats(username):
        pipeline = [
            {"$match": {"student_username": username}},
            {"$group": {"_id": "$subject", "count": {"$sum": 1}}}
        ]
        return list(attendance_collection.aggregate(pipeline))
