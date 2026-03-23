import os
import re
import time
import logging
import requests
import telebot

# --- НАСТРОЙКИ ---
TOKEN = os.environ.get('BOT_TOKEN')
GROUP_ID = -1001234567890  # замените на ID вашей группы

# Настройки Airtable
AIRTABLE_API_KEY = os.environ.get('AIRTABLE_API_KEY')
AIRTABLE_BASE_ID = os.environ.get('AIRTABLE_BASE_ID')
AIRTABLE_TABLE_NAME = "Subscribers"  # или ID таблицы tbl...

# Текст полезных материалов
RESOURCES_TEXT = """
📚 *Полезные ресурсы сообщества:*

1. [Полезная статья](https://example.com)
2. [Видеоурок](https://example.com)
3. [Чат участников](https://t.me/your_chat)

Спасибо, что вы с нами!
"""

# --- ЛОГИРОВАНИЕ ---
logging.basicConfig(level=logging.INFO)

# --- ИНИЦИАЛИЗАЦИЯ БОТА ---
bot = telebot.TeleBot(TOKEN)

# --- ФУНКЦИЯ ЗАПИСИ В AIRTABLE ---
def save_to_airtable(user_id, username, name, email):
    if not AIRTABLE_API_KEY or not AIRTABLE_BASE_ID:
        logging.warning("Airtable not configured")
        return False
    url = f"https://api.airtable.com/v0/{AIRTABLE_BASE_ID}/{AIRTABLE_TABLE_NAME}"
    headers = {
        "Authorization": f"Bearer {AIRTABLE_API_KEY}",
        "Content-Type": "application/json"
    }
    data = {
        "records": [{
            "fields": {
                "User ID": str(user_id),
                "Username": username or "",
                "Name": name,
                "Email": email,
                "Date": time.strftime("%Y-%m-%d %H:%M:%S")
            }
        }]
    }
    try:
        response = requests.post(url, headers=headers, json=data)
        if response.status_code == 200:
            logging.info(f"Saved {email} to Airtable")
            return True
        else:
            logging.error(f"Airtable error: {response.text}")
            return False
    except Exception as e:
        logging.error(f"Failed to save to Airtable: {e}")
        return False

# Временное хранилище данных
user_data = {}

# --- ПРИВЕТСТВИЕ НОВЫХ УЧАСТНИКОВ ---
@bot.message_handler(content_types=['new_chat_members'])
def welcome_new_member(message):
    if GROUP_ID and message.chat.id != GROUP_ID:
        return
    for new_member in message.new_chat_members:
        if new_member.id == bot.get_me().id:
            continue
        welcome_text = f"👋 Привет, {new_member.first_name}!\n\nЧтобы получить доступ к полезным материалам, напиши мне в личку команду /start"
        bot.send_message(message.chat.id, welcome_text)

# --- ОБРАБОТКА /start ---
@bot.message_handler(commands=['start'])
def start(message):
    if message.chat.type != 'private':
        return
    chat_id = message.chat.id
    user_data[chat_id] = {}
    bot.send_message(chat_id, "Привет! Как вас зовут?")
    bot.register_next_step_handler(message, get_name)

def get_name(message):
    chat_id = message.chat.id
    name = message.text.strip()
    if not name:
        bot.send_message(chat_id, "Имя не может быть пустым. Введите имя:")
        bot.register_next_step_handler(message, get_name)
        return
    user_data[chat_id]['name'] = name
    bot.send_message(chat_id, "Введите ваш email:")
    bot.register_next_step_handler(message, get_email)

def get_email(message):
    chat_id = message.chat.id
    email = message.text.strip()
    if not re.match(r'^[^@]+@[^@]+\.[^@]+$', email):
        bot.send_message(chat_id, "❌ Неверный формат email. Попробуйте ещё раз (например, name@domain.com):")
        bot.register_next_step_handler(message, get_email)
        return
    user_data[chat_id]['email'] = email

    # Сохраняем в Airtable
    save_to_airtable(
        chat_id,
        message.from_user.username,
        user_data[chat_id]['name'],
        email
    )

    # Отправляем материалы
    bot.send_message(chat_id, RESOURCES_TEXT, parse_mode='Markdown', disable_web_page_preview=True)

    # Очищаем
    del user_data[chat_id]

# --- ЗАПУСК ---
if __name__ == '__main__':
    logging.info("Bot started")
    bot.polling(none_stop=True)