"""
Message handler for Pyrogram userbot
"""
import asyncio
import httpx
from typing import List
from io import BytesIO
from pyrogram import Client
from pyrogram.types import Message, InputMediaPhoto
from pyrogram.enums import ChatAction

from ai.openai_client import ai_client
from ai.functions import function_executor
from ai.rag import rag
from handlers.conversation import conversation_manager
from database.supabase_client import db
from utils.formatters import (
    format_complex_brief,
    format_complex_detailed,
    format_layout_caption,
    split_message
)
from utils.logger import logger
from utils.error_handler import async_retry, handle_bot_error
from config.settings import config


class MessageHandler:
    """Handle incoming messages and orchestrate responses"""
    
    def __init__(self, app: Client):
        self.app = app
        self.http_client = httpx.AsyncClient(timeout=30.0)
        # Build quick lookup for district aliases
        self._district_alias_map = self._build_district_alias_map()

    def _build_district_alias_map(self) -> dict:
        mapping = {}
        try:
            for canonical, aliases in rag.district_aliases.items():
                mapping[canonical.lower()] = canonical
                for a in aliases:
                    mapping[a.lower()] = canonical
        except Exception:
            pass
        return mapping

    def _extract_district_from_text(self, text: str) -> str:
        text_l = (text or "").lower()
        # Direct match on any alias substring
        for alias_l, canonical in self._district_alias_map.items():
            if alias_l and alias_l in text_l:
                return canonical
        return ""
    
    async def send_typing(self, chat_id: int):
        """Send typing action"""
        try:
            await self.app.send_chat_action(chat_id, ChatAction.TYPING)
        except Exception:
            pass
    
    async def download_image(self, url: str) -> BytesIO:
        """Download image from URL"""
        response = await self.http_client.get(url)
        response.raise_for_status()
        return BytesIO(response.content)
    
    async def send_text(self, chat_id: int, text: str):
        """Send text message, splitting if too long"""
        await self.send_typing(chat_id)
        chunks = split_message(text)
        for chunk in chunks:
            await self.app.send_message(chat_id, chunk)
            if len(chunks) > 1:
                await asyncio.sleep(1)
    
    @async_retry(max_attempts=3, delay=1.0)
    async def send_complex_renders(self, chat_id: int, complex_id: int, caption: str = None):
        """Send render images for a complex with optional caption"""
        await self.send_typing(chat_id)
        renders = db.get_renders(complex_id)
        
        if not renders:
            await self.send_text(chat_id, "📸 Нет изображений для этого комплекса")
            return
        
        # Limit number of renders
        renders = renders[:config.MAX_RENDERS_PER_COMPLEX]
        
        # Telegram caption limit is 1024 characters
        if caption and len(caption) > 1000:
            # If caption too long, send it separately
            caption_to_send = None
            send_caption_separately = True
        else:
            caption_to_send = caption
            send_caption_separately = False
        
        try:
            if len(renders) == 1:
                # Download and send single photo with caption
                photo_data = await self.download_image(renders[0]["file_url"])
                await self.app.send_photo(chat_id, photo_data, caption=caption_to_send)
            else:
                # Download all photos for media group
                media_group = []
                for idx, render in enumerate(renders):
                    photo_data = await self.download_image(render["file_url"])
                    # Add caption only to first photo if short enough
                    if idx == 0 and caption_to_send:
                        media_group.append(InputMediaPhoto(photo_data, caption=caption_to_send))
                    else:
                        media_group.append(InputMediaPhoto(photo_data))
                
                await self.app.send_media_group(chat_id, media_group)
            
            # Send caption separately if it was too long
            if send_caption_separately and caption:
                await asyncio.sleep(1)
                await self.send_text(chat_id, caption)
            
            logger.media_sent(chat_id, "renders", len(renders))
            
        except Exception as e:
            logger.error(f"Failed to send renders: {e}")
            # Fallback: send caption as text first, then URLs
            if caption:
                await self.send_text(chat_id, caption)
                await asyncio.sleep(1)
    
    async def send_complex_brief(self, chat_id: int, complex_id: int):
        """Send brief info about complex with optional single cover render"""
        complex = db.get_complex_by_id(complex_id)
        if not complex:
            return
        caption = format_complex_brief(complex)
        # Only text brief here; media will be sent via the single tool when AI requests
        await self.send_text(chat_id, caption)
    
    async def send_complex_batch(self, chat_id: int, complex_ids: List[int]):
        """Send a batch of complexes"""
        complexes_info = []
        
        for complex_id in complex_ids:
            await self.send_complex_brief(chat_id, complex_id)
            
            # Collect info about sent complex for context
            complex = db.get_complex_by_id(complex_id)
            if complex:
                complexes_info.append({
                    "id": complex_id,
                    "name": complex.get("caption", "")[:100],
                    "district": complex.get("district", "")
                })
            
            await asyncio.sleep(3)
        
        # Return info about what was sent for AI context
        return complexes_info
    
    async def send_complex_details(self, chat_id: int, complex_id: int):
        """Send detailed info about complex including layouts"""
        await self.send_typing(chat_id)
        data = conversation_manager.get_complex_for_display(chat_id, complex_id)
        
        complex = data["complex"]
        renders = data["renders"]
        layouts = data["layouts"]
        
        if not complex:
            await self.send_text(chat_id, "❌ Комплекс не найден")
            return
        
        # Format detailed caption
        caption = format_complex_detailed(complex, layouts)
        
        # Send renders with detailed caption on first photo
        await self.send_complex_renders(chat_id, complex_id, caption=caption)
        await asyncio.sleep(2)
        
        # Send layouts
        if layouts:
            await self.send_text(chat_id, "📐 **Доступные планировки:**")
            await asyncio.sleep(1)
            
            # Get complex caption for price extraction
            complex_caption = complex.get("caption", "")
            
            for layout in layouts:
                await self.send_typing(chat_id)
                
                # Calculate layout caption with prices from complex info
                layout_caption = format_layout_caption(
                    layout["area"],
                    complex_caption=complex_caption
                )
                
                try:
                    # Download and send layout photo
                    photo_data = await self.download_image(layout["file_url"])
                    await self.app.send_photo(
                        chat_id,
                        photo_data,
                        caption=layout_caption
                    )
                except Exception as e:
                    logger.error(f"Failed to send layout: {e}")
                    await self.send_text(chat_id, f"{layout_caption}\n{layout['file_url']}")
                
                await asyncio.sleep(2)
        
        logger.info(f"✅ Sent detailed info for complex {complex_id}")
    
    async def process_function_call(self, user_id: int, chat_id: int, function_call: dict):
        """Process single supported function call from AI"""
        function_name = function_call["name"]
        arguments = function_call["arguments"]
        
        logger.function_call(user_id, function_name, arguments)
        await self.send_typing(chat_id)
        
        # Only one function remains: fetch_complex_media
        if function_name == "fetch_complex_media":
            complex_id = int(arguments.get("complex_id"))
            include_renders = bool(arguments.get("include_renders", True))
            include_layouts = bool(arguments.get("include_layouts", True))
            
            # Send renders and/or layouts as requested
            if include_renders:
                await self.send_complex_renders(chat_id, complex_id)
            if include_layouts:
                # Fetch layouts directly from DB to avoid extra state
                complex_obj = db.get_complex_by_id(complex_id)
                layouts = db.get_layouts(complex_id)
                if layouts:
                    complex_caption = complex_obj.get("caption", "") if complex_obj else ""
                    for layout in layouts:
                        try:
                            photo_data = await self.download_image(layout["file_url"])
                            layout_caption = format_layout_caption(layout.get("area"), complex_caption=complex_caption)
                            await self.app.send_photo(chat_id, photo_data, caption=layout_caption)
                            await asyncio.sleep(1)
                        except Exception as e:
                            logger.error(f"Failed to send layout: {e}")
                            await self.send_text(chat_id, layout.get("file_url", ""))
            
            # Build and attach function result context
            result = function_executor.execute(function_name, {
                "complex_id": complex_id,
                "include_renders": include_renders,
                "include_layouts": include_layouts
            })
            ai_client.add_function_result(user_id, function_name, result)
        else:
            # Unknown function; ignore gracefully
            logger.warning(f"Unknown function requested by AI: {function_name}")
        
        await self.send_typing(chat_id)
        response = ai_client.continue_after_function(user_id)
        if response and response.strip():
            await self.send_text(chat_id, response)
        else:
            logger.warning(f"AI returned empty response after function call for user {user_id}")
    
    async def handle_message(self, message: Message):
        """Main message handler"""
        user_id = message.from_user.id
        chat_id = message.chat.id
        text = message.text or ""
        
        try:
            # Commands
            if text.startswith("/"):
                if text in ["/start", "/search"]:
                    ai_client.reset_conversation(user_id)
                    logger.user_action(user_id, "Started new search")
                    await self.send_text(chat_id, "Здравствуйте! Расскажите, пожалуйста: в каком районе ищете и бюджет?")
                    return
                elif text == "/reset":
                    ai_client.reset_conversation(user_id)
                    logger.user_action(user_id, "Reset conversation")
                    await self.send_text(chat_id, "✅ Разговор сброшен")
                    return
            
            logger.user_action(user_id, f"Message: {text[:50]}...")
            
            # Show typing while AI thinks
            await self.send_typing(chat_id)
            
            # Get AI response
            response = ai_client.get_response(user_id, text)
            
            if response["requires_action"]:
                # AI wants to call a function
                await self.process_function_call(
                    user_id,
                    chat_id,
                    response["function_call"]
                )
            else:
                # Regular text response
                message_text = response["message"]
                
                # Check if message is empty or None
                if not message_text or not message_text.strip():
                    logger.warning(f"AI returned empty message for user {user_id}")
                    # Fallback: if district mentioned, proactively show 1–2 options
                    district = self._extract_district_from_text(text)
                    if district:
                        complexes = db.search_complexes(district=district)
                        if complexes:
                            top = complexes[:2]
                            for c in top:
                                await self.send_complex_brief(chat_id, c.get("id_complex"))
                                await asyncio.sleep(1)
                            await self.send_text(chat_id, "Могу отправить фото и планировки. Напишите: ‘покажи медиа’ и номер варианта, или уточните критерии.")
                            return
                        else:
                            await self.send_text(chat_id, f"По району {district} пока нет вариантов. Посмотреть соседние районы (Яшнабад, Юнусабад)?")
                            return
                    # Generic fallback
                    await self.send_text(chat_id, "Уточните, пожалуйста, район, бюджет (USD) и желаемую площадь (м²) — предложу варианты.")
                    return
                
                await self.send_text(chat_id, message_text)
                
        except Exception as e:
            error_message = handle_bot_error(e)
            await self.send_text(chat_id, error_message)