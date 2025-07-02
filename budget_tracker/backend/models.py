# budget_tracker/backend/models.py
from . import db # Import db from backend/__init__.py
from datetime import datetime

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    # Add password hashing in a real application
    # password_hash = db.Column(db.String(128))
    budgets = db.relationship('Budget', backref='user', lazy=True)
    transactions = db.relationship('Transaction', backref='user', lazy=True)

    def __repr__(self):
        return f'<User {self.username}>'

class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    # User-specific categories could be implemented by adding a user_id ForeignKey
    # user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    transactions = db.relationship('Transaction', backref='category', lazy=True)
    budget_items = db.relationship('BudgetItem', backref='category', lazy=True)


    def __repr__(self):
        return f'<Category {self.name}>'

class Budget(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    start_date = db.Column(db.Date, nullable=False, default=datetime.utcnow)
    end_date = db.Column(db.Date, nullable=False)
    items = db.relationship('BudgetItem', backref='budget', lazy=True, cascade="all, delete-orphan")

    def __repr__(self):
        return f'<Budget {self.name} for User {self.user_id}>'

class BudgetItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    budget_id = db.Column(db.Integer, db.ForeignKey('budget.id'), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=False)
    allocated_amount = db.Column(db.Float, nullable=False, default=0.0)

    def __repr__(self):
        return f'<BudgetItem Category {self.category_id} - Amount {self.allocated_amount}>'

class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    description = db.Column(db.String(200), nullable=True)
    # type: 'expense' or 'income' - can be added later if needed
    # transaction_type = db.Column(db.String(50), nullable=False, default='expense')


    def __repr__(self):
        return f'<Transaction {self.description} - Amount {self.amount}>'
