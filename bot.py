import asyncio
import os

import db
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

dp = Dispatcher()

WELCOME_TEXT = "Добро пожаловать в кофейню «Утро и Зерно»! Выберите нужный раздел ниже:"
MENU_TEXT = "Наше меню:\n\n" \
            "• Эспрессо - 55 грн\n" \
            "• Американо - 60 грн\n" \
            "• Капучино - 75 грн\n" \
            "• Латте - 85 грн\n" \
            "• Круассан с шоколадом - 90 грн"

main_kb = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="☕ Сделать предзаказ", callback_data="order")],
        [InlineKeyboardButton(text="Меню и цены", callback_data="services"), 
         InlineKeyboardButton(text="Контакты", callback_data="contacts")], 
        [InlineKeyboardButton(text="О нас", callback_data="about")]
    ]
)
back_kb = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ Назад в меню", callback_data="menu")]
    ]
)

@dp.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(WELCOME_TEXT, reply_markup=main_kb)

@dp.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer("1. /start - запустить бота;\n"
                         "2. /help - показать список всех команд;\n"
                         "3. /cancel - Отменить создание предзаказа;\n"
                         "4. /orders - Показать список заказов.")

@dp.message(Command("cancel"))
async def cmd_cancel_order(message: Message, state: FSMContext) -> None:
    current_state = await state.get_state()

    if current_state is None:
        await message.answer("Нет активного предзаказа для отмены.")
        return
    
    await state.clear()
    await message.answer("Предзаказ отменён.")

@dp.message(Command("orders"))
async def cmd_show_orders(message: Message) -> None:
    if message.from_user.id != ADMIN_ID:
        await message.answer("Эта команда доступна только администратору.")
        return

    orders = await db.get_orders()
    lines = []

    if orders:
        for order_id, name, phone, item in orders:
            lines.append(f"{order_id}. {name} ({phone}) - {item}")
    else:
        await message.answer("Заказов пока нет.")
        return

    text = "\n".join(lines)
    await message.answer("Cписок заказов:\n\n"
                f"{text}", reply_markup=back_kb)

class OrderForm(StatesGroup):
    name = State()
    phone = State()
    item = State()

@dp.callback_query(F.data == "order")
async def create_order(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(OrderForm.name)
    await callback.message.answer("Введите ваше имя:")
    await callback.answer()

@dp.message(OrderForm.name)
async def get_name(message: Message, state: FSMContext) -> None:
    if message.text and message.text.strip():  
        await state.update_data(name=message.text.strip())
        await state.set_state(OrderForm.phone)
        await message.answer("Введите ваш номер телефона:")
    else:
        await message.answer("Пожалуйста, введите ваше имя текстом:")
@dp.message(OrderForm.phone)
async def get_phone(message: Message, state: FSMContext) -> None:
    if message.text and message.text.strip():
        digit_count = 0
        for ch in message.text:
            if ch.isdigit():
                digit_count += 1

        if digit_count >= 10:
            await state.update_data(phone=message.text.strip())
            await state.set_state(OrderForm.item)
            await message.answer(f"{MENU_TEXT}\n\n" 
                                "Введите что хотите предзаказать:")
        else:
            await message.answer("Пожалуйста, введите номер телефона минимум из 10 цифр:")
            return
    else:
        await message.answer("Пожалуйста, введите номер телефона текстом:")
@dp.message(OrderForm.item)
async def get_item(message: Message, state: FSMContext) -> None:
    if message.text and message.text.strip():
        data = await state.get_data()
        item = message.text.strip()
        await state.clear()
        await db.add_order(data["name"], data["phone"], item)
        await message.bot.send_message(chat_id=ADMIN_ID, text="🔔 Новый предзаказ!\n\n"
                                                             f"{data['name']} ({data['phone']}) - {item}")
        await message.answer( "✅ Предзаказ принят!\n\n"
                            f"Имя: {data['name']}\n"
                            f"Телефон: {data['phone']}\n"
                            f"Заказ: {item}\n"
                            "Мы скоро с вами свяжемся для подтверждения. Спасибо, что выбрали «Утро и Зерно»!", reply_markup=back_kb)
    else:
        await message.answer("Пожалуйста, напишите текстом, что вы хотите заказать:")

@dp.callback_query(F.data == "services")
async def show_services(callback: CallbackQuery) -> None:
    await callback.message.edit_text(MENU_TEXT, reply_markup=back_kb)
    await callback.answer()

@dp.callback_query(F.data == "contacts")
async def show_contacts(callback: CallbackQuery) -> None:
    await callback.message.edit_text("Наши контакты:\n"
                                     "Адрес: ул. Дерибасовская, 12;\n"
                                     "График работы: ежедневно с 08:00 до 21:00;\n"
                                     "Телефон: +38 (099) 123-45-67.", reply_markup=back_kb)
    await callback.answer()

@dp.callback_query(F.data == "about")
async def show_about(callback: CallbackQuery) -> None:
    await callback.message.edit_text("«Утро и Зерно» - уютная кофейня со свежей обжаркой 100% арабики, "
                                     "домашней выпечкой и быстрым Wi-Fi для работы и учёбы.", reply_markup=back_kb)
    await callback.answer()

@dp.callback_query(F.data == "menu")
async def show_menu(callback: CallbackQuery) -> None:
    await callback.message.edit_text(WELCOME_TEXT, reply_markup=main_kb)
    await callback.answer()

@dp.message()
async def help_start(message:Message) -> None:
    await message.answer("Выберите раздел через /start.")

async def main() -> None:
    if not TOKEN:
        raise ValueError("Не найден BOT_TOKEN в файле .env")
    bot = Bot(token=TOKEN)
    print("Бот запущен...")
    await db.init_db()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())