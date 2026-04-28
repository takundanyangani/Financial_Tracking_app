from app import db
from datetime import datetime, date


class PersonalRecord(db.Model):
    __tablename__ = 'personal_records'

    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    record_type = db.Column(db.String(20), nullable=False)   # 'income' | 'expense'
    category    = db.Column(db.String(100), nullable=False)
    amount      = db.Column(db.Float, nullable=False)
    description = db.Column(db.String(300), default='')
    date        = db.Column(db.Date, nullable=False, default=date.today)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<PersonalRecord {self.record_type} {self.amount}>'
