# Coffee Shop Telegram Bot

An asynchronous Telegram bot for small businesses (demonstrated with a coffee shop) that automates customer inquiries, step-by-step order collection, admin notifications, order approval workflow, and Excel-ready CSV exports.

## Features

### For Customers
- Interactive inline menu (Menu & Prices, Contacts, About Us) with in-place message navigation
- Step-by-step order form powered by aiogram FSM (name, validated phone number, order details)
- Input validation against empty messages, non-text input (stickers/photos), and invalid phone numbers
- Ability to cancel an active order at any step via /cancel
- Instant Telegram notifications when the administrator confirms or rejects the order

### For Administrators
- Role-based access control using ADMIN_ID from environment variables
- Instant order notifications with inline Confirm / Reject buttons
- One-click order status updates (new, confirmed, rejected) stored in SQLite
- View all stored orders and their statuses via /orders
- Non-blocking CSV export via /export formatted for Windows Excel (UTF-8 BOM, semicolon delimiter)
- Role-aware /help command (admin commands are hidden from regular customers)

## Tech Stack
- Python 3.11+
- aiogram 3 (async Telegram Bot API framework, FSM)
- aiosqlite + SQLite (async local database)
- python-dotenv (environment configuration)

## Project Structure
```text
.
├── bot.py              # Bot handlers, FSM states, keyboards, CSV export
├── db.py               # Async SQLite database queries
├── requirements.txt    # Project dependencies
├── .env.example        # Environment variables template
└── .gitignore
```

## Setup and Run

1. Clone the repository and enter the project directory:
```bash
git clone https://github.com/iP3NGU/coffee-shop-telegram-bot.git
cd coffee-shop-telegram-bot
```

2. Create and activate a virtual environment:
```bash
python -m venv venv
```
- Windows (PowerShell):
```powershell
.\venv\Scripts\Activate.ps1
```
- Linux / macOS:
```bash
source venv/bin/activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Create a .env file based on .env.example and fill in your values:
```env
BOT_TOKEN=your_telegram_bot_token
ADMIN_ID=your_telegram_user_id
```

5. Start the bot:
```bash
python bot.py
```

## Demo

### 1. Interactive Menu and Step-by-Step Order Form

<img width="497" alt="Interactive menu and order form" src="https://github.com/user-attachments/assets/8cbec48a-d699-4979-a677-d2367beb12f5" />


### 2. Admin Notification and Order Summary

<img width="543" alt="Admin approval buttons and order summary" src="https://github.com/user-attachments/assets/b5ca02f9-6cac-4413-a755-cecf6ac0d208" />

### 3. CSV Export

<img width="362" alt="CSV orders export" src="https://github.com/user-attachments/assets/db3985f9-39d4-4c87-8ef2-98eafc605705" />

