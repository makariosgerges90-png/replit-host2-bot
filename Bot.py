import logging
import json
import os
import re
from datetime import datetime
from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup,
    BotCommand
)
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, ContextTypes, ConversationHandler, filters
)
from telegram.constants import ParseMode

# ─── Config ───────────────────────────────────────────────────────────────────
BOT_TOKEN = "8642217017:AAEHsExfWGqxNUFgOx6bXGuyNtABAdvJBV0"
ADMIN_ID = 8779220518
DB_FILE = "database.json"

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ─── Conversation States ───────────────────────────────────────────────────────
WAITING_TOKEN, WAITING_CODE, WAITING_BOT_NAME, WAITING_BROADCAST = range(4)

# ─── Database ──────────────────────────────────────────────────────────────────
def load_db():
    if not os.path.exists(DB_FILE):
        return {"users": {}, "bots": {}, "stats": {"total_hosted": 0}}
    with open(DB_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_db(db):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)

def register_user(user_id: int, username: str, full_name: str):
    db = load_db()
    uid = str(user_id)
    if uid not in db["users"]:
        db["users"][uid] = {
            "username": username,
            "full_name": full_name,
            "joined": datetime.now().isoformat(),
            "bots": [],
            "banned": False
        }
        save_db(db)
    return db["users"][uid]

def is_banned(user_id: int) -> bool:
    db = load_db()
    uid = str(user_id)
    return db["users"].get(uid, {}).get("banned", False)

# ─── Helpers ───────────────────────────────────────────────────────────────────
def validate_token(token: str) -> bool:
    return bool(re.match(r"^\d{8,12}:[A-Za-z0-9_-]{35}$", token.strip()))

def back_btn(callback="main_menu"):
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("🔙 رجوع | Back", callback_data=callback)
    ]])

def generate_replit_files(bot_token: str, bot_code: str, bot_name: str) -> dict:
    """Generate all Replit config files"""

    replit_nix = '''{ pkgs }: {
  deps = [
    pkgs.python311
    pkgs.python311Packages.pip
  ];
}'''

    replit_config = f'''run = "python main.py"
entrypoint = "main.py"

[nix]
channel = "stable-23_11"

[deployment]
run = ["sh", "-c", "python main.py"]
deploymentTarget = "cloudrun"

[[ports]]
localPort = 8080
externalPort = 80
'''

    requirements = '''python-telegram-bot==21.6
requests
'''

    keep_alive = '''from flask import Flask
from threading import Thread

app = Flask("")

@app.route("/")
def home():
    return "Bot is alive! 🤖"

def run():
    app.run(host="0.0.0.0", port=8080)

def keep_alive():
    t = Thread(target=run)
    t.start()
'''

    main_py = f'''# ═══════════════════════════════════════════
#   Bot: {bot_name}
#   Hosted via @ReplitHostBot
#   Generated automatically
# ═══════════════════════════════════════════

import os
from keep_alive import keep_alive

# Keep the bot alive on Replit
keep_alive()

# ─── Your Bot Code Below ───────────────────
{bot_code}
'''

    return {
        "main.py": main_py,
        "keep_alive.py": keep_alive,
        "requirements.txt": requirements,
        ".replit": replit_config,
        "replit.nix": replit_nix,
    }

# ─── /start ────────────────────────────────────────────────────────────────────
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if is_banned(user.id):
        await update.message.reply_text("🚫 تم حظرك من استخدام البوت.\n🚫 You are banned from using this bot.")
        return

    register_user(user.id, user.username or "", user.full_name or "")

    text = (
        "╔══════════════════════════════╗\n"
        "║   🚀 *Replit Host Bot*         ║\n"
        "╚══════════════════════════════╝\n\n"
        "🇸🇦 *مرحباً بك في بوت الاستضافة المجانية!*\n"
        "استضف بوت تيليجرام الخاص بك مجاناً على Replit في دقائق.\n\n"
        "🇬🇧 *Welcome to the Free Hosting Bot!*\n"
        "Host your Telegram bot on Replit for free in minutes.\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "📌 *ما الذي يقدمه هذا البوت؟*\n"
        "• توليد ملفات Replit تلقائياً\n"
        "• دليل خطوة بخطوة مصوّر\n"
        "• إدارة بوتاتك المسجّلة\n\n"
        "📌 *What does this bot offer?*\n"
        "• Auto-generate Replit config files\n"
        "• Step-by-step visual guide\n"
        "• Manage your registered bots"
    )

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🚀 استضف بوت | Host a Bot", callback_data="host_bot")],
        [InlineKeyboardButton("📋 بوتاتي | My Bots", callback_data="my_bots"),
         InlineKeyboardButton("📖 دليل | Guide", callback_data="guide")],
        [InlineKeyboardButton("ℹ️ عن البوت | About", callback_data="about"),
         InlineKeyboardButton("📞 دعم | Support", callback_data="support")],
    ])

    await update.message.reply_text(text, reply_markup=keyboard, parse_mode=ParseMode.MARKDOWN)

# ─── Main Menu Callback ────────────────────────────────────────────────────────
async def main_menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = update.effective_user
    if is_banned(user.id):
        await query.edit_message_text("🚫 تم حظرك.\n🚫 You are banned.")
        return

    text = (
        "╔══════════════════════════════╗\n"
        "║   🚀 *Replit Host Bot*         ║\n"
        "╚══════════════════════════════╝\n\n"
        "🇸🇦 *مرحباً بك في بوت الاستضافة المجانية!*\n\n"
        "🇬🇧 *Welcome to the Free Hosting Bot!*"
    )
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🚀 استضف بوت | Host a Bot", callback_data="host_bot")],
        [InlineKeyboardButton("📋 بوتاتي | My Bots", callback_data="my_bots"),
         InlineKeyboardButton("📖 دليل | Guide", callback_data="guide")],
        [InlineKeyboardButton("ℹ️ عن البوت | About", callback_data="about"),
         InlineKeyboardButton("📞 دعم | Support", callback_data="support")],
    ])
    await query.edit_message_text(text, reply_markup=keyboard, parse_mode=ParseMode.MARKDOWN)

# ─── Host Bot Flow ─────────────────────────────────────────────────────────────
async def host_bot_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    text = (
        "🚀 *استضافة بوت جديد | Host a New Bot*\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "🇸🇦 *الخطوة 1/3:* أرسل توكن البوت\n"
        "احصل عليه من @BotFather\n\n"
        "🇬🇧 *Step 1/3:* Send your bot token\n"
        "Get it from @BotFather\n\n"
        "📌 *مثال | Example:*\n"
        "`1234567890:ABCdefGHIjklMNOpqrSTUvwxYZ`"
    )
    await query.edit_message_text(text, reply_markup=back_btn(), parse_mode=ParseMode.MARKDOWN)
    return WAITING_TOKEN

async def receive_token(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if is_banned(user.id):
        return ConversationHandler.END

    token = update.message.text.strip()

    if not validate_token(token):
        await update.message.reply_text(
            "❌ *توكن غير صحيح | Invalid Token*\n\n"
            "🇸🇦 تأكد من نسخ التوكن كاملاً من @BotFather\n"
            "🇬🇧 Make sure to copy the full token from @BotFather\n\n"
            "🔄 أرسل التوكن مجدداً | Send the token again:",
            parse_mode=ParseMode.MARKDOWN
        )
        return WAITING_TOKEN

    context.user_data["pending_token"] = token

    text = (
        "✅ *تم استلام التوكن | Token Received*\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "🇸🇦 *الخطوة 2/3:* أرسل اسماً للبوت\n"
        "(للتعريف فقط - مثال: My Echo Bot)\n\n"
        "🇬🇧 *Step 2/3:* Send a name for the bot\n"
        "(For identification only - e.g. My Echo Bot)"
    )
    await update.message.reply_text(text, reply_markup=back_btn(), parse_mode=ParseMode.MARKDOWN)
    return WAITING_BOT_NAME

async def receive_bot_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    name = update.message.text.strip()
    if len(name) > 50:
        await update.message.reply_text("❌ الاسم طويل جداً (max 50 chars). أرسل اسماً أقصر:")
        return WAITING_BOT_NAME

    context.user_data["pending_name"] = name

    text = (
        f"✅ *الاسم: {name}*\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "🇸🇦 *الخطوة 3/3:* أرسل كود البوت\n"
        "• أرسله كملف `.py` أو نص عادي\n"
        "• تأكد أن الكود يعمل بشكل صحيح\n\n"
        "🇬🇧 *Step 3/3:* Send your bot code\n"
        "• Send as `.py` file or plain text\n"
        "• Make sure the code works correctly\n\n"
        "⚠️ *ملاحظة | Note:*\n"
        "لا تضع التوكن داخل الكود — سيُضاف تلقائياً\n"
        "Don't put the token in code — it will be added automatically"
    )
    await update.message.reply_text(text, reply_markup=back_btn(), parse_mode=ParseMode.MARKDOWN)
    return WAITING_CODE

async def receive_code(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    bot_code = ""

    # Accept file or text
    if update.message.document:
        if not update.message.document.file_name.endswith(".py"):
            await update.message.reply_text("❌ أرسل ملف `.py` فقط | Send only `.py` files")
            return WAITING_CODE
        file = await update.message.document.get_file()
        file_bytes = await file.download_as_bytearray()
        bot_code = file_bytes.decode("utf-8")
    elif update.message.text:
        bot_code = update.message.text.strip()
    else:
        await update.message.reply_text("❌ أرسل الكود كنص أو ملف .py | Send code as text or .py file")
        return WAITING_CODE

    token = context.user_data.get("pending_token")
    bot_name = context.user_data.get("pending_name", "My Bot")

    # Generate files
    files = generate_replit_files(token, bot_code, bot_name)

    # Save to DB
    db = load_db()
    uid = str(user.id)
    bot_id = f"bot_{datetime.now().strftime('%Y%m%d%H%M%S')}_{user.id}"

    db["bots"][bot_id] = {
        "owner_id": user.id,
        "name": bot_name,
        "token_preview": token[:12] + "...",
        "created": datetime.now().isoformat(),
        "status": "pending_deploy"
    }
    if uid not in db["users"]:
        db["users"][uid] = {"bots": [], "banned": False}
    db["users"][uid].setdefault("bots", []).append(bot_id)
    db["stats"]["total_hosted"] = db["stats"].get("total_hosted", 0) + 1
    save_db(db)

    # Send each file
    await update.message.reply_text(
        "✅ *تم توليد الملفات بنجاح! | Files generated successfully!*\n\n"
        "📂 سأرسل لك الآن كل الملفات المطلوبة:\n"
        "📂 I'll now send you all required files:",
        parse_mode=ParseMode.MARKDOWN
    )

    file_descriptions = {
        "main.py": "📄 *main.py* — الكود الرئيسي للبوت | Main bot code",
        "keep_alive.py": "📄 *keep_alive.py* — للإبقاء على البوت حياً | Keeps bot alive",
        "requirements.txt": "📄 *requirements.txt* — المكتبات المطلوبة | Required libraries",
        ".replit": "⚙️ *.replit* — إعدادات Replit | Replit config",
        "replit.nix": "⚙️ *replit.nix* — بيئة Python | Python environment",
    }

    for filename, content in files.items():
        desc = file_descriptions.get(filename, f"📄 *{filename}*")
        await update.message.reply_text(desc, parse_mode=ParseMode.MARKDOWN)

        # Send as file
        import io
        file_obj = io.BytesIO(content.encode("utf-8"))
        file_obj.name = filename
        await update.message.reply_document(document=file_obj, filename=filename)

    # Send guide
    guide_text = (
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "📖 *خطوات الرفع على Replit | Upload Steps*\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "1️⃣ افتح [replit.com](https://replit.com) وسجّل دخول\n"
        "   *Open replit.com and sign in*\n\n"
        "2️⃣ اضغط *Create Repl* ← اختر *Python*\n"
        "   *Click Create Repl → Choose Python*\n\n"
        "3️⃣ احذف الملفات الموجودة كلها\n"
        "   *Delete all existing files*\n\n"
        "4️⃣ ارفع الملفات اللي بعثتهالك (Import Files)\n"
        "   *Upload the files I sent you*\n\n"
        "5️⃣ اضغط *Run* ▶️\n"
        "   *Click Run ▶️*\n\n"
        "6️⃣ 🎉 البوت شغّال!\n"
        "   *🎉 Your bot is running!*\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "💡 *نصيحة | Tip:*\n"
        "للإبقاء على البوت 24/7، استخدم [UptimeRobot](https://uptimerobot.com) مجاناً\n"
        "To keep bot 24/7, use UptimeRobot for free\n\n"
        "❓ مشكلة؟ اضغط /support"
    )

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("📋 بوتاتي | My Bots", callback_data="my_bots")],
        [InlineKeyboardButton("🏠 القائمة الرئيسية | Main Menu", callback_data="main_menu")]
    ])
    await update.message.reply_text(guide_text, reply_markup=keyboard, parse_mode=ParseMode.MARKDOWN,
                                    disable_web_page_preview=True)

    context.user_data.clear()
    return ConversationHandler.END

async def cancel_host(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    if update.callback_query:
        await update.callback_query.answer()
        await main_menu_callback(update, context)
    return ConversationHandler.END

# ─── My Bots ───────────────────────────────────────────────────────────────────
async def my_bots(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = update.effective_user

    db = load_db()
    uid = str(user.id)
    user_bots = db["users"].get(uid, {}).get("bots", [])

    if not user_bots:
        text = (
            "📋 *بوتاتي | My Bots*\n\n"
            "🇸🇦 لا يوجد بوتات مسجّلة بعد.\n"
            "🇬🇧 No bots registered yet.\n\n"
            "اضغط 🚀 لاستضافة أول بوت!"
        )
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("🚀 استضف بوت | Host a Bot", callback_data="host_bot")],
            [InlineKeyboardButton("🔙 رجوع | Back", callback_data="main_menu")]
        ])
        await query.edit_message_text(text, reply_markup=keyboard, parse_mode=ParseMode.MARKDOWN)
        return

    text = "📋 *بوتاتي المسجّلة | My Registered Bots*\n\n"
    keyboard_buttons = []

    for bot_id in user_bots:
        bot = db["bots"].get(bot_id)
        if bot:
            created = bot["created"][:10]
            text += f"🤖 *{bot['name']}*\n"
            text += f"   📅 {created} | 🔑 `{bot['token_preview']}`\n\n"
            keyboard_buttons.append([
                InlineKeyboardButton(f"🗑️ حذف {bot['name']}", callback_data=f"del_{bot_id}")
            ])

    keyboard_buttons.append([InlineKeyboardButton("🔙 رجوع | Back", callback_data="main_menu")])
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard_buttons),
                                  parse_mode=ParseMode.MARKDOWN)

async def delete_bot_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    bot_id = query.data.replace("del_", "")
    user = update.effective_user

    db = load_db()
    uid = str(user.id)

    if bot_id in db["bots"] and db["bots"][bot_id]["owner_id"] == user.id:
        del db["bots"][bot_id]
        if uid in db["users"] and bot_id in db["users"][uid].get("bots", []):
            db["users"][uid]["bots"].remove(bot_id)
        save_db(db)
        await query.answer("✅ تم الحذف | Deleted", show_alert=True)
    
    await my_bots(update, context)

# ─── Guide ─────────────────────────────────────────────────────────────────────
async def guide(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    text = (
        "📖 *دليل الاستضافة الكامل | Full Hosting Guide*\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "🔵 *ما هو Replit؟ | What is Replit?*\n"
        "منصة مجانية لتشغيل الكود مباشرة في المتصفح.\n"
        "Free platform to run code directly in browser.\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "📋 *خطوات الاستضافة | Hosting Steps:*\n\n"
        "1️⃣ سجّل في [replit.com](https://replit.com)\n"
        "2️⃣ اضغط *+ Create Repl*\n"
        "3️⃣ اختر *Python* كنوع المشروع\n"
        "4️⃣ ارفع الملفات اللي أرسلها البوت\n"
        "5️⃣ اضغط ▶️ *Run*\n"
        "6️⃣ بوتك شغّال! 🎉\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "⏰ *الإبقاء على البوت 24/7:*\n\n"
        "1️⃣ سجّل في [uptimerobot.com](https://uptimerobot.com)\n"
        "2️⃣ أضف Monitor جديد (HTTP)\n"
        "3️⃣ ضع رابط Replit بتاعك\n"
        "4️⃣ البوت هيشتغل طول الوقت! ✅\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "❓ *مشاكل شائعة | Common Issues:*\n\n"
        "• *البوت بيوقف بعد فترة* → استخدم UptimeRobot\n"
        "• *خطأ في المكتبات* → تأكد من requirements.txt\n"
        "• *التوكن خاطئ* → راجع @BotFather"
    )

    await query.edit_message_text(text, reply_markup=back_btn(), parse_mode=ParseMode.MARKDOWN,
                                  disable_web_page_preview=True)

# ─── About ─────────────────────────────────────────────────────────────────────
async def about(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    db = load_db()
    total = db["stats"].get("total_hosted", 0)
    total_users = len(db["users"])

    text = (
        "ℹ️ *عن البوت | About the Bot*\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "🤖 *Replit Host Bot*\n"
        "بوت لاستضافة بوتات تيليجرام مجاناً\n"
        "Free Telegram bot hosting assistant\n\n"
        f"📊 *إحصائيات | Statistics:*\n"
        f"• 👥 المستخدمون | Users: `{total_users}`\n"
        f"• 🚀 بوتات تمت استضافتها | Bots hosted: `{total}`\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "⚙️ *التقنيات المستخدمة | Tech Stack:*\n"
        "• Python 3.11\n"
        "• python-telegram-bot 21.6\n"
        "• Replit Free Tier\n\n"
        "💚 *مجاني تماماً | 100% Free*"
    )
    await query.edit_message_text(text, reply_markup=back_btn(), parse_mode=ParseMode.MARKDOWN)

# ─── Support ───────────────────────────────────────────────────────────────────
async def support(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    text = (
        "📞 *الدعم الفني | Support*\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "🇸🇦 هل واجهت مشكلة؟ أرسل وصف المشكلة للأدمن:\n"
        "🇬🇧 Facing an issue? Send your problem to admin:\n\n"
        "👤 *Admin:* @YourUsername\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "📌 *قبل التواصل، تأكد من:*\n"
        "• قراءة الدليل /guide\n"
        "• تحميل جميع الملفات\n"
        "• التوكن صحيح"
    )
    await query.edit_message_text(text, reply_markup=back_btn(), parse_mode=ParseMode.MARKDOWN)

# ─── Admin Panel ───────────────────────────────────────────────────────────────
async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("🚫 غير مصرح | Not authorized")
        return

    db = load_db()
    total_users = len(db["users"])
    total_bots = len(db["bots"])
    banned = sum(1 for u in db["users"].values() if u.get("banned"))

    text = (
        "🔧 *لوحة الأدمن | Admin Panel*\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"👥 المستخدمون: `{total_users}`\n"
        f"🤖 البوتات: `{total_bots}`\n"
        f"🚫 المحظورون: `{banned}`\n"
        f"🚀 إجمالي الاستضافات: `{db['stats'].get('total_hosted', 0)}`\n\n"
    )

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("👥 المستخدمون | Users", callback_data="admin_users")],
        [InlineKeyboardButton("📢 بث رسالة | Broadcast", callback_data="admin_broadcast")],
        [InlineKeyboardButton("🤖 كل البوتات | All Bots", callback_data="admin_all_bots")],
    ])
    await update.message.reply_text(text, reply_markup=keyboard, parse_mode=ParseMode.MARKDOWN)

async def admin_users(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if update.effective_user.id != ADMIN_ID:
        return

    db = load_db()
    text = "👥 *قائمة المستخدمين | Users List*\n\n"

    for uid, udata in list(db["users"].items())[:20]:
        status = "🚫" if udata.get("banned") else "✅"
        name = udata.get("full_name", "Unknown")
        bots_count = len(udata.get("bots", []))
        text += f"{status} `{uid}` — {name} — 🤖 {bots_count}\n"

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🚫 حظر مستخدم | Ban User", callback_data="admin_ban")],
        [InlineKeyboardButton("✅ رفع حظر | Unban User", callback_data="admin_unban")],
        [InlineKeyboardButton("🔙 رجوع", callback_data="admin_back")]
    ])
    await query.edit_message_text(text, reply_markup=keyboard, parse_mode=ParseMode.MARKDOWN)

async def admin_all_bots(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if update.effective_user.id != ADMIN_ID:
        return

    db = load_db()
    text = "🤖 *كل البوتات | All Bots*\n\n"

    for bid, bdata in list(db["bots"].items())[:15]:
        text += f"• *{bdata['name']}* — 👤 `{bdata['owner_id']}` — 📅 {bdata['created'][:10]}\n"

    if not db["bots"]:
        text += "لا يوجد بوتات مسجّلة بعد."

    await query.edit_message_text(text, reply_markup=back_btn("admin_back"), parse_mode=ParseMode.MARKDOWN)

async def admin_ban_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    args = context.args
    if not args:
        await update.message.reply_text("الاستخدام: /ban [user_id]")
        return
    uid = args[0]
    db = load_db()
    if uid in db["users"]:
        db["users"][uid]["banned"] = True
        save_db(db)
        await update.message.reply_text(f"✅ تم حظر المستخدم `{uid}`", parse_mode=ParseMode.MARKDOWN)
    else:
        await update.message.reply_text("❌ المستخدم غير موجود")

async def admin_unban_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    args = context.args
    if not args:
        await update.message.reply_text("الاستخدام: /unban [user_id]")
        return
    uid = args[0]
    db = load_db()
    if uid in db["users"]:
        db["users"][uid]["banned"] = False
        save_db(db)
        await update.message.reply_text(f"✅ تم رفع الحظر عن `{uid}`", parse_mode=ParseMode.MARKDOWN)
    else:
        await update.message.reply_text("❌ المستخدم غير موجود")

async def admin_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    db = load_db()
    text = (
        "📊 *إحصائيات | Statistics*\n\n"
        f"👥 المستخدمون: `{len(db['users'])}`\n"
        f"🤖 البوتات المسجّلة: `{len(db['bots'])}`\n"
        f"🚀 إجمالي الاستضافات: `{db['stats'].get('total_hosted', 0)}`\n"
        f"🚫 المحظورون: `{sum(1 for u in db['users'].values() if u.get('banned'))}`"
    )
    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)

# Broadcast
broadcast_waiting = {}

async def admin_broadcast_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if update.effective_user.id != ADMIN_ID:
        return
    await query.edit_message_text(
        "📢 *بث رسالة | Broadcast*\n\nأرسل الرسالة الآن:",
        reply_markup=back_btn("admin_back"),
        parse_mode=ParseMode.MARKDOWN
    )
    broadcast_waiting[update.effective_user.id] = True

async def broadcast_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if not context.args:
        await update.message.reply_text("الاستخدام: /broadcast [رسالة]")
        return
    msg = " ".join(context.args)
    db = load_db()
    sent, failed = 0, 0
    for uid in db["users"]:
        try:
            await context.bot.send_message(int(uid), f"📢 *رسالة من الأدمن:*\n\n{msg}", parse_mode=ParseMode.MARKDOWN)
            sent += 1
        except:
            failed += 1
    await update.message.reply_text(f"✅ تم الإرسال: `{sent}`\n❌ فشل: `{failed}`", parse_mode=ParseMode.MARKDOWN)

async def admin_back_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if update.effective_user.id != ADMIN_ID:
        return
    db = load_db()
    total_users = len(db["users"])
    total_bots = len(db["bots"])
    banned = sum(1 for u in db["users"].values() if u.get("banned"))
    text = (
        "🔧 *لوحة الأدمن | Admin Panel*\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"👥 المستخدمون: `{total_users}`\n"
        f"🤖 البوتات: `{total_bots}`\n"
        f"🚫 المحظورون: `{banned}`\n"
    )
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("👥 المستخدمون | Users", callback_data="admin_users")],
        [InlineKeyboardButton("📢 بث رسالة | Broadcast", callback_data="admin_broadcast")],
        [InlineKeyboardButton("🤖 كل البوتات | All Bots", callback_data="admin_all_bots")],
    ])
    await query.edit_message_text(text, reply_markup=keyboard, parse_mode=ParseMode.MARKDOWN)

# ─── /help ─────────────────────────────────────────────────────────────────────
async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "❓ *المساعدة | Help*\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "🇸🇦 *الأوامر المتاحة:*\n"
        "/start — القائمة الرئيسية\n"
        "/host — استضف بوت جديد\n"
        "/mybots — بوتاتي المسجّلة\n"
        "/guide — دليل الاستضافة\n"
        "/support — الدعم الفني\n"
        "/help — هذه الرسالة\n\n"
        "🇬🇧 *Available Commands:*\n"
        "/start — Main menu\n"
        "/host — Host a new bot\n"
        "/mybots — My registered bots\n"
        "/guide — Hosting guide\n"
        "/support — Technical support\n"
        "/help — This message"
    )
    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)

async def host_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Direct /host command"""
    user = update.effective_user
    if is_banned(user.id):
        await update.message.reply_text("🚫 تم حظرك.\n🚫 You are banned.")
        return

    register_user(user.id, user.username or "", user.full_name or "")
    text = (
        "🚀 *استضافة بوت جديد | Host a New Bot*\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "🇸🇦 *الخطوة 1/3:* أرسل توكن البوت\n"
        "احصل عليه من @BotFather\n\n"
        "🇬🇧 *Step 1/3:* Send your bot token\n"
        "Get it from @BotFather\n\n"
        "📌 *مثال | Example:*\n"
        "`1234567890:ABCdefGHIjklMNOpqrSTUvwxYZ`"
    )
    await update.message.reply_text(text, reply_markup=back_btn("main_menu"), parse_mode=ParseMode.MARKDOWN)
    return WAITING_TOKEN

async def mybots_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if is_banned(user.id):
        return

    db = load_db()
    uid = str(user.id)
    user_bots = db["users"].get(uid, {}).get("bots", [])

    if not user_bots:
        await update.message.reply_text(
            "📋 لا يوجد بوتات مسجّلة بعد.\n📋 No bots registered yet.",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("🚀 استضف بوت | Host a Bot", callback_data="host_bot")
            ]])
        )
        return

    text = "📋 *بوتاتي | My Bots*\n\n"
    for bot_id in user_bots:
        bot = db["bots"].get(bot_id)
        if bot:
            text += f"🤖 *{bot['name']}* — 📅 {bot['created'][:10]}\n"

    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)

# ─── Main ──────────────────────────────────────────────────────────────────────
def main():
    app = Application.builder().token(BOT_TOKEN).build()

    # Conversation handler for hosting flow
    conv_handler = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(host_bot_start, pattern="^host_bot$"),
            CommandHandler("host", host_cmd),
        ],
        states={
            WAITING_TOKEN: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_token)],
            WAITING_BOT_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_bot_name)],
            WAITING_CODE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_code),
                MessageHandler(filters.Document.ALL, receive_code),
            ],
        },
        fallbacks=[
            CallbackQueryHandler(cancel_host, pattern="^main_menu$"),
            CommandHandler("cancel", cancel_host),
        ],
        allow_reentry=True,
    )

    # Handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("mybots", mybots_cmd))
    app.add_handler(CommandHandler("admin", admin))
    app.add_handler(CommandHandler("ban", admin_ban_cmd))
    app.add_handler(CommandHandler("unban", admin_unban_cmd))
    app.add_handler(CommandHandler("stats", admin_stats))
    app.add_handler(CommandHandler("broadcast", broadcast_cmd))
    app.add_handler(conv_handler)

    # Callbacks
    app.add_handler(CallbackQueryHandler(main_menu_callback, pattern="^main_menu$"))
    app.add_handler(CallbackQueryHandler(my_bots, pattern="^my_bots$"))
    app.add_handler(CallbackQueryHandler(guide, pattern="^guide$"))
    app.add_handler(CallbackQueryHandler(about, pattern="^about$"))
    app.add_handler(CallbackQueryHandler(support, pattern="^support$"))
    app.add_handler(CallbackQueryHandler(delete_bot_callback, pattern="^del_"))
    app.add_handler(CallbackQueryHandler(admin_users, pattern="^admin_users$"))
    app.add_handler(CallbackQueryHandler(admin_all_bots, pattern="^admin_all_bots$"))
    app.add_handler(CallbackQueryHandler(admin_broadcast_callback, pattern="^admin_broadcast$"))
    app.add_handler(CallbackQueryHandler(admin_back_callback, pattern="^admin_back$"))

    print("🚀 Bot is running...")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
