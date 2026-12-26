import os
from collections import deque
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()

waiting_queue = deque()   # users waiting for a partner
active_pairs = {}       # user_id -> partner_id

MENU_KEYBOARD = ReplyKeyboardMarkup(
    [["/find", "/next"], ["/stop"]],
    resize_keyboard=True,
)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Anonymous Chat Bot mein swagat hai!\n\n"
        "/find — Naya partner dhundo\n"
        "/next — Chat change karo\n"
        "/stop — Chat band karo",
        reply_markup=MENU_KEYBOARD,
    )


async def leave_chat(user_id: int, context: ContextTypes.DEFAULT_TYPE, notify: bool = True):
    if user_id in waiting_queue:
        waiting_queue.remove(user_id)

    partner_id = active_pairs.pop(user_id, None)
    if partner_id is not None:
        active_pairs.pop(partner_id, None)
        if notify:
            try:
                await context.bot.send_message(
                    partner_id,
                    "Partner ne chat disconnect kar di. Naya partner ke liye /find dabao.",
                    reply_markup=MENU_KEYBOARD,
                )
            except Exception:
                pass


async def find(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if user_id in active_pairs:
        await update.message.reply_text(
            "Aap already kisi se connected ho. /next ya /stop use karo.",
            reply_markup=MENU_KEYBOARD,
        )
        return

    if user_id in waiting_queue:
        await update.message.reply_text(
            "Queue mein wait chal raha hai... thoda ruk jao.",
            reply_markup=MENU_KEYBOARD,
        )
        return

    while waiting_queue:
        partner_id = waiting_queue.popleft()
        if partner_id != user_id and partner_id not in active_pairs:
            active_pairs[user_id] = partner_id
            active_pairs[partner_id] = user_id

            await update.message.reply_text(
                "Partner mil gaya! Baat shuru karo.",
                reply_markup=MENU_KEYBOARD,
            )
            await context.bot.send_message(
                partner_id,
                "Partner mil gaya! Baat shuru karo.",
                reply_markup=MENU_KEYBOARD,
            )
            return

    waiting_queue.append(user_id)
    await update.message.reply_text(
        "Partner dhundh rahe hain...",
        reply_markup=MENU_KEYBOARD,
    )


async def next_chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    await leave_chat(user_id, context, notify=True)
    await find(update, context)


async def stop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id not in active_pairs and user_id not in waiting_queue:
        await update.message.reply_text(
            "Aap kisi active chat mein nahi ho. /find dabao.",
            reply_markup=MENU_KEYBOARD,
        )
        return

    await leave_chat(user_id, context, notify=True)
    await update.message.reply_text("Chat band ho gayi.", reply_markup=MENU_KEYBOARD)


async def relay_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    partner_id = active_pairs.get(user_id)

    if not partner_id:
        await update.message.reply_text(
            "Abhi koi partner connected nahi hai. /find dabao.",
            reply_markup=MENU_KEYBOARD,
        )
        return

    await context.bot.copy_message(
        chat_id=partner_id,
        from_chat_id=update.effective_chat.id,
        message_id=update.message.message_id,
    )


def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN environment variable set nahi hai.")

    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("find", find))
    app.add_handler(CommandHandler("next", next_chat))
    app.add_handler(CommandHandler("stop", stop))
    app.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, relay_message))

    print("Bot chal raha hai...")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
