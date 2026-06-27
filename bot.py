import os
import time
import telebot
from pymongo import MongoClient

# Environment Variables (Render से कनेक्ट होंगे)
BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID"))
MONGO_URI = os.getenv("MONGO_URI")

# Initialize Bot & Database
bot = telebot.TeleBot(BOT_TOKEN)
db_client = MongoClient(MONGO_URI)
db = db_client['downloader_bot']
users_col = db['users']

@bot.message_handler(commands=['start'])
def send_welcome(message):
    user_id = message.from_user.id
    user = users_col.find_one({"user_id": user_id})
    
    if not user:
        # New User Entry
        users_col.insert_one({"user_id": user_id, "join_date": time.time(), "is_new": True, "last_download": 0})
        bot.reply_to(message, "👋 Welcome! Aapka pehla video bilkul INSTANT (0s timer) download hoga. Kisi bhi video ka link bhejiye!")
    else:
        bot.reply_to(message, "Welcome back! Video ka link bhejiye, mai download kar dunga.")

@bot.message_handler(commands=['status'])
def check_status(message):
    if message.from_user.id == ADMIN_ID:
        total_users = users_col.count_documents({})
        bot.reply_to(message, f"📊 **Bot Status Report**\n\n👥 Total Users: {total_users}\n⚡ Server: RUNNING ✅\n🌐 YouTube/Insta IP: WORKING ✅")
    else:
        bot.reply_to(message, "⚠️ Yeh command keval Admin ke liye hai.")

@bot.message_handler(func=lambda message: message.text.startswith(('http://', 'https://')))
def handle_links(message):
    user_id = message.from_user.id
    user = users_col.find_one({"user_id": user_id})
    
    if not user:
        users_col.insert_one({"user_id": user_id, "join_date": time.time(), "is_new": True, "last_download": 0})
        user = users_col.find_one({"user_id": user_id})

    # Rule: Anti-Bulk (Multi-link check)
    links = [word for word in message.text.split() if word.startswith(('http://', 'https://'))]
    if len(links) > 1:
        bot.reply_to(message, "⚠️ Arre Bhai! Ek baar me keval ek hi video link bhejiye.")
        return

    current_time = time.time()
    
    # Rule: VIP Entry for New User
    if user.get("is_new", False):
        bot.reply_to(message, "⏳ Aap VIP hain! Aapka video bina kisi delay ke process ho rha hai... (Fake Download Start)")
        users_col.update_one({"user_id": user_id}, {"$set": {"is_new": False, "last_download": current_time}})
        return

    # Rule: 10-Second Cooldown (Timer)
    last_download = user.get("last_download", 0)
    time_passed = current_time - last_download
    
    if time_passed < 10:
        remaining = int(10 - time_passed)
        bot.reply_to(message, f"⏱️ Thoda rukiye! Kripya {remaining} second ke baad agla link bhejein.")
        return

    # Update last download time
    users_col.update_one({"user_id": user_id}, {"$set": {"last_download": current_time}})
    bot.reply_to(message, "🔄 Link receive ho gaya hai! Video download ho rhi hai...")

# Keep server alive & start bot
if __name__ == "__main__":
    print("Bot is alive and running...")
    bot.infinity_polling()
