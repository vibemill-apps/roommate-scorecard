from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, DateField, SelectField, SubmitField
from wtforms.validators import DataRequired, Length, EqualTo
from models import User

class RegistrationForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=2, max=80)])
    password = PasswordField('Password', validators=[DataRequired()])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Sign Up')

class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class ChoreForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired(), Length(max=200)])
    due_date = DateField('Due Date', validators=[DataRequired()])
    assigned_to = SelectField('Assign to', coerce=int, validators=[DataRequired()])
    recurrence = SelectField('Repeat', choices=[
        ('none', 'No repeat'),
        ('daily', 'Daily'),
        ('weekly', 'Weekly'),
        ('monthly', 'Monthly')
    ], default='none')
    submit = SubmitField('Add Chore')
