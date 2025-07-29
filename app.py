from flask import Flask, render_template, request, redirect, url_for, flash, abort
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField
from wtforms.validators import DataRequired, URL
import string, random, os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_secret_key_here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///shortener.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

class URLMap(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    original_url = db.Column(db.String(512), nullable=False)
    short_code = db.Column(db.String(8), unique=True, nullable=False)
    clicks = db.Column(db.Integer, default=0)

class URLForm(FlaskForm):
    original_url = StringField('Enter the long URL', validators=[DataRequired(), URL()])
    submit = SubmitField('Shorten')

def generate_short_code(length=6):
    chars = string.ascii_letters + string.digits
    while True:
        code = ''.join(random.choices(chars, k=length))
        if not URLMap.query.filter_by(short_code=code).first():
            return code

@app.route('/', methods=['GET', 'POST'])
def home():
    form = URLForm()
    short_url = None
    if form.validate_on_submit():
        original_url = form.original_url.data.strip()
        existing = URLMap.query.filter_by(original_url=original_url).first()
        if existing:
            short_url = url_for('redirect_short', code=existing.short_code, _external=True)
        else:
            code = generate_short_code()
            url_map = URLMap(original_url=original_url, short_code=code)
            db.session.add(url_map)
            db.session.commit()
            short_url = url_for('redirect_short', code=code, _external=True)
        flash('Short URL created!', 'success')
    return render_template('home.html', form=form, short_url=short_url)

@app.route('/<code>')
def redirect_short(code):
    url_map = URLMap.query.filter_by(short_code=code).first()
    if url_map:
        url_map.clicks += 1
        db.session.commit()
        return redirect(url_map.original_url)
    else:
        abort(404)

@app.route('/stats/<code>')
def stats(code):
    url_map = URLMap.query.filter_by(short_code=code).first_or_404()
    return render_template('stats.html', url_map=url_map)

if __name__ == '__main__':
    with app.app_context():
        if not os.path.exists('shortener.db'):
            db.create_all()
    app.run(debug=True)
