from database import notifications_collection
from datetime import datetime
from bson.objectid import ObjectId

class Notification:
    @staticmethod
    def create_notification(title, message, teacher_id, n_type="announcement"):
        notification = {
            "title": title,
            "message": message,
            "teacher_id": teacher_id,
            "type": n_type, # "announcement" or "assignment"
            "date_posted": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "registrations": [], # List of student_id
            "submissions": [] # List of {student_id, file_path, date_submitted}
        }
        result = notifications_collection.insert_one(notification)
        return str(result.inserted_id)

    @staticmethod
    def get_all_notifications():
        return list(notifications_collection.find().sort("date_posted", -1))

    @staticmethod
    def get_notification_by_id(notification_id):
        return notifications_collection.find_one({"_id": ObjectId(notification_id)})

    @staticmethod
    def register_student(notification_id, student_id):
        notifications_collection.update_one(
            {"_id": ObjectId(notification_id)},
            {"$addToSet": {"registrations": student_id}}
        )

    @staticmethod
    def submit_assignment(notification_id, student_id, file_path):
        submission = {
            "student_id": student_id,
            "file_path": file_path,
            "date_submitted": datetime.now().strftime("%Y-%m-%d %H:%M")
        }
        # First remove any existing submission from this student
        notifications_collection.update_one(
            {"_id": ObjectId(notification_id)},
            {"$pull": {"submissions": {"student_id": student_id}}}
        )
        # Then add the new one
        notifications_collection.update_one(
            {"_id": ObjectId(notification_id)},
            {"$push": {"submissions": submission}}
        )
