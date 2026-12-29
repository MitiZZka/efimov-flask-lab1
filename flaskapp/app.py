import os
import hashlib
import re
from datetime import date
import io
import base64
import random
import uuid
import glob
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from flask import Flask, render_template, request, session, redirect, url_for, make_response
from flask_wtf import FlaskForm
from wtforms import FloatField, SubmitField, StringField, IntegerField, HiddenField
from wtforms.validators import DataRequired, NumberRange, ValidationError
from flask_wtf.file import FileField, FileAllowed, FileRequired
from flask_bootstrap import Bootstrap

VERIFY_TOKEN = 'TUSUR-EFIMOV-20261215-4469FA1E'

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'super-secret-key')

bootstrap = Bootstrap(app)

def normalize_html(html: str) -> str:
    #Приводит HTML к каноническому виду для хэширования.
    lines = [line.strip() for line in html.split('\n')]
    lines = [line for line in lines if line]
    lines = [re.sub(r'\s+', ' ', line) for line in lines]
    return '\n'.join(lines)

# Очистка папки static
def cleanup_static_files():
    static_dir = os.path.join(app.root_path, 'static')
    os.makedirs(static_dir, exist_ok=True)

    patterns = ['orig_*.png', 'noisy_*.png', 'hist_orig_*.png', 'hist_noisy_*.png']
    for pattern in patterns:
        file_paths = glob.glob(os.path.join(static_dir, pattern))
        for file_path in file_paths:
            try:
                os.remove(file_path)
            except Exception as e:
                print(f"Не удалось удалить файл {file_path}: {e}")

class NoiseForm(FlaskForm):
    image = FileField('Загрузите изображение', validators=[
        FileRequired(),
        FileAllowed(['jpg', 'png', 'jpeg'], 'Только картинки!')
    ])
    noise_level = FloatField('Уровень шума (0-100)', default=20.0, validators=[
        DataRequired(),
        NumberRange(min=0, max=100, message="Введите число от 0 до 100")
    ])
    captcha_question = StringField('Проверка на робота', render_kw={'readonly': True})
    captcha_answer = IntegerField('Введите ответ (только число):', validators=[DataRequired(message="Введите ответ на пример")])
    captcha_correct = HiddenField()
    submit = SubmitField('Добавить шум')

    def validate_captcha_answer(self, field):
        if str(field.data) != self.captcha_correct.data:
            raise ValidationError('Неверный ответ на проверку на робота!')

def generate_new_captcha(form):
    # Код капчи
    num1 = random.randint(1, 20)
    num2 = random.randint(1, 20)
    operation = random.choice(['+', '-'])
    
    if operation == '+':
        answer = num1 + num2
    else:
        if num1 < num2:
            num1, num2 = num2, num1
        answer = num1 - num2

    form.captcha_question.data = f"Сколько будет {num1} {operation} {num2}?"
    form.captcha_correct.data = str(answer)

def add_noise(image, level):
    # Код шума
    img_array = np.array(image)
    noise = np.random.uniform(-level, level, img_array.shape)
    noisy_img = img_array + noise
    noisy_img = np.clip(noisy_img, 0, 255).astype(np.uint8)
    return Image.fromarray(noisy_img)

def save_histogram(image, filename):
    # Код гистограммы
    img_array = np.array(image)
    fig, ax = plt.subplots(figsize=(6, 4))
    if len(img_array.shape) == 3:
        colors = ('r', 'g', 'b')
        for i, color in enumerate(colors):
            ax.hist(img_array[:, :, i].ravel(), bins=256, color=color, alpha=0.5, label=color.upper())
        ax.set_xlim([0, 256])
        ax.legend()
    else:
        ax.hist(img_array.ravel(), bins=256, color='black', alpha=0.7)
        ax.set_xlim([0, 256])
    ax.set_title('Распределение цветов')
    ax.set_xlabel('Интенсивность')
    ax.set_ylabel('Пиксели')
    fig.savefig(os.path.join(app.root_path, 'static', filename), format='png')
    plt.close(fig)

@app.route("/", methods=['GET', 'POST'])
def index():
    form = NoiseForm()
    
    if request.method == 'POST':
        if form.validate_on_submit():
            # Очистка перед сохранением новых файлов
            cleanup_static_files()
            
            file = form.image.data
            noise_lvl = form.noise_level.data
            original_img = Image.open(file).convert('RGB')
            noisy_img = add_noise(original_img, noise_lvl)
            
            uid = uuid.uuid4().hex
            
            orig_name = f'orig_{uid}.png'
            noisy_name = f'noisy_{uid}.png'
            hist_orig_name = f'hist_orig_{uid}.png'
            hist_noisy_name = f'hist_noisy_{uid}.png'
            
            original_img.save(os.path.join(app.root_path, 'static', orig_name))
            noisy_img.save(os.path.join(app.root_path, 'static', noisy_name))
            
            save_histogram(original_img, hist_orig_name)
            save_histogram(noisy_img, hist_noisy_name)
            
            session['result'] = {
                'original': orig_name,
                'noisy': noisy_name,
                'orig_hist': hist_orig_name,
                'noisy_hist': hist_noisy_name,
                'noise_lvl': noise_lvl
            }
            
            return redirect(url_for('index'))
        else:
            generate_new_captcha(form)
            return render_template('index.html', form=form, result={})

    generate_new_captcha(form)
    result = session.pop('result', {})
    
    return render_template('index.html', form=form, result=result)

@app.route('/verify')
def verify():
    today = date.today().isoformat()

    html = f"""<!doctype html>
<html>
<head>
    <meta charset="utf-8">
    <title>Verification</title>
</head>
<body>
    <h1>Verification</h1>
    <p>Token: {VERIFY_TOKEN}</p>
    <p>Date: {today}</p>
</body>
</html>"""

    normalized = normalize_html(html)
    body_hash = hashlib.sha256(normalized.encode('utf-8')).hexdigest()

    response = make_response(html)
    response.headers['X-Verify-Hash'] = body_hash
    return response

if __name__ == "__main__":
    # Очистка папки при запуске сервера
    cleanup_static_files()
    app.run(host='127.0.0.1', port=5000, debug=True)