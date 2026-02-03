from pymongo import MongoClient
from config import Config

client = MongoClient(Config.MONGO_URI)
db = client.get_database()

users_collection = db.users
attendance_collection = db.attendance
notifications_collection = db.notifications

def init_db():
    # Helper to check connection
    try:
        client.admin.command('ping')
        print("Pinged your deployment. You successfully connected to MongoDB!")
    except Exception as e:
        print(e)
