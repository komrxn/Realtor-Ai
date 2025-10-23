"""
Error handling and retry utilities
"""
import asyncio
import functools
from typing import Callable, Any
from utils.logger import logger


def async_retry(max_attempts: int = 3, delay: float = 1.0):
    """
    Decorator for retrying async functions
    
    Args:
        max_attempts: Maximum number of retry attempts
        delay: Delay between retries in seconds
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            last_exception = None
            
            for attempt in range(1, max_attempts + 1):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    logger.warning(
                        f"Attempt {attempt}/{max_attempts} failed for {func.__name__}: {str(e)}"
                    )
                    
                    if attempt < max_attempts:
                        await asyncio.sleep(delay * attempt)
                    else:
                        logger.error(
                            f"All {max_attempts} attempts failed for {func.__name__}"
                        )
            
            raise last_exception
        
        return wrapper
    return decorator


class BotError(Exception):
    """Base exception for bot errors"""
    def __init__(self, message: str, user_message: str = None):
        self.message = message
        self.user_message = user_message or "Произошла ошибка. Попробуйте позже."
        super().__init__(self.message)


class DatabaseError(BotError):
    """Database related errors"""
    def __init__(self, message: str):
        super().__init__(
            message,
            "Ошибка при работе с базой данных. Попробуйте позже."
        )


class AIError(BotError):
    """AI service related errors"""
    def __init__(self, message: str):
        super().__init__(
            message,
            "Ошибка AI сервиса. Попробуйте переформулировать запрос."
        )


class MediaError(BotError):
    """Media handling errors"""
    def __init__(self, message: str):
        super().__init__(
            message,
            "Не удалось загрузить медиа файлы. Попробуйте позже."
        )


def handle_bot_error(error: Exception) -> str:
    """
    Handle bot errors and return user-friendly message
    
    Args:
        error: Exception that occurred
    
    Returns:
        User-friendly error message
    """
    if isinstance(error, BotError):
        logger.error(f"Bot error: {error.message}")
        return error.user_message
    
    # Handle common exceptions
    error_type = type(error).__name__
    error_message = str(error)
    
    logger.error(f"Unexpected error ({error_type}): {error_message}")
    
    # User-friendly messages for common errors
    if "timeout" in error_message.lower():
        return "⏱️ Превышено время ожидания. Попробуйте еще раз."
    
    if "connection" in error_message.lower():
        return "🔌 Проблема с подключением. Проверьте интернет."
    
    if "rate limit" in error_message.lower():
        return "⚠️ Слишком много запросов. Подождите немного."
    
    # Default error message
    return "❌ Произошла ошибка. Попробуйте /reset или обратитесь к @komrxn"