import os
import requests
import time
from dotenv import load_dotenv

# Env dosyasından TELEGRAM_BOT_TOKEN değerini okur
load_dotenv()
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

if not BOT_TOKEN:
    print("❌ ERROR: TELEGRAM_BOT_TOKEN not found in .env file.")
    print("Please add it like this: TELEGRAM_BOT_TOKEN=your_token_here")
    exit(1)

def get_updates():
    """
    Fetches the latest messages sent to the bot using Telegram's getUpdates method.
    """
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/getUpdates"
    try:
        response = requests.get(url)
        data = response.json()
        
        if not data.get("ok"):
            print("❌ Telegram API Error:")
            print(data)
            return None
            
        return data.get("result", [])
    except Exception as e:
        print(f"❌ Connection Error: {e}")
        return None

def main():
    print("🤖 Checking if the bot has received any messages...")
    print("💡 Did you send a message to the bot? (Try sending '/start' or 'hi' to the bot now)")
    print("⏳ Waiting for messages... (Will check for 60 seconds)")
    
    for i in range(12):  # 12 * 5 = 60 seconds
        updates = get_updates()
        
        if updates:
            # If there is at least one message, read the last one
            last_message = updates[-1].get("message", {})
            chat = last_message.get("chat", {})
            chat_id = chat.get("id")
            username = chat.get("username", "Unknown")
            
            if chat_id:
                print("\n✅ SUCCESS! Target Chat ID Found!")
                print("="*40)
                print(f"👤 Username: @{username}")
                print(f"🆔 Chat ID   : {chat_id}")
                print("="*40)
                print("\n📌 What should you do next?")
                print(f"1. Open your .env file")
                print(f"2. Add or update this line:\n   TELEGRAM_CHAT_ID={chat_id}")
                print("3. Restart n8n container to apply the changes (docker compose down && docker compose up -d)")
                return
        
        time.sleep(5)
        print(".", end="", flush=True)

    print("\n\n⚠️ No messages detected.")
    print("1. Please open your Telegram app.")
    print("2. Search for your bot and send it a message (like 'hello').")
    print("3. Run this script again.")

if __name__ == "__main__":
    main()
