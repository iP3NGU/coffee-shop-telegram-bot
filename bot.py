import asyncio
import csv
import logging
import os
from pathlib import Path

import db
from aiogram import Bot, Dispatcher, F
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)
from dotenv import load_dotenv

ORDERS_TABLE = Path(__file__).parent / "orders.csv"

dp = Dispatcher()

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

LOGGER = logging.getLogger(__name__)
USER_NOT_FOUND = "❌ Failed to send notification to the user"
ADMIN_NOT_FOUND = "❌ Failed to send notification to the admin"

WELCOME_TEXT = "☕ Welcome to Morning & Bean Coffee Shop! Choose a section below:"
MENU_TEXT = "📋 Our Menu:\n\n" \
            "• Espresso - $2.50\n" \
            "• Americano - $3.00\n" \
            "• Cappuccino - $3.50\n" \
            "• Latte - $4.00\n" \
            "• Chocolate Croissant - $3.50"

NOT_ADMIN = "‼️This command is available to administrators only."

main_kb = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="☕ Place an Order", callback_data="order")],
        [InlineKeyboardButton(text="📋 Menu & Prices", callback_data="services"), 
         InlineKeyboardButton(text="📞 Contacts", callback_data="contacts")], 
        [InlineKeyboardButton(text="ℹ️ About Us", callback_data="about")],
        [InlineKeyboardButton(text="🤖 Commands", callback_data="help")]
    ]
)
back_kb = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ Back to Menu", callback_data="menu")]
    ]
)
cancel_kb = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="❌ Cancel Order", callback_data="cancel")]
    ]
)
def get_admin_order_kb(order_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Confirm", callback_data=f"confirm_{order_id}"),
             InlineKeyboardButton(text="❌ Reject", callback_data=f"reject_{order_id}")]
        ]
    )

@dp.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(WELCOME_TEXT, reply_markup=main_kb)

@dp.message(Command("help"))
@dp.callback_query(F.data == "help")
async def cmd_help(event: Message | CallbackQuery) -> None:
    text = (
        "1. /start - Start the bot\n"
        "2. /help - Show available commands"
    )
    admin_text = (
        f"{text}\n\n"
        "ADMINS ONLY:\n"
        "1. /orders - Show all orders\n"
        "2. /export - Export all orders"
    )

    if isinstance(event, Message):
        if event.from_user.id != ADMIN_ID:
            await event.answer(text, reply_markup=back_kb)
            return
        await event.answer(admin_text, reply_markup=back_kb)
    else:
        if event.from_user.id != ADMIN_ID:
            await event.message.edit_text(text, reply_markup=back_kb)
            return
        await event.message.edit_text(admin_text, reply_markup=back_kb)

@dp.message(Command("orders"))
async def cmd_show_orders(message: Message) -> None:
    if message.from_user.id != ADMIN_ID:
        await message.answer(NOT_ADMIN)
        return

    orders = await db.get_orders()
    lines = []

    if orders:
        for order_id, name, phone, item, status in orders:
            lines.append(f"{order_id}. [{status}] {name} ({phone}) - {item}")
    else:
        await message.answer("❌ No orders yet.")
        return

    text = "\n".join(lines)
    await message.answer("📋 Orders list:\n\n"
                        f"{text}",
                        reply_markup=back_kb)

@dp.message(Command("export"))
async def export_orders(message: Message) -> None:
    if message.from_user.id != ADMIN_ID:
        await message.answer(NOT_ADMIN)
        return

    orders = await db.get_orders()
    if not orders:
        await message.answer("❌ No orders to export.")
        return

    await asyncio.to_thread(write_orders_csv, ORDERS_TABLE, orders)
    doc = FSInputFile(ORDERS_TABLE)
    try:
        await message.answer_document(doc, caption="📤 Exported orders.")
    finally:
        ORDERS_TABLE.unlink(missing_ok=True)

def write_orders_csv(path: Path, orders: list[tuple]) -> None:
    with open(path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file, delimiter=";")
        writer.writerow(["ID", "Name", "Phone", "Order", "Status"])
        writer.writerows(orders)

class OrderForm(StatesGroup):
    name = State()
    phone = State()
    item = State()

@dp.callback_query(F.data == "order")
async def create_order(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(OrderForm.name)
    await callback.message.edit_text("👤 Please enter your name:", reply_markup=cancel_kb)
    await callback.answer()

@dp.message(OrderForm.name)
async def get_name(message: Message, state: FSMContext) -> None:
    if message.text and message.text.strip():  
        await state.update_data(name=message.text.strip())
        await state.set_state(OrderForm.phone)
        await message.answer("📱 Please enter your phone number:", reply_markup=cancel_kb)
    else:
        await message.answer("👤 Please enter your name as text:", reply_markup=cancel_kb)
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
            await message.answer(
                f"{MENU_TEXT}\n\n" 
                "Please type what would you like to order:", reply_markup=cancel_kb
            )
        else:
            await message.answer("📱 Please enter a valid phone number (at least 10 digits):", reply_markup=cancel_kb)
            return
    else:
        await message.answer("📱 Please enter your phone number as text:", reply_markup=cancel_kb)
@dp.message(OrderForm.item)
async def get_item(message: Message, state: FSMContext) -> None:
    if message.text and message.text.strip():
        data = await state.get_data()
        item = message.text.strip()
        await state.clear()
        order_id = await db.add_order(message.from_user.id, data["name"], data["phone"], item)
        try:
            if ADMIN_ID:
                await message.bot.send_message(chat_id=ADMIN_ID, text=f"🔔 New order #{order_id}!\n\n"
                                                                      f"{data['name']} ({data['phone']}) - {item}",
                                                                      reply_markup=get_admin_order_kb(order_id))
        except (TelegramBadRequest, TelegramForbiddenError):
            LOGGER.warning(ADMIN_NOT_FOUND)
        await message.answer(
            "✅ Order received!\n\n"
            f"👤 Name: {data['name']}\n"
            f"📱 Phone: {data['phone']}\n"
            f"📋 Order: {item}\n\n"
            "📞 We will contact you shortly to confirm.\n"
            "❤️ Thank you for choosing Morning & Bean!", 
            reply_markup=back_kb
        )
    else:
        await message.answer("📋 Please type what you would like to order as text:", reply_markup=cancel_kb)

@dp.callback_query(F.data == "cancel")
async def cmd_cancel_order(callback: CallbackQuery, state: FSMContext) -> None:
    if await state.get_state():
        await state.clear()
        await callback.message.edit_text("✅ Order canceled.", reply_markup=back_kb)
    else:
        await callback.message.edit_text("✅ Order already canceled.", reply_markup=back_kb)

@dp.callback_query(F.data == "services")
async def show_services(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        MENU_TEXT, 
        reply_markup=back_kb
    )
    await callback.answer()

@dp.callback_query(F.data == "contacts")
async def show_contacts(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        "📞 Our Contacts:\n"
        "🗺️ Address: 12 Deribasivska St\n"
        "🕒 Hours: Daily, 08:00 - 21:00\n"
        "📱 Phone: +38 (099) 123-45-67", 
        reply_markup=back_kb
    )
    await callback.answer()

@dp.callback_query(F.data == "about")
async def show_about(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        "☕Morning & Bean is a cozy coffee shop with freshly roasted 100% Arabica, homemade pastries, and fast Wi-Fi for work and study.", 
        reply_markup=back_kb
    )
    await callback.answer()

@dp.callback_query(F.data == "menu")
async def show_menu(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        WELCOME_TEXT, 
        reply_markup=main_kb
    )
    await callback.answer()

@dp.callback_query(F.data.startswith("confirm_"))
async def confirm_(callback: CallbackQuery) -> None:
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Admins only!", show_alert=True)
        return
    order_id = int(callback.data.split("_")[1])
    await db.update_order_status(order_id, "confirmed")
    await callback.message.edit_text(f"{callback.message.text}\n\n"
                                          "✅ Status: Confirmed")
    user_id = await db.get_order_user_id(order_id)
    if user_id:
        try:
            await callback.bot.send_message(
                user_id,
                f"✅ Your order #{order_id} has been confirmed!\n"
                "☕ See you at Morning & Bean."
            )
        except (TelegramBadRequest, TelegramForbiddenError):
            LOGGER.warning(USER_NOT_FOUND)
    await callback.answer()
    
@dp.callback_query(F.data.startswith("reject_"))
async def reject_(callback: CallbackQuery) -> None:
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Admins only!", show_alert=True)
        return
    order_id = int(callback.data.split("_")[1])
    await db.update_order_status(order_id, "rejected")
    await callback.message.edit_text(f"{callback.message.text}\n\n"
                                      "❌ Status: Rejected")
    user_id = await db.get_order_user_id(order_id)
    if user_id:
        try:
            await callback.bot.send_message(user_id, f"❌ Sorry, your order #{order_id} was rejected.\n"
                                                      "📞 Please contact us for details.")
        except (TelegramBadRequest, TelegramForbiddenError):
            LOGGER.warning(USER_NOT_FOUND)
    await callback.answer()

@dp.message()
async def help_start(message:Message) -> None:
    await message.answer("ℹ️ Please choose a section via /start.")

async def main() -> None:
    if not TOKEN:
        raise ValueError("Not found BOT_TOKEN in .env file")
    bot = Bot(token=TOKEN)
    print("Bot started...")
    await db.init_db()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())