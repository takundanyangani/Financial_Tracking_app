from app import db, login_manager
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app.utils import utcnow


class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id            = db.Column(db.Integer, primary_key=True)
    username      = db.Column(db.String(80),  unique=True, nullable=False)
    email         = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)

    # Mode: what the user tracks
    mode     = db.Column(db.String(20), default='both')       # 'business' | 'personal' | 'both'
    currency = db.Column(db.String(10), default='USD')        # 'USD' | 'ZWG' | 'ZAR'

    # Theme preference
    # 'dark' = always dark, 'light' = always light, 'system' = follow OS setting
    theme = db.Column(db.String(10), default='system')

    # Location and identity — used for news personalisation
    nationality    = db.Column(db.String(80),  default='Zimbabwe')
    location       = db.Column(db.String(120), default='')    # e.g. "Harare" or "Gweru, Midlands"
    # Country code for NewsAPI (e.g. 'zw', 'za', 'us')
    country_code   = db.Column(db.String(5),   default='zw')
    # Business niche — used to fetch industry-specific news
    business_niche = db.Column(db.String(120), default='')    # e.g. "agriculture", "retail", "tech"

    created_at = db.Column(db.DateTime, default=utcnow)

    # Relationships
    business_records = db.relationship('BusinessRecord', backref='user', lazy=True, cascade='all, delete-orphan')
    personal_records = db.relationship('PersonalRecord', backref='user', lazy=True, cascade='all, delete-orphan')
    goals            = db.relationship('Goal',           backref='user', lazy=True, cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.username}>'


@login_manager.user_loader
def load_user(user_id):
    try:
        return db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None
