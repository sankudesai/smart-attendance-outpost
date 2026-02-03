from database import notifications_collection
from datetime import datetime

class Notification:
    @staticmethod
    def create_notification(title, message, teacher_id):
        notification = {
            "title": title,
            "message": message,
            "teacher_id": teacher_id,
            "date_posted": datetime.now().strftime("%Y-%m-%d %H:%M")
        }
        notifications_collection.insert_one(notification)
        return True

    @staticmethod
    def get_all_notifications():
        return list(notifications_collection.find().sort("date_posted", -1))
