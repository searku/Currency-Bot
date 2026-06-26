import telebot  
import requests
from telebot import types
from config import TOKEN
from config import API_KEY

bot = telebot.TeleBot(TOKEN)

currencies = ['KZT', 'RUB', 'USD', 'EUR', 'CNY', 'JPY','GBP', 'CHF', 'AUD', 'CAD', 'TRY','KRW', 'INR', 'AED', 'UZS']

languages = {}

texts = {
    'ru': {
        'welcome': 'Привет! Я бот для конвертации валют.\n/help - помощь\n/rate - узнать курс валют',
        'help': 'Выберите валюту, затем валюту назначения и введите сумму.',
        'choose_target': 'Выберите валюту для конвертации:',
        'enter_amount': 'Введите сумму для конвертации из {} в {}:',
        'conversion_error': 'Ошибка: введите корректную сумму.',
        'rate_request': 'Введите две валюты через пробел.\nНапример:\nUSD KZT',
        'rate_error': 'Введите валюты в формате: USD KZT',
        'rate_not_found': 'Не удалось получить курс валют.'
    },
    'en': {
        'welcome': 'Hello! I am a currency converter bot.\n/help - help\n/rate - exchange rate',
        'help': 'Choose source currency, target currency and enter amount.',
        'choose_target': 'Choose target currency:',
        'enter_amount': 'Enter amount to convert from {} to {}:',
        'conversion_error': 'Error: enter a valid amount.',
        'rate_request': 'Enter two currencies separated by a space.\nExample:\nUSD KZT',
        'rate_error': 'Enter currencies in format: USD KZT',
        'rate_not_found': 'Failed to get exchange rate.'
    }
}


def get_lang(chat_id):
    return languages.get(chat_id, 'ru')


def create_currency_buttons():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)

    row = []
    for currency in currencies:
        row.append(types.KeyboardButton(currency))

        if len(row) == 3:
            markup.row(*row)
            row = []

    if row:
        markup.row(*row)

    return markup


def get_exchange_rate(base_currency, target_currency):
    url = f"https://v6.exchangerate-api.com/v6/{API_KEY}/latest/{base_currency}"

    try:
        response = requests.get(url)
        data = response.json()

        if data.get("result") == "success":
            return data["conversion_rates"].get(target_currency)

    except Exception:
        pass

    return None


@bot.message_handler(commands=['start'])
def start(message):
    lang = get_lang(message.chat.id)

    bot.send_message(
        message.chat.id,
        texts[lang]['welcome'],
        reply_markup=create_currency_buttons()
    )


@bot.message_handler(commands=['help'])
def help_command(message):
    lang = get_lang(message.chat.id)

    bot.send_message(
        message.chat.id,
        texts[lang]['help']
    )


@bot.message_handler(commands=['language'])
def choose_language(message):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row("Русский", "English")

    bot.send_message(
        message.chat.id,
        "Choose language / Выберите язык",
        reply_markup=markup
    )


@bot.message_handler(func=lambda m: m.text in ["Русский", "English"])
def set_language(message):

    if message.text == "Русский":
        languages[message.chat.id] = "ru"
    else:
        languages[message.chat.id] = "en"

    lang = get_lang(message.chat.id)

    bot.send_message(
        message.chat.id,
        texts[lang]['welcome'],
        reply_markup=create_currency_buttons()
    )


@bot.message_handler(commands=['rate'])
def rate_command(message):
    lang = get_lang(message.chat.id)

    msg = bot.send_message(
        message.chat.id,
        texts[lang]['rate_request']
    )

    bot.register_next_step_handler(msg, show_rate)


def show_rate(message):
    lang = get_lang(message.chat.id)

    try:
        base_currency, target_currency = message.text.upper().split()

        rate = get_exchange_rate(base_currency, target_currency)
        if rate:
            bot.send_message(
                message.chat.id,
                f"1 {base_currency} = {rate:.4f} {target_currency}"
            )
        else:
            bot.send_message(
                message.chat.id,
                texts[lang]['rate_not_found']
            )

    except Exception:
        bot.send_message(
            message.chat.id,
            texts[lang]['rate_error']
        )


@bot.message_handler(func=lambda m: m.text.upper() in currencies)
def handle_base_currency(message):
    base_currency = message.text.upper()

    lang = get_lang(message.chat.id)

    msg = bot.send_message(
        message.chat.id,
        texts[lang]['choose_target'],
        reply_markup=create_currency_buttons()
    )

    bot.register_next_step_handler(
        msg,
        get_target_currency,
        base_currency
    )


def get_target_currency(message, base_currency):
    target_currency = message.text.upper()

    if target_currency not in currencies:
        bot.send_message(
            message.chat.id,
            "Неверная валюта."
        )
        return

    lang = get_lang(message.chat.id)

    msg = bot.send_message(
        message.chat.id,
        texts[lang]['enter_amount'].format(
            base_currency,
            target_currency
        )
    )

    bot.register_next_step_handler(
        msg,
        convert_currency,
        base_currency,
        target_currency
    )


def convert_currency(message, base_currency, target_currency):
    lang = get_lang(message.chat.id)

    try:
        amount = float(message.text)

        rate = get_exchange_rate(
            base_currency,
            target_currency
        )

        if rate:
            converted_amount = amount * rate

            bot.send_message(
                message.chat.id,
                f"{amount:.2f} {base_currency} = "
                f"{converted_amount:.2f} {target_currency}"
            )
        else:
            bot.send_message(
                message.chat.id,
                texts[lang]['rate_not_found']
            )

    except ValueError:
        bot.send_message(
            message.chat.id,
            texts[lang]['conversion_error']
        )


bot.infinity_polling()
