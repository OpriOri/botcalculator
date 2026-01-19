import asyncio

#мне похуй что тут не скрыты чувствительные данные, это обдристанный калькулятор, а не крутой сервис

import requests
import xml.etree.ElementTree as ET
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

# === КОНФИГ ===
TOKEN = "8583449876:AAH4MFQxSXXBP2QSVXa_zqUmazU6fKPb3J8"

# Новые "нищенские" тарифы по твоей просьбе
COMMISSION_RATE = 0.6  # Наценка к курсу (снизили)
SERVICE_FEE = 700  # Комиссия сервиса (снизили вдвое)
STORAGE_FEE = 200  # Склад (снизили)
CBR_URL = "https://www.cbr.ru/scripts/XML_daily.asp"

bot = Bot(token=TOKEN)
dp = Dispatcher()


# Состояния для калькулятора
class CalcState(StatesGroup):
    waiting_for_price = State()


# Функция парсинга курса CNY
def get_cny_rate():
    try:
        response = requests.get(CBR_URL, timeout=5)
        root = ET.fromstring(response.content)
        for valute in root.findall('Valute'):
            if valute.find('CharCode').text == 'CNY':
                return float(valute.find('Value').text.replace(',', '.'))
    except:
        return 11.5  # Заглушка


# Клавиатура (оставили только нужное)
def get_main_keyboard():
    kb = [
        [KeyboardButton(text="💸 Калькулятор цен"), KeyboardButton(text="🇨🇳 ¥ Курс Юаня")],
        [KeyboardButton(text="ℹ️ Информация и подсказки")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)


# --- ХЕНДЛЕРЫ ---

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer("Бот готов к расчету цен Poizon!", reply_markup=get_main_keyboard())


@dp.message(F.text == "🇨🇳 ¥ Курс Юаня")
async def show_currency(message: types.Message):
    rate = get_cny_rate() + COMMISSION_RATE
    await message.answer(f"🇨🇳 <b>Курс Юаня (с учетом комиссии):</b> {rate:.2f}₽", parse_mode="HTML")


@dp.message(F.text == "ℹ️ Информация и подсказки")
async def show_info(message: types.Message):
    # Сюда вставь ссылку на канал, которую дашь позже
    text = (
        "💡 <b>Канал с подсказками:</b>\n"
        "Здесь вы найдете инструкции по заказу и ответы на вопросы.\n\n"
        "🔗 https://t.me/+BvGHEPEedDIyMjVi\n\n"
    )
    await message.answer(text, parse_mode="HTML")


# --- ЛОГИКА КАЛЬКУЛЯТОРА ---
@dp.message(F.text == "💸 Калькулятор цен")
async def start_calc(message: types.Message, state: FSMContext):
    await message.answer("Введите стоимость товара в юанях (¥):")
    await state.set_state(CalcState.waiting_for_price)


@dp.message(CalcState.waiting_for_price)
async def process_calc(message: types.Message, state: FSMContext):
    if not message.text.replace('.', '', 1).isdigit():
        await message.answer("Введите корректное число.")
        return

    price_cny = float(message.text)
    rate = get_cny_rate() + COMMISSION_RATE

    # Расчет по твоим новым цифрам
    total = (price_cny * rate) + SERVICE_FEE + STORAGE_FEE

    await message.answer(
        f"📊 <b>Результат расчета:</b>\n\n"
        f"Цена: {price_cny}¥ → <b>{int(total)}₽</b>\n\n",
        parse_mode="HTML",
        reply_markup=get_main_keyboard()
    )
    await state.clear()


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())