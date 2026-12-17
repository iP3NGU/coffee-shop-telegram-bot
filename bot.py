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

WELCOME_TEXT = "Welcome to Morning & Bean Coffee Shop! Choose a section below:"
MENU_TEXT = "Our Menu:\n\n" \
            "• Espresso - $2.50\n" \
            "• Americano - $3.00\n" \
            "• Cappuccino - $3.50\n" \
            "• Latte - $4.00\n" \
            "• Chocolate Croissant - $3.50"

main_kb = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="☕ Place a Order", callback_data="order")],
        [InlineKeyboardButton(text="Menu & Prices", callback_data="services"), 
         InlineKeyboardButton(text="Contacts", callback_data="contacts")], 
        [InlineKeyboardButton(text="About Us", callback_data="about")]
    ]
)
back_kb = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ Back to Menu", callback_data="menu")]
    ]
)

@dp.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(WELCOME_TEXT, reply_markup=main_kb)

@dp.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer("1. /start - Start the bot\n"
                         "2. /help - Show available commands\n"
                         "3. /cancel - Cancel current order\n"
                         "4. /orders - Show all orders")

@dp.message(Command("cancel"))
async def cmd_cancel_order(message: Message, state: FSMContext) -> None:
    current_state = await state.get_state()

    if current_state is None:
        await message.answer("No active order to cancel.")
        return
    
    await state.clear()
    await message.answer("Order canceled.")

@dp.message(Command("orders"))
async def cmd_show_orders(message: Message) -> None:
    if message.from_user.id != ADMIN_ID:
        await message.answer("This command is available to administrators only.")
        return

    orders = await db.get_orders()
    lines = []

    if orders:
        for order_id, name, phone, item in orders:
            lines.append(f"{order_id}. {name} ({phone}) - {item}")
    else:
        await message.answer("No orders yet.")
        return

    text = "\n".join(lines)
    await message.answer("Orders list:\n\n"
                f"{text}", reply_markup=back_kb)

class OrderForm(StatesGroup):
    name = State()
    phone = State()
    item = State()

@dp.callback_query(F.data == "order")
async def create_order(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(OrderForm.name)
    await callback.message.answer("Please enter your name:")
    await callback.answer()

@dp.message(OrderForm.name)
async def get_name(message: Message, state: FSMContext) -> None:
    if message.text and message.text.strip():  
        await state.update_data(name=message.text.strip())
        await state.set_state(OrderForm.phone)
        await message.answer("Please enter your phone number:")
    else:
        await message.answer("Please enter your name as text:")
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
                                  "Please type what would you like to order:")
        else:
            await message.answer("Please enter a valid phone number (at least 10 digits):")
            return
    else:
        await message.answer("Please enter your phone number as text:")
@dp.message(OrderForm.item)
async def get_item(message: Message, state: FSMContext) -> None:
    if message.text and message.text.strip():
        data = await state.get_data()
        item = message.text.strip()
        await state.clear()
        await db.add_order(data["name"], data["phone"], item)
        await message.bot.send_message(chat_id=ADMIN_ID, text="🔔 New order!\n\n"
                                                             f"{data['name']} ({data['phone']}) - {item}")
        await message.answer( "✅ Order recieved!\n\n"
                            f"Name: {data['name']}\n"
                            f"Phone: {data['phone']}\n"
                            f"Order: {item}\n\n"
                            "We will contact you shortly to confirm. Thank you for choosing Morning & Bean!", reply_markup=back_kb)
    else:
        await message.answer("Please type what you would like to order as text:")

@dp.callback_query(F.data == "services")
async def show_services(callback: CallbackQuery) -> None:
    await callback.message.edit_text(MENU_TEXT, reply_markup=back_kb)
    await callback.answer()

@dp.callback_query(F.data == "contacts")
async def show_contacts(callback: CallbackQuery) -> None:
    await callback.message.edit_text("Our Contacts:\n"
                                     "Address: 12 Deribasivska St\n"
                                     "Hours: Daily, 08:00 - 21:00\n"
                                     "Phone: +38 (099) 123-45-67", reply_markup=back_kb)
    await callback.answer()

@dp.callback_query(F.data == "about")
async def show_about(callback: CallbackQuery) -> None:
    await callback.message.edit_text("Morning & Bean is a cozy coffee shop with freshly roasted 100% Arabica, "
                                     "homemade pastries, and fast Wi-Fi for work and study.", reply_markup=back_kb)
    await callback.answer()

@dp.callback_query(F.data == "menu")
async def show_menu(callback: CallbackQuery) -> None:
    await callback.message.edit_text(WELCOME_TEXT, reply_markup=main_kb)
    await callback.answer()

@dp.message()
async def help_start(message:Message) -> None:
    await message.answer("Please choose a section via /start.")

async def main() -> None:
    if not TOKEN:
        raise ValueError("Not found BOT_TOKEN in .env file")
    bot = Bot(token=TOKEN)
    print("Bot started...")
    await db.init_db()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())