import asyncio
import logging
import requests
import xml.etree.ElementTree as ET
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

# === КОНФИГ ===
TOKEN = "8583449876:AAH4MFQxSXXBP2QSVXa_zqUmazU6fKPb3J8"

# Константы из Java-кода
COMMISSION_FIXED = 1.2  # Наценка к курсу
SERVICE_FEE = 1250  # Комиссия сервиса
STORAGE_FEE = 299  # Склад
CBR_URL = "https://www.cbr.ru/scripts/XML_daily.asp"

# Тексты (из твоего сообщения)
TEXT_ORDER = (
    "🛍️ <b>Готовы сделать заказ? Наш менеджер всегда готов помочь вам!</b>\n\n"
    "Чтобы сделать заказ, просто отправьте нашему менеджеру следующую информацию:\n"
    "1. Размер позиции.\n"
    "2. Ссылку на эту позицию.\n\n"
    "Наш менеджер свяжется с вами и ответит на все ваши вопросы! 🤝💬\n\n"
    "📞 <b>Для связи с менеджером просто перейдите по ссылке:</b>\n"
    "@ppooizj\n"
    "❗ Менеджер отвечает с 10.00 до 23.00 по МСК ❗"
)

TEXT_FAQ = (
    "❗<b>Ответы на часто задаваемые вопросы</b>❗️\n\n"
    "🛒 <a href='https://telegra.ph/Kak-ustanovit-prilozhenie-Poizon-i-oformit-dostavku-10-05'>Как скачать Poizon и оформить заказ</a>\n"
    "🚚 <a href='https://telegra.ph/Informaciya-po-oplate-10-05'>Информация по доставке</a>\n\n"
    "🖼 <a href='https://t.me/Poizon0_0'>Наш основной канал</a>\n"
    "🌟 <a href='https://t.me/+H51WJTC2PHkzOWIy'>Отзывы</a>\n\n"
    "💪 <b>Админ:</b> @ppooizj"
)

TEXT_DELIVERY = (
    "🚚 <b>Доставка</b>\n\n"
    "Подробная информация о сроках и стоимости доставки доступна в нашей статье:\n"
    "👉 <a href='https://telegra.ph/Informaciya-po-oplate-10-05'>Читать условия доставки</a>"
)

# === НАСТРОЙКИ БОТА ===
bot = Bot(token=TOKEN)
dp = Dispatcher()
logging.basicConfig(level=logging.INFO)


# Состояния для калькулятора
class CalcState(StatesGroup):
    waiting_for_price = State()


# === ПАРСЕР ЦБ РФ ===
def get_cny_rate():
    try:
        response = requests.get(CBR_URL)
        root = ET.fromstring(response.content)
        for valute in root.findall('Valute'):
            if valute.find('CharCode').text == 'CNY':
                raw_val = valute.find('Value').text.replace(',', '.')
                return float(raw_val)
    except Exception as e:
        logging.error(f"Ошибка парсинга ЦБ: {e}")
        return 13.5  # Заглушка на случай падения сайта ЦБ


# === КЛАВИАТУРА ===
def get_main_keyboard():
    kb = [
        [KeyboardButton(text="💸 Калькулятор цен"), KeyboardButton(text="🇨🇳 ¥ Курс Юаня")],
        [KeyboardButton(text="🛍 Сделать заказ"), KeyboardButton(text="🚚 Доставка")],
        [KeyboardButton(text="❓ FAQ")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)


# === ХЕНДЛЕРЫ ===

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer(
        "Добро пожаловать в мир POIZON! 🌟\nВыберите действие в меню ниже:",
        reply_markup=get_main_keyboard()
    )


@dp.message(F.text == "🇨🇳 ¥ Курс Юаня")
async def show_currency(message: types.Message):
    rate = get_cny_rate()
    final_rate = rate + COMMISSION_FIXED
    await message.answer(f"🇨🇳 <b>Курс Юаня на данный момент:</b> {final_rate:.2f}₽", parse_mode="HTML")


@dp.message(F.text == "🛍 Сделать заказ")
async def show_order_info(message: types.Message):
    await message.answer(TEXT_ORDER, parse_mode="HTML")


@dp.message(F.text == "❓ FAQ")
async def show_faq(message: types.Message):
    await message.answer(TEXT_FAQ, parse_mode="HTML", disable_web_page_preview=True)


@dp.message(F.text == "🚚 Доставка")
async def show_delivery(message: types.Message):
    await message.answer(TEXT_DELIVERY, parse_mode="HTML")


# --- Логика Калькулятора ---
@dp.message(F.text == "💸 Калькулятор цен")
async def start_calc(message: types.Message, state: FSMContext):
    await message.answer(
        "Введите стоимость товара в юанях (¥) без скидки:",
        reply_markup=types.ReplyKeyboardRemove()  # Скрываем клаву, чтобы не мешала
    )
    await state.set_state(CalcState.waiting_for_price)


@dp.message(CalcState.waiting_for_price)
async def process_calc(message: types.Message, state: FSMContext):
    if not message.text.isdigit() and not message.text.replace('.', '', 1).isdigit():
        await message.answer("Пожалуйста, введите число (например: 500 или 1200.50)")
        return

    price_cny = float(message.text)
    rate = get_cny_rate() + COMMISSION_FIXED

    # Формула из твоего Java кода: (Price * (Rate + 1.2)) + 1250 + 299
    total = (price_cny * rate) + SERVICE_FEE + STORAGE_FEE

    response_text = (
        f"📊 <b>Результат:</b>\n\n"
        f"{price_cny}¥ = <b>{int(total)}₽</b>\n\n"
        f"🧮 <b>Формула:</b>\n"
        f"Цена * {rate:.2f} + (доставка Китай-МСК + комиссия)\n\n"
        f"<i>Для оформления заказа напишите менеджеру:</i> @ppooizj"
    )

    await message.answer(response_text, parse_mode="HTML", reply_markup=get_main_keyboard())
    await state.clear()  # Выходим из состояния калькулятора


# === ЗАПУСК ===
async def main():
    print("Бот запущен...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())