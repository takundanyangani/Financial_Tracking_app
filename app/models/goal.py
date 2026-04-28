from app import db
from datetime import datetime


class Goal(db.Model):
    __tablename__ = 'goals'

    id             = db.Column(db.Integer, primary_key=True)
    user_id        = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    title          = db.Column(db.String(200), nullable=False)
    # 'savings' | 'revenue' | 'expense_limit' | 'profit'
    category       = db.Column(db.String(50),  nullable=False, default='savings')
    target_amount  = db.Column(db.Float,       nullable=False)
    # current_amount is computed dynamically from records, but can also be manually updated
    current_amount = db.Column(db.Float,       default=0.0)
    deadline       = db.Column(db.Date,        nullable=True)
    # 'active' | 'achieved' | 'failed'
    status         = db.Column(db.String(20),  default='active')
    notes          = db.Column(db.String(500), default='')
    created_at     = db.Column(db.DateTime,    default=datetime.utcnow)

    @property
    def progress_pct(self):
        """Returns 0–100 integer representing how far toward the goal."""
        if self.target_amount <= 0:
            return 0
        pct = (self.current_amount / self.target_amount) * 100
        return min(int(pct), 100)

    @property
    def is_overdue(self):
        if self.deadline is None:
            return False
        return datetime.utcnow().date() > self.deadline and self.status == 'active'

    def __repr__(self):
        return f'<Goal {self.title} — {self.progress_pct}%>'
