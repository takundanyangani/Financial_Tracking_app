from app import create_app, db
from app.models.user import User
from app.models.business import BusinessRecord
from app.models.personal import PersonalRecord
from app.models.goal import Goal

app = create_app('development')

with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=True)
