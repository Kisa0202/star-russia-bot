import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
import json
import os

# ==================== НАСТРОЙКИ ====================
BOT_TOKEN = "8896501044:AAFsluRRZSMIdoGuzLCHn5ty_mmjponR55w"
OWNER_ID = 8416014400  # Твой Telegram ID
OWNER_USERNAME = "@uzazeb"
CARD_NUMBER = "2204321140865577"

# Товар
PRODUCT = {
    "name": "⭐ Star Russia — Пакет",
    "description": "Моды + Реклама + ЗВ Должности",
    "price": 500
}

# База данных (простой JSON файл)
DB_FILE = "users.json"

logging.basicConfig(level=logging.INFO)

# ==================== БАЗА ДАННЫХ ====================
def load_db():
    if not os.path.exists(DB_FILE):
        return {}
    with open(DB_FILE, "r") as f:
        return json.load(f)

def save_db(data):
    with open(DB_FILE, "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_user(user_id):
    db = load_db()
    uid = str(user_id)
    if uid not in db:
        db[uid] = {"balance": 0, "orders": []}
        save_db(db)
    return db[uid]

def update_balance(user_id, amount):
    db = load_db()
    uid = str(user_id)
    if uid not in db:
        db[uid] = {"balance": 0, "orders": []}
    db[uid]["balance"] += amount
    save_db(db)

def add_order(user_id, product_name, price):
    db = load_db()
    uid = str(user_id)
    if uid not in db:
        db[uid] = {"balance": 0, "orders": []}
    db[uid]["orders"].append({"product": product_name, "price": price})
    save_db(db)

# ==================== КОМАНДЫ ====================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    get_user(user.id)  # создаём если нет
    
    keyboard = [
        [InlineKeyboardButton("🛒 Магазин", callback_data="shop")],
        [InlineKeyboardButton("💰 Баланс", callback_data="balance"),
         InlineKeyboardButton("➕ Пополнить", callback_data="topup")],
        [InlineKeyboardButton("📦 Мои заказы", callback_data="orders"),
         InlineKeyboardButton("💬 Поддержка", callback_data="support")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        f"👋 Привет, {user.first_name}!\n\n"
        f"🌟 Добро пожаловать в магазин *Star Russia*\n\n"
        f"Здесь ты можешь купить:\n"
        f"• 🎮 Моды\n"
        f"• 📢 Реклама\n"
        f"• ⭐ ЗВ Должности\n\n"
        f"Выбери нужный раздел:",
        parse_mode="Markdown",
        reply_markup=reply_markup
    )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = query.from_user
    data = query.data

    if data == "shop":
        user_data = get_user(user.id)
        keyboard = [
            [InlineKeyboardButton(f"💳 Купить за 500₽", callback_data="buy_product")],
            [InlineKeyboardButton("🔙 Назад", callback_data="main_menu")]
        ]
        await query.edit_message_text(
            f"🛒 *Магазин Star Russia*\n\n"
            f"━━━━━━━━━━━━━━━\n"
            f"📦 *{PRODUCT['name']}*\n"
            f"📝 {PRODUCT['description']}\n"
            f"💰 Цена: *500₽*\n"
            f"━━━━━━━━━━━━━━━\n\n"
            f"💳 Твой баланс: *{user_data['balance']}₽*",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif data == "buy_product":
        user_data = get_user(user.id)
        if user_data["balance"] >= PRODUCT["price"]:
            # Списываем и создаём заказ
            update_balance(user.id, -PRODUCT["price"])
            add_order(user.id, PRODUCT["name"], PRODUCT["price"])
            
            # Уведомление владельцу
            await context.bot.send_message(
                chat_id=OWNER_ID,
                text=f"🔔 *НОВЫЙ ЗАКАЗ!*\n\n"
                     f"👤 Покупатель: [{user.first_name}](tg://user?id={user.id})\n"
                     f"🆔 ID: `{user.id}`\n"
                     f"📦 Товар: {PRODUCT['name']}\n"
                     f"💰 Сумма: {PRODUCT['price']}₽\n\n"
                     f"⚡ Отправь товар покупателю!",
                parse_mode="Markdown"
            )
            
            keyboard = [[InlineKeyboardButton("🔙 В меню", callback_data="main_menu")]]
            await query.edit_message_text(
                f"✅ *Заказ успешно оформлен!*\n\n"
                f"📦 Товар: {PRODUCT['name']}\n"
                f"💰 Списано: {PRODUCT['price']}₽\n\n"
                f"⏳ Ожидайте — заказ выполняется в течение *30-60 минут*\n\n"
                f"Если не получили товар — напишите в /support",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
        else:
            need = PRODUCT["price"] - user_data["balance"]
            keyboard = [
                [InlineKeyboardButton("➕ Пополнить баланс", callback_data="topup")],
                [InlineKeyboardButton("🔙 Назад", callback_data="shop")]
            ]
            await query.edit_message_text(
                f"❌ *Недостаточно средств*\n\n"
                f"💳 Твой баланс: *{user_data['balance']}₽*\n"
                f"💰 Нужно: *{PRODUCT['price']}₽*\n"
                f"➕ Не хватает: *{need}₽*\n\n"
                f"Пополни баланс и возвращайся!",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )

    elif data == "balance":
        user_data = get_user(user.id)
        keyboard = [
            [InlineKeyboardButton("➕ Пополнить", callback_data="topup")],
            [InlineKeyboardButton("🔙 Назад", callback_data="main_menu")]
        ]
        await query.edit_message_text(
            f"💰 *Твой баланс*\n\n"
            f"💳 Доступно: *{user_data['balance']}₽*\n\n"
            f"Для пополнения нажми кнопку ниже 👇",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif data == "topup":
        keyboard = [
            [InlineKeyboardButton("✅ Я оплатил", callback_data="paid_confirm")],
            [InlineKeyboardButton("🔙 Назад", callback_data="main_menu")]
        ]
        await query.edit_message_text(
            f"➕ *Пополнение баланса*\n\n"
            f"💳 Переведи нужную сумму на карту:\n"
            f"`{CARD_NUMBER}`\n\n"
            f"📝 В комментарии к переводу напиши свой *ID:*\n"
            f"`{user.id}`\n\n"
            f"⚡ После оплаты нажми кнопку *«Я оплатил»* — "
            f"владелец проверит и зачислит баланс в течение 30 минут.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif data == "paid_confirm":
        # Уведомление владельцу о пополнении
        await context.bot.send_message(
            chat_id=OWNER_ID,
            text=f"💳 *ЗАПРОС НА ПОПОЛНЕНИЕ*\n\n"
                 f"👤 Пользователь: [{user.first_name}](tg://user?id={user.id})\n"
                 f"🆔 ID: `{user.id}`\n\n"
                 f"Для зачисления используй:\n"
                 f"/addbalance {user.id} <сумма>",
            parse_mode="Markdown"
        )
        keyboard = [[InlineKeyboardButton("🔙 В меню", callback_data="main_menu")]]
        await query.edit_message_text(
            f"✅ *Заявка отправлена!*\n\n"
            f"⏳ Владелец проверит перевод и зачислит баланс в течение *30 минут*\n\n"
            f"Если возникли вопросы — /support",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif data == "orders":
        user_data = get_user(user.id)
        orders = user_data.get("orders", [])
        keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="main_menu")]]
        
        if not orders:
            text = "📦 *Мои заказы*\n\nУ тебя пока нет заказов."
        else:
            text = "📦 *Мои заказы*\n\n"
            for i, order in enumerate(orders[-5:], 1):
                text += f"{i}. {order['product']} — {order['price']}₽\n"
        
        await query.edit_message_text(text, parse_mode="Markdown",
                                      reply_markup=InlineKeyboardMarkup(keyboard))

    elif data == "support":
        keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="main_menu")]]
        await query.edit_message_text(
            f"💬 *Поддержка Star Russia*\n\n"
            f"По всем вопросам пиши владельцу:\n"
            f"👤 {OWNER_USERNAME}\n\n"
            f"❓ *Частые вопросы:*\n\n"
            f"▪️ *Не пришёл заказ?*\n"
            f"Ожидайте — заказ выполняется в течение 30-60 минут\n\n"
            f"▪️ *Как купить?*\n"
            f"1. Пополни баланс переводом на карту\n"
            f"2. Перейди в 🛒 Магазин\n"
            f"3. Нажми «Купить» — деньги спишутся автоматически\n"
            f"4. Ожидай доставку 30-60 минут",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif data == "main_menu":
        keyboard = [
            [InlineKeyboardButton("🛒 Магазин", callback_data="shop")],
            [InlineKeyboardButton("💰 Баланс", callback_data="balance"),
             InlineKeyboardButton("➕ Пополнить", callback_data="topup")],
            [InlineKeyboardButton("📦 Мои заказы", callback_data="orders"),
             InlineKeyboardButton("💬 Поддержка", callback_data="support")]
        ]
        await query.edit_message_text(
            f"🌟 *Star Russia — Магазин*\n\nВыбери раздел:",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

# ==================== ВЛАДЕЛЕЦ: ЗАЧИСЛИТЬ БАЛАНС ====================
async def add_balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        return
    
    try:
        target_id = int(context.args[0])
        amount = int(context.args[1])
        update_balance(target_id, amount)
        
        await update.message.reply_text(f"✅ Зачислено {amount}₽ пользователю {target_id}")
        
        # Уведомить пользователя
        await context.bot.send_message(
            chat_id=target_id,
            text=f"✅ *Баланс пополнен!*\n\n"
                 f"➕ Зачислено: *{amount}₽*\n\n"
                 f"Теперь можешь совершить покупку 🛒",
            parse_mode="Markdown"
        )
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка: {e}\nФормат: /addbalance <user_id> <сумма>")

# ==================== ОБРАБОТКА ТЕКСТОВЫХ СООБЩЕНИЙ ====================
async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.lower()
    
    if any(w in text for w in ["не пришел", "не пришёл", "где заказ", "жду заказ", "долго"]):
        await update.message.reply_text(
            "⏳ *Ожидайте!*\n\n"
            "Заказ выполняется в течение *30-60 минут*.\n"
            f"Если прошло больше часа — напишите владельцу: {OWNER_USERNAME}",
            parse_mode="Markdown"
        )
    elif any(w in text for w in ["владелец", "владельца", "лс", "хозяин", "owner"]):
        await update.message.reply_text(
            f"👤 Владелец магазина: *{OWNER_USERNAME}*",
            parse_mode="Markdown"
        )
    elif any(w in text for w in ["как купить", "как покупать", "купить", "как заказать"]):
        await update.message.reply_text(
            "🛒 *Как купить товар:*\n\n"
            f"1️⃣ Пополни баланс — переведи деньги на карту:\n`{CARD_NUMBER}`\n\n"
            "2️⃣ Напиши свой ID в комментарии к переводу\n\n"
            "3️⃣ Нажми «Я оплатил» в боте — ждёт зачисление до 30 мин\n\n"
            "4️⃣ Перейди в 🛒 *Магазин* и нажми *«Купить»*\n\n"
            "5️⃣ Получи товар в течение *30-60 минут*!\n\n"
            f"Вопросы: {OWNER_USERNAME}",
            parse_mode="Markdown"
        )
    elif any(w in text for w in ["поддержка", "помощь", "помоги", "support"]):
        await update.message.reply_text(
            f"💬 *Поддержка*\n\nПиши владельцу: {OWNER_USERNAME}",
            parse_mode="Markdown"
        )

# ==================== ЗАПУСК ====================
def main():
    app = Application.builder().token(BOT_TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("addbalance", add_balance))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    
    print("✅ Бот запущен!")
    app.run_polling()

if __name__ == "__main__":
    main()
