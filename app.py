import os
from datetime import datetime, timedelta, date
from dateutil.relativedelta import relativedelta
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Chore
from forms import RegistrationForm, LoginForm, ChoreForm

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///chores.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Create tables on first request
with app.app_context():
    db.create_all()

def now():
    return datetime.utcnow()

def get_week_bounds():
    today = date.today()
    monday = today - timedelta(days=today.weekday())
    monday_dt = datetime.combine(monday, datetime.min.time())
    return monday_dt

@app.context_processor
def inject_globals():
    return {'now': now}

@app.route('/')
@login_required
def index():
    chores = Chore.query.order_by(Chore.due_date.asc()).all()
    users = User.query.all()
    # Scoreboard: count completions this week per user
    week_start = get_week_bounds()
    scoreboard_data = db.session.query(User.username, db.func.count(Chore.id)).join(Chore, Chore.assignee).filter(
        Chore.completed == True,
        Chore.completed_date >= week_start
    ).group_by(User.username).all()
    scoreboard = [(u, c) for u, c in scoreboard_data]
    all_users = [(user.username, 0) for user in users if user.username not in [s[0] for s in scoreboard]]
    scoreboard += all_users
    return render_template('index.html', chores=chores, users=users, form=ChoreForm(), scoreboard=scoreboard)

@app.route('/add', methods=['POST'])
@login_required
def add_chore():
    form = ChoreForm()
    if form.validate_on_submit():
        due = datetime.combine(form.due_date.data, datetime.min.time())
        chore = Chore(
            title=form.title.data,
            due_date=due,
            assigned_to=form.assigned_to.data,
            recurrence=form.recurrence.data
        )
        db.session.add(chore)
        db.session.commit()
        flash('Chore added!', 'success')
    else:
        flash('Error adding chore. Check inputs.', 'danger')
    return redirect(url_for('index'))

@app.route('/edit/<int:chore_id>', methods=['POST'])
@login_required
def edit_chore(chore_id):
    chore = Chore.query.get_or_404(chore_id)
    title = request.form.get('title')
    due_str = request.form.get('due_date')
    assigned_to = request.form.get('assigned_to', type=int)
    recurrence = request.form.get('recurrence', 'none')
    if title and due_str:
        due = datetime.strptime(due_str, '%Y-%m-%d')
        chore.title = title
        chore.due_date = due
        chore.assigned_to = assigned_to
        chore.recurrence = recurrence
        db.session.commit()
        flash('Chore updated!', 'success')
    else:
        flash('Invalid input.', 'danger')
    return redirect(url_for('index'))

@app.route('/complete/<int:chore_id>', methods=['POST'])
@login_required
def complete_chore(chore_id):
    chore = Chore.query.get_or_404(chore_id)
    if not chore.completed:
        chore.completed = True
        chore.completed_date = now()
        db.session.commit()
        # If recurring, create next instance
        if chore.recurrence != 'none':
            next_due = None
            if chore.recurrence == 'daily':
                next_due = chore.due_date + timedelta(days=1)
            elif chore.recurrence == 'weekly':
                next_due = chore.due_date + timedelta(weeks=1)
            elif chore.recurrence == 'monthly':
                next_due = chore.due_date + relativedelta(months=1)
            if next_due:
                new_chore = Chore(
                    title=chore.title,
                    due_date=next_due,
                    assigned_to=chore.assigned_to,
                    recurrence=chore.recurrence
                )
                db.session.add(new_chore)
                db.session.commit()
        flash('Chore marked complete!', 'success')
    else:
        flash('Chore already completed.', 'info')
    return redirect(url_for('index'))

@app.route('/delete/<int:chore_id>', methods=['POST'])
@login_required
def delete_chore(chore_id):
    chore = Chore.query.get_or_404(chore_id)
    db.session.delete(chore)
    db.session.commit()
    flash('Chore deleted.', 'info')
    return redirect(url_for('index'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            next_page = request.args.get('next')
            return redirect(next_page or url_for('index'))
        else:
            flash('Invalid username or password.', 'danger')
    return render_template('login.html', form=form)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = RegistrationForm()
    if form.validate_on_submit():
        existing = User.query.filter_by(username=form.username.data).first()
        if existing:
            flash('Username already taken.', 'danger')
            return render_template('login.html', form=form)  # reuse login template? Better separate
        hashed_pw = generate_password_hash(form.password.data)
        user = User(username=form.username.data, password=hashed_pw)
        db.session.add(user)
        db.session.commit()
        flash('Account created! You can now log in.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)
# good enough
# fix later
# hmm
