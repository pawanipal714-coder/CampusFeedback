from app import app, db
from models import User, Complaint
from werkzeug.security import generate_password_hash

def seed_database():
    with app.app_context():
        # Create all tables
        db.create_all()
        print("Database tables created.")

        # Check if admin already exists
        admin_user = User.query.filter_by(email='admin@college.edu').first()
        if not admin_user:
            admin = User(
                username='SuperAdmin',
                email='admin@college.edu',
                password_hash=generate_password_hash('admin123', method='pbkdf2:sha256'),
                role='admin'
            )
            db.session.add(admin)
            
            student = User(
                username='StudentDemo',
                email='student@college.edu',
                password_hash=generate_password_hash('student1', method='pbkdf2:sha256'),
                role='student'
            )
            db.session.add(student)
            
            db.session.commit()
            print("Added default Admin (admin@college.edu / admin123)")
            print("Added default Student (student@college.edu / student1)")

            # Add demo complaints
            c1 = Complaint(
                title="Broken Fan in Hostel A",
                description="The ceiling fan in room 102 is making a strange noise and won't spin fast.",
                category="Hostel",
                priority="Low",
                status="Pending",
                user_id=student.id
            )
            c2 = Complaint(
                title="Library WiFi is consistently slow",
                description="For the past three days, the WiFi on the second floor of the main library drops repeatedly.",
                category="IT & Infrastructure",
                priority="Medium",
                status="In Progress",
                user_id=student.id,
                resolution_notes="IT team is looking into the router logs."
            )
            c3 = Complaint(
                title="Fire alarm triggered randomly",
                description="The fire alarm in the science block went off today without any cause. Please look into it.",
                category="Infrastructure",
                priority="High",
                status="Pending",
                user_id=student.id
            )
            db.session.add_all([c1, c2, c3])
            db.session.commit()
            print("Added demo complaints.")

if __name__ == '__main__':
    seed_database()
