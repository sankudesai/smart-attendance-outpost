from database import users_collection

class User:
    def __init__(self, username, password, role, name, email):
        self.username = username
        self.password = password
        self.role = role
        self.name = name
        self.email = email

    @staticmethod
    def create_user(username, password, role, name, email):
        user_data = {
            "username": username,
            "password": password, # In production, use hashing!
            "role": role,
            "name": name,
            "email": email
        }
        users_collection.insert_one(user_data)

    @staticmethod
    def find_by_username(username):
        return users_collection.find_one({"username": username})
        
    @staticmethod
    def update_user(username, data):
        users_collection.update_one(
            {"username": username},
            {"$set": data}
        )
    
    @staticmethod
    def get_user_by_id(user_id):
        # implementing if needed for session
        pass

    @staticmethod
    def get_all_students():
        return list(users_collection.find({"role": "student"}))
