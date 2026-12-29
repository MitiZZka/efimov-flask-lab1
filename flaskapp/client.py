import requests

try:
    # Стучимся на главную страницу нашего сайта
    r = requests.get('http://localhost:5000/')
    print("Status code:", r.status_code)
    
    if r.status_code == 200:
        print("Сервер работает отлично! (Server is working perfectly!)")
    else:
        print("Сервер вернул ошибку.")
        
except Exception as e:
    print("Не удалось подключиться к серверу. Ошибка:", e)