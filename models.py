from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

# Initialize the database object
db = SQLAlchemy()

class Book(db.Model):
    """Corresponds to the 'Master List of Books' sheet"""
    __tablename__ = 'books'
    
    # Primary Key: Unique ID for each book (Serial No in your Excel)
    serial_no = db.Column(db.String(20), primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    author = db.Column(db.String(100))
    category = db.Column(db.String(50)) # Science, Economics, etc.
    status = db.Column(db.String(20), default='Available') # Available or Issued
    cost = db.Column(db.Float)
    procurement_date = db.Column(db.Date)

class Member(db.Model):
    """Corresponds to the 'Master List of Memberships' sheet"""
    __tablename__ = 'members'
    
    # Primary Key: Membership Id
    member_id = db.Column(db.String(20), primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    contact = db.Column(db.String(15))
    aadhar_no = db.Column(db.String(12))
    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)
    status = db.Column(db.String(10), default='Active') # Active or Inactive
    fine_balance = db.Column(db.Float, default=0.0)

class Transaction(db.Model):
    """Corresponds to 'Active Issues' and 'Return Book' logic"""
    __tablename__ = 'transactions'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Foreign Keys link this table to the Books and Members tables
    book_sn = db.Column(db.String(20), db.ForeignKey('books.serial_no'), nullable=False)
    member_id = db.Column(db.String(20), db.ForeignKey('members.member_id'), nullable=False)
    
    issue_date = db.Column(db.Date, default=datetime.utcnow)
    due_date = db.Column(db.Date, nullable=False) # Auto-calculated as +15 days in app.py
    return_date = db.Column(db.Date, nullable=True) # Filled when book is returned
    fine_charged = db.Column(db.Float, default=0.0)
    remarks = db.Column(db.Text)