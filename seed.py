from database import init_db, users_collection
from models.user import User

init_db()

# Clear existing users to avoid duplicates during dev
users_collection.delete_many({})

# Create Teacher
User.create_user("teacher1", "pass123", "teacher", "John Doe", "teacher@school.com")
print("Created teacher1")

# Create Student
User.create_user("student1", "pass123", "student", "Jane Smith", "student@school.com")
print("Created student1")

print("Database seeded successfully!")
