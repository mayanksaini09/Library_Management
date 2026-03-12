from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
from models import db, Book, Member, Transaction

app = Flask(__name__)

# 1. Configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///library_erp.db'
app.config['SECRET_KEY'] = 'library_secret_key_123'
db = SQLAlchemy(app)

# 2. Database Models (Based on Master List Sheets)
class Book(db.Model):
    serial_no = db.Column(db.String(20), primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    author = db.Column(db.String(100))
    category = db.Column(db.String(50))
    status = db.Column(db.String(20), default='Available') # Available / Issued

class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    book_sn = db.Column(db.String(20), db.ForeignKey('book.serial_no'))
    member_id = db.Column(db.String(20))
    issue_date = db.Column(db.Date, default=datetime.utcnow)
    due_date = db.Column(db.Date)
    return_date = db.Column(db.Date, nullable=True)
    fine_amount = db.Column(db.Float, default=0.0)

# 3. Routes & Logic

# LOGIN PAGE
@app.route('/')
def login():
    return render_template('login.html')

@app.route('/login_action', methods=['POST'])
def login_action():
    user_id = request.form.get('user_id')
    password = request.form.get('password')
    
    # Simple Logic: Admin ID starts with 'adm', User starts with 'user'
    if user_id == 'admin' and password == 'admin':
        session['role'] = 'Admin'
        return redirect(url_for('admin_home'))
    elif user_id == 'user' and password == 'user':
        session['role'] = 'User'
        return redirect(url_for('user_home'))
    else:
        flash("Invalid Credentials")
        return redirect(url_for('login'))

# HOME PAGES (Based on Admin/User Home Page Sheets)
@app.route('/admin_home')
def admin_home():
    return render_template('admin_home.html')

@app.route('/user_home')
def user_home():
    return render_template('user_home.html')

# TRANSACTION: ISSUE BOOK (Instruction: Auto-populate 15 days ahead)
@app.route('/issue_book/<serial_no>', methods=['POST'])
def issue_book(serial_no):
    member_id = request.form.get('member_id')
    
    issue_dt = datetime.now().date()
    # Excel Instruction: Return date automatically 15 days ahead
    due_dt = issue_dt + timedelta(days=15)
    
    new_txn = Transaction(book_sn=serial_no, member_id=member_id, due_date=due_dt)
    
    book = Book.query.get(serial_no)
    book.status = 'Issued'
    
    db.session.add(new_txn)
    db.session.commit()
    return render_template('confirmation.html', message="Book Issued Successfully")

# TRANSACTION: RETURN BOOK & FINE (Instruction: Check Fine Paid checkbox)
@app.route('/return_book', methods=['POST'])
def return_book():
    sn = request.form.get('serial_no')
    fine_paid = request.form.get('fine_paid') # Checkbox
    
    txn = Transaction.query.filter_by(book_sn=sn, return_date=None).first()
    today = datetime.now().date()
    
    # Logic: If today is past due_date, calculate fine
    fine = 0.0
    if today > txn.due_date:
        days_overdue = (today - txn.due_date).days
        fine = days_overdue * 10.0 # Example: 10 units per day
    
    # Excel Instruction: Must check "Fine Paid" if fine exists
    if fine > 0 and not fine_paid:
        flash(f"Error: Pending Fine of {fine}. Please check 'Fine Paid'.")
        return redirect(url_for('pay_fine_page', sn=sn))

    txn.return_date = today
    txn.fine_amount = fine
    book = Book.query.get(sn)
    book.status = 'Available'
    
    db.session.commit()
    return redirect(url_for('confirmation'))

# LOGOUT
@app.route('/logout')
def logout():
    session.clear()
    return render_template('logout.html')

if __name__ == '__main__':
    with app.app_context():
        db.create_all() # Creates the database file automatically
    app.run(debug=True)

@app.route('/add_book_action', methods=['POST'])
def add_book_action():
    # Extract data from form
    new_book = Book(
        serial_no=request.form.get('serial_no'),
        name=request.form.get('name'),
        author=request.form.get('author'),
        procurement_date=datetime.strptime(request.form.get('procurement_date'), '%Y-%m-%d').date()
    )
    db.session.add(new_book)
    db.session.commit()
    return redirect(url_for('admin_home'))

@app.route('/add_member_action', methods=['POST'])
def add_member_action():
    # Logic for calculating End Date based on Radio selection
    months = int(request.form.get('duration'))
    start_dt = datetime.now().date()
    end_dt = start_dt + timedelta(days=months*30)
    
    # Generate a simple Member ID (e.g., M-101)
    new_id = f"M-{datetime.now().strftime('%S%M')}"
    
    new_member = Member(
        member_id=new_id,
        name=f"{request.form.get('fname')} {request.form.get('lname')}",
        start_date=start_dt,
        end_date=end_dt
    )
    db.session.add(new_member)
    db.session.commit()
    return render_template('confirmation.html', message=f"Member Created! ID: {new_id}")    
# Route to display the Master List
@app.route('/master_list')
def master_list():
    all_books = Book.query.all()
    return render_template('master_list.html', books=all_books)

# Route to process Membership Updates
@app.route('/update_member_action', methods=['POST'])
def update_member_action():
    mid = request.form.get('member_id')
    ext_months = int(request.form.get('extension'))
    new_status = request.form.get('status')
    
    member = Member.query.get(mid)
    if member:
        # Extend the end date
        member.end_date = member.end_date + timedelta(days=ext_months*30)
        member.status = 'Inactive' if new_status == 'Remove' else 'Active'
        db.session.commit()
        return redirect(url_for('admin_home'))
    else:
        return "Member Not Found", 404    