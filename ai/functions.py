"""
Single media fetch executor used by AI tool calling
"""
from typing import Dict
from database.supabase_client import db


class FunctionExecutor:
    """Execute single fetch_complex_media function"""
    
    @staticmethod
    def fetch_complex_media(
        complex_id: int,
        include_renders: bool = True,
        include_layouts: bool = True
    ) -> str:
        complex_obj = db.get_complex_by_id(complex_id)
        if not complex_obj:
            return "Комплекс не найден. Медиа не отправлены."
        
        # Build a short internal summary for AI context only
        parts = []
        if include_renders:
            renders = db.get_renders(complex_id)
            parts.append(f"Рендеров: {len(renders)}")
        if include_layouts:
            layouts = db.get_layouts(complex_id)
            parts.append(f"Планировок: {len(layouts)}")
        district = complex_obj.get("district", "не указан")
        caption_short = (complex_obj.get("caption", "") or "").strip()[:120]
        return f"Комплекс ({district}). {', '.join(parts)}. Описание: {caption_short}"
    
    @classmethod
    def execute(cls, function_name: str, arguments: Dict) -> str:
        if function_name == "fetch_complex_media":
            return cls.fetch_complex_media(**arguments)
        return f"Unknown function: {function_name}"


# Singleton instance
function_executor = FunctionExecutor()