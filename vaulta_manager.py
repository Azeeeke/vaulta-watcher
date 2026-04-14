import requests
import time
import json
import os

# ===== НАСТРОЙКИ TELEGRAM (ЗАМЕНИТЕ НА СВОИ!) =====
TELEGRAM_BOT_TOKEN = "8310961937:AAHmpHZ2WCJG5lAfRjiSSgyXiH4DmyoJ0Vk"  # ← вставьте сюда токен
TELEGRAM_CHAT_ID = "503713459"       # ← вставьте сюда Chat ID
# =================================================

# Файл для хранения списка аккаунтов
ACCOUNTS_FILE = "vaulta_accounts.json"
API_URL = "https://vaulta.greymass.com/v1/history/get_actions"

def load_accounts():
    """Загружает список аккаунтов из файла"""
    if os.path.exists(ACCOUNTS_FILE):
        with open(ACCOUNTS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def save_accounts(accounts):
    """Сохраняет список аккаунтов в файл"""
    with open(ACCOUNTS_FILE, 'w', encoding='utf-8') as f:
        json.dump(accounts, f, indent=2, ensure_ascii=False)

def send_telegram(message, account_name=None):
    """Отправляет сообщение в Telegram"""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    header = f"📡 [{account_name}] " if account_name else ""
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": header + message,
        "parse_mode": "HTML"
    }
    try:
        requests.post(url, json=payload, timeout=10)
        print("   ✅ Уведомление отправлено в Telegram")
        return True
    except Exception as e:
        print(f"   ❌ Ошибка Telegram: {e}")
        return False

def get_last_action(account_name):
    """Получает последнюю транзакцию аккаунта"""
    payload = {
        "account_name": account_name,
        "pos": -1,
        "offset": -1
    }
    try:
        response = requests.post(API_URL, json=payload, timeout=15)
        if response.status_code == 200:
            return response.json().get("actions", [])
        return []
    except Exception as e:
        print(f"   ⚠️ Ошибка проверки {account_name}: {e}")
        return []

def format_transaction(action, account_name):
    """Форматирует транзакцию в читаемое сообщение"""
    try:
        trace = action.get("action_trace", {})
        act = trace.get("act", {})
        tx_id = trace.get("trx_id", "Неизвестно")[:16] + "..."
        
        data = act.get("data", {})
        from_account = data.get("from", "Неизвестно")
        to_account = data.get("to", "Неизвестно")
        quantity = data.get("quantity", "Не указано")
        memo = data.get("memo", "")  # ← ДОБАВЛЕНО: извлекаем memo
        
        # Формируем сообщение
        message = f"""🔔 <b>НОВАЯ ТРАНЗАКЦИЯ!</b>

📋 ID: {tx_id}
📤 Отправитель: {from_account}
📥 Получатель: {to_account}
💰 Сумма: {quantity}"""
        
        # Добавляем memo, если он не пустой
        if memo and memo.strip():
            message += f"\n📝 Memo/Tag: <code>{memo}</code>"
        
        # Добавляем время
        message += f"\n⏰ Время: {trace.get('block_time', 'Неизвестно')}"
        
        return message
    except Exception as e:
        return f"🔔 <b>НОВАЯ ТРАНЗАКЦИЯ!</b>\n\nАккаунт: {account_name}\nОшибка парсинга: {e}"

def watch_account(account_name):
    """Следит за одним аккаунтом"""
    print(f"\n👀 Начинаю слежку за аккаунтом: {account_name}")
    print("⏹️  Для остановки нажмите Ctrl+C\n")
    
    send_telegram(f"✅ Начата слежка за аккаунтом: {account_name}", account_name)
    
    last_tx_id = None
    check_count = 0
    
    try:
        while True:
            actions = get_last_action(account_name)
            
            if actions:
                latest_action = actions[0]
                current_tx_id = latest_action.get("action_trace", {}).get("trx_id")
                
                if current_tx_id and current_tx_id != last_tx_id:
                    last_tx_id = current_tx_id
                    message = format_transaction(latest_action, account_name)
                    send_telegram(message, account_name)
                    print(f"   🔔 [{account_name}] Новая транзакция!")
            
            check_count += 1
            if check_count % 30 == 0:  # Каждые 5 минут (30 раз по 10 сек)
                print(f"🟢 [{account_name}] Активен...")
            
            time.sleep(10)  # Проверка каждые 10 секунд
    except KeyboardInterrupt:
        print(f"\n\n⏹️ Слежка за {account_name} остановлена!")

def add_account():
    """Добавляет новый аккаунт"""
    accounts = load_accounts()
    
    print("\n" + "="*50)
    print("➕ ДОБАВЛЕНИЕ АККАУНТА")
    print("="*50)
    
    name = input("Введите 12-буквенное имя аккаунта: ").strip().lower()
    
    # Проверка длины
    if len(name) != 12 or not name.isalnum():
        print("❌ Ошибка: имя должно состоять ровно из 12 букв или цифр!")
        return
    
    # Проверка на дубликат
    if name in accounts:
        print(f"❌ Аккаунт {name} уже есть в списке!")
        return
    
    # Проверяем, существует ли аккаунт в сети
    print(f"🔍 Проверяю аккаунт {name}...")
    actions = get_last_action(name)
    if not actions:
        print(f"⚠️ Предупреждение: Аккаунт {name} не найден в сети или неактивен")
        confirm = input("Всё равно добавить? (да/нет): ").lower()
        if confirm != 'да':
            print("❌ Добавление отменено")
            return
    
    accounts.append(name)
    save_accounts(accounts)
    print(f"✅ Аккаунт {name} успешно добавлен!")
    print(f"📋 Всего аккаунтов в списке: {len(accounts)}")

def remove_account():
    """Удаляет аккаунт из списка"""
    accounts = load_accounts()
    
    if not accounts:
        print("\n❌ Список аккаунтов пуст! Нечего удалять.")
        return
    
    print("\n" + "="*50)
    print("➖ УДАЛЕНИЕ АККАУНТА")
    print("="*50)
    
    print("\n📋 Текущие аккаунты:")
    for i, acc in enumerate(accounts, 1):
        print(f"   {i}. {acc}")
    
    print("\n0. Отмена")
    
    try:
        choice = int(input("\nВыберите номер аккаунта для удаления: "))
        if choice == 0:
            print("❌ Отменено")
            return
        if 1 <= choice <= len(accounts):
            removed = accounts.pop(choice - 1)
            save_accounts(accounts)
            print(f"✅ Аккаунт {removed} удален из списка!")
        else:
            print("❌ Неверный номер!")
    except ValueError:
        print("❌ Введите число!")

def list_accounts():
    """Показывает список всех аккаунтов"""
    accounts = load_accounts()
    
    print("\n" + "="*50)
    print("📋 СПИСОК АККАУНТОВ")
    print("="*50)
    
    if not accounts:
        print("\n   Список пуст. Добавьте аккаунты через пункт меню 1.")
    else:
        print(f"\n   Всего аккаунтов: {len(accounts)}\n")
        for i, acc in enumerate(accounts, 1):
            print(f"   {i}. {acc}")
    
    print("\n" + "="*50)

def show_menu():
    """Показывает главное меню"""
    print("\n" + "="*50)
    print("🛡️ VAULTA WATCHER - МОНИТОРИНГ ТРАНЗАКЦИЙ")
    print("="*50)
    print("""
📋 ГЛАВНОЕ МЕНЮ:
    
    1. ➕ Добавить аккаунт
    2. ➖ Удалить аккаунт  
    3. 📋 Список аккаунтов
    4. 🎯 Запустить слежку за аккаунтом
    5. 🚪 Выход
    """)
    print("="*50)

def main():
    """Главная функция программы"""
    print("\n🔥 VAULTA WATCHER v2.0")
    print("Программа для отслеживания транзакций аккаунтов Vaulta\n")
    
    # Проверяем настройки Telegram
    if TELEGRAM_BOT_TOKEN == "ВАШ_ТОКЕН_БОТА" or TELEGRAM_CHAT_ID == "ВАШ_CHAT_ID":
        print("⚠️ ВНИМАНИЕ: Не настроены Telegram уведомления!")
        print("Откройте файл и вставьте свои TOKEN и CHAT_ID в строки 6-7\n")
        input("Нажмите Enter чтобы продолжить...")
    
    while True:
        show_menu()
        choice = input("👉 Ваш выбор: ")
        
        if choice == '1':
            add_account()
        elif choice == '2':
            remove_account()
        elif choice == '3':
            list_accounts()
        elif choice == '4':
            accounts = load_accounts()
            if not accounts:
                print("\n❌ Нет добавленных аккаунтов! Сначала добавьте аккаунт (пункт 1).")
            else:
                print("\n" + "="*50)
                print("🎯 ВЫБОР АККАУНТА ДЛЯ СЛЕЖКИ")
                print("="*50)
                print("\n📋 Доступные аккаунты:")
                for i, acc in enumerate(accounts, 1):
                    print(f"   {i}. {acc}")
                print("\n0. Назад в меню")
                
                try:
                    choice2 = int(input("\nВыберите номер аккаунта: "))
                    if choice2 == 0:
                        pass
                    elif 1 <= choice2 <= len(accounts):
                        watch_account(accounts[choice2 - 1])
                    else:
                        print("❌ Неверный номер!")
                except ValueError:
                    print("❌ Введите число!")
        elif choice == '5':
            print("\n👋 До свидания!")
            break
        else:
            print("\n❌ Неверный выбор! Введите число от 1 до 5.")
        
        if choice != '4':  # После слежки не ждем Enter, так как там уже есть пауза
            input("\n⏎ Нажмите Enter, чтобы продолжить...")

if __name__ == "__main__":
    main()