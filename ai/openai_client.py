"""
OpenAI client with function calling support and conversation history persistence
"""
from typing import List, Dict, Optional
import json
from openai import OpenAI
from config.settings import config
from config.prompts import SYSTEM_PROMPT, FUNCTIONS
from ai.rag import rag
from utils.redis_client import redis_client
from database.supabase_client import db


class AIClient:
    """OpenAI client for conversation management"""
    
    def __init__(self):
        self.client = OpenAI(api_key=config.OPENAI_API_KEY)
        self.conversations: Dict[int, List[Dict]] = {}  # user_id -> messages
    
    def _init_conversation(self, user_id: int):
        """Initialize conversation history for user"""
        if user_id in self.conversations:
            return
        # Try Redis
        if config.REDIS_ENABLED:
            key = f"conv:{user_id}"
            data = redis_client.get_json(key)
            if data:
                self.conversations[user_id] = data
                return
        # Fallback to new system conversation
        self.conversations[user_id] = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]
    
    def add_user_message(self, user_id: int, message: str):
        """Add user message to conversation history"""
        self._init_conversation(user_id)
        self.conversations[user_id].append({
            "role": "user",
            "content": message
        })
        self._persist(user_id)
    
    def add_assistant_message(self, user_id: int, message: str):
        """Add assistant message to conversation history"""
        self._init_conversation(user_id)
        self.conversations[user_id].append({
            "role": "assistant",
            "content": message
        })
        self._persist(user_id)
    
    def _is_model_supports_functions(self) -> bool:
        """Check if model supports function calling"""
        # o1 models don't support functions or system messages
        return not config.MODEL.startswith('o1')
    
    def get_response(self, user_id: int, user_message: str) -> Dict:
        """
        Get AI response with function calling support
        Returns: {
            "message": str,
            "function_call": Optional[Dict],
            "requires_action": bool
        }
        """
        self.add_user_message(user_id, user_message)

        # Inject RAG context so the model "knows" the database
        rag_context = rag.get_context_for_query(user_message, max_complexes=config.TOP_K_RESULTS)
        if rag_context and rag_context.strip():
            # Add as a user message to keep compatibility with models that do not
            # support system/tool roles while keeping the instruction implicit.
            self.conversations[user_id].append({
                "role": "user",
                "content": f"[База данных — внутренний контекст, НЕ показывать ID клиенту]:\n{rag_context}"
            })
        
        # Prepare API call parameters
        api_params = {
            "model": config.MODEL,
            "messages": self.conversations[user_id],
            "max_completion_tokens": config.MAX_COMPLETION_TOKENS
        }
        
        # Add functions only if model supports them
        if self._is_model_supports_functions():
            api_params["functions"] = FUNCTIONS
            api_params["function_call"] = "auto"
        
        response = self.client.chat.completions.create(**api_params)
        
        message = response.choices[0].message
        
        # Check if function was called (only for models that support it)
        if self._is_model_supports_functions() and message.function_call:
            return {
                "message": None,
                "function_call": {
                    "name": message.function_call.name,
                    "arguments": json.loads(message.function_call.arguments)
                },
                "requires_action": True
            }
        
        # Regular text response
        assistant_message = message.content or ""
        if not assistant_message.strip():
            # Safe fallback when model returns empty content
            assistant_message = "Уточните, пожалуйста, район, бюджет (USD) и желаемую площадь (м²) — предложу варианты."
        self.add_assistant_message(user_id, assistant_message)
        
        return {
            "message": assistant_message,
            "function_call": None,
            "requires_action": False
        }
    
    def add_function_result(self, user_id: int, function_name: str, result: str):
        """Add function execution result summary to conversation as implicit context"""
        self.conversations[user_id].append({
            "role": "user",
            "content": f"[Система: результат функции {function_name}]\n{result}\n\nПродолжай диалог, учитывая, что эти медиа уже отправлены клиенту."
        })
        self._persist(user_id)
    
    def continue_after_function(self, user_id: int) -> str:
        """Get AI response after function execution"""
        api_params = {
            "model": config.MODEL,
            "messages": self.conversations[user_id],
            "max_completion_tokens": config.MAX_COMPLETION_TOKENS
        }
        
        response = self.client.chat.completions.create(**api_params)
        
        assistant_message = response.choices[0].message.content
        self.add_assistant_message(user_id, assistant_message)
        
        return assistant_message
    
    def reset_conversation(self, user_id: int):
        """Reset conversation for user"""
        if user_id in self.conversations:
            self.conversations[user_id] = [
                {"role": "system", "content": SYSTEM_PROMPT}
            ]
        if config.REDIS_ENABLED:
            redis_client.delete(f"conv:{user_id}")
    
    def get_conversation_length(self, user_id: int) -> int:
        """Get number of messages in conversation"""
        return len(self.conversations.get(user_id, []))
    
    def get_full_context(self, user_id: int) -> str:
        """Get full conversation context for debugging"""
        if user_id not in self.conversations:
            return ""
        
        context = []
        for msg in self.conversations[user_id]:
            role = msg.get("role", "unknown")
            content = msg.get("content", "")[:100]
            context.append(f"{role}: {content}")
        
        return "\n".join(context)

    def _persist(self, user_id: int):
        """Persist conversation to Redis if enabled"""
        if config.REDIS_ENABLED:
            redis_client.set_json(f"conv:{user_id}", self.conversations[user_id], ex_seconds=60*60*12)


# Singleton instance
ai_client = AIClient()