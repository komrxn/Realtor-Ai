"""
AI Real Estate Bot - Main Entry Point
Userbot powered by Pyrogram + OpenAI + RAG
"""
import asyncio
import threading
from pyrogram import Client, filters
from pyrogram.types import Message

from config.settings import config
from handlers.message_handler import MessageHandler
from ai.rag import rag
from utils.logger import logger


class RealEstateBot:
    """Main bot class"""
    
    def __init__(self):
        self.app = Client(
            config.SESSION_NAME,
            api_id=config.API_ID,
            api_hash=config.API_HASH
        )
        self.handler = MessageHandler(self.app)
        self.setup_handlers()
    
    def setup_handlers(self):
        """Setup message handlers"""
        
        @self.app.on_message(filters.text & filters.private)
        async def message_handler(client: Client, message: Message):
            """Handle all text messages in private chats"""
            try:
                await self.handler.handle_message(message)
            except Exception as e:
                logger.error(f"Critical error handling message: {e}")
                await message.reply_text(
                    "Произошла ошибка. Пожалуйста, попробуйте снова или используйте /reset"
                )
    
    def index_database(self):
        """Index database for RAG in background thread"""
        logger.info("📚 Indexing database for RAG...")
        rag.index_database()
        logger.info("✅ Database indexed!")
    
    def run(self):
        """Run the bot"""
        logger.info("🚀 AI Real Estate Bot starting...")
        
        # Start indexing in background thread
        indexing_thread = threading.Thread(target=self.index_database, daemon=True)
        indexing_thread.start()
        
        logger.info("✅ Bot ready!")
        
        # Run bot (this handles the event loop internally)
        self.app.run()


if __name__ == "__main__":
    try:
        bot = RealEstateBot()
        bot.run()
    except KeyboardInterrupt:
        logger.info("🛑 Bot stopped by user")
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")