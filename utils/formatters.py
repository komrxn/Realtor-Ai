"""
Formatters for message presentation
"""
from typing import Dict, List, Optional, Tuple
import re


def summarize_caption(caption: str, max_length: int = 500) -> str:
    """
    Create a concise summary of complex caption
    Extracts key information: prices, areas, terms
    """
    if not caption or len(caption) < 100:
        return caption
    
    summary_parts = []
    lines = caption.split('\n')
    
    # Extract key sections
    for line in lines:
        line = line.strip()
        
        # Key information to include
        if any(keyword in line.lower() for keyword in [
            'цена', 'price', 'narx',
            'рассрочка', 'installment', 'bo\'lib',
            'площадь', 'area', 'maydoni',
            '100%', 'мес', 'месяц',
            'первый', 'взнос', 'down',
            'этажный', 'блок', 'block',
            'паркинг', 'parking', 'infilatrator'
        ]):
            summary_parts.append(line)
    
    # If we got key info, use it
    if summary_parts:
        summary = '\n'.join(summary_parts[:10])  # Limit to 10 key lines
    else:
        # Fallback: take first few sentences
        sentences = re.split(r'[.!?]\s+', caption)
        summary = '. '.join(sentences[:3])
        if len(sentences) > 3:
            summary += "..."
    
    # Ensure it's not too long
    if len(summary) > max_length:
        summary = summary[:max_length].rsplit(' ', 1)[0] + "..."
    
    return summary


def extract_pricing_from_caption(caption: str) -> Dict[str, any]:
    """
    Extract pricing information from complex caption
    
    Returns dict with:
        - price_cash: Price per sqm for 100% payment
        - price_installment: Price per sqm for installment
        - has_installment: Whether installment is available
        - installment_terms: Terms of installment if available
    """
    result = {
        "price_cash": None,
        "price_installment": None,
        "has_installment": False,
        "installment_terms": None
    }
    
    if not caption:
        return result
    
    caption_lower = caption.lower()
    
    # Check for installment availability
    if "рассрочк" in caption_lower or "bo'lib" in caption_lower:
        result["has_installment"] = True
    
    # Extract cash price (100% payment)
    cash_patterns = [
        r'при\s+100%\s+оплате[^\d]*\$?\s*(\d+)',
        r'наличны[ми]*[^\d]*\$?\s*(\d+)',
        r'цена\s+за\s+м²[^\d]*\$?\s*(\d+)',
    ]
    
    for pattern in cash_patterns:
        match = re.search(pattern, caption_lower)
        if match:
            result["price_cash"] = int(match.group(1))
            break
    
    # Extract installment price
    installment_patterns = [
        r'в\s+рассрочку[^\d]*\$?\s*(\d+)',
        r'рассрочка[^\d]*\$?\s*(\d+)',
    ]
    
    for pattern in installment_patterns:
        match = re.search(pattern, caption_lower)
        if match:
            result["price_installment"] = int(match.group(1))
            break
    
    # Extract installment terms
    terms_patterns = [
        r'рассрочка.*?(\d+\s*(?:год|лет|месяц))',
        r'на\s+срок.*?(\d+\s*(?:год|лет|месяц))',
    ]
    
    for pattern in terms_patterns:
        match = re.search(pattern, caption_lower)
        if match:
            result["installment_terms"] = match.group(1)
            break
    
    return result


def format_complex_brief(complex: Dict) -> str:
    """
    Format complex information briefly for list view
    """
    district = complex.get('district', 'Район не указан')
    caption = complex.get('caption', 'Описание отсутствует')
    # Summarize long caption
    if len(caption) > 150:
        caption = summarize_caption(caption, max_length=150)
    
    # Do not expose internal IDs to users
    return f"""🏢 {district}
📝 {caption}""".strip()


def format_complex_detailed(complex: Dict, layouts: List[Dict]) -> str:
    """
    Format detailed complex information
    """
    district = complex.get('district', 'не указан')
    caption = complex.get('caption', 'Описание отсутствует')
    
    # Summarize caption if too long
    if len(caption) > 800:
        caption = summarize_caption(caption, max_length=800)
    
    text = f"""🏢 **Жилой комплекс**
📍 Район: {district}

📝 **Описание:**
{caption}""".strip()
    
    if layouts:
        areas = sorted(set(l.get("area") for l in layouts if l.get("area")))
        if areas:
            text += "\n\n📐 **Доступные планировки:**"
            for area in areas:
                text += f"\n  • {area} м²"
    
    return text


def format_layout_caption(area: str, complex_caption: str = None) -> str:
    """
    Format caption for layout image with price calculation based on complex info
    
    Args:
        area: Area in square meters (e.g., "54.27")
        complex_caption: Caption from complex to extract pricing
    """
    try:
        area_float = float(area)
        
        # Extract pricing from complex caption
        pricing = extract_pricing_from_caption(complex_caption) if complex_caption else {}
        
        caption_parts = [f"📐 Планировка {area} м²"]
        
        # If we have pricing info, calculate
        if pricing.get("price_cash") or pricing.get("price_installment"):
            caption_parts.append("\n💰 Примерная стоимость:")
            
            # Cash price
            if pricing.get("price_cash"):
                total_cash = area_float * pricing["price_cash"]
                caption_parts.append(f"• Наличными (100%): ${total_cash:,.0f}")
            
            # Installment price
            if pricing.get("has_installment") and pricing.get("price_installment"):
                total_installment = area_float * pricing["price_installment"]
                caption_parts.append(f"• В рассрочку: ${total_installment:,.0f}")
                
                # Add installment terms if available
                if pricing.get("installment_terms"):
                    caption_parts.append(f"  (срок: {pricing['installment_terms']})")
                
                # Calculate monthly payment (assume 30% down, 70% over time)
                # Default to 36 months if not specified
                down_payment = total_installment * 0.30
                remaining = total_installment * 0.70
                
                # Try to extract months from terms
                months = 36  # default
                if pricing.get("installment_terms"):
                    year_match = re.search(r'(\d+)\s*(?:год|лет)', pricing["installment_terms"])
                    month_match = re.search(r'(\d+)\s*месяц', pricing["installment_terms"])
                    
                    if year_match:
                        months = int(year_match.group(1)) * 12
                    elif month_match:
                        months = int(month_match.group(1))
                
                monthly = remaining / months if months > 0 else 0
                
                caption_parts.append(f"• Первый взнос (30%): ${down_payment:,.0f}")
                caption_parts.append(f"• Ежемесячно: ${monthly:,.0f}/мес × {months} мес")
        else:
            # No pricing info available
            caption_parts.append("\n💰 Цена: уточняйте у менеджера")
        
        caption_parts.append("\n📞 Для бронирования и точной цены свяжитесь с менеджером")
        
        return "\n".join(caption_parts)
        
    except (ValueError, TypeError):
        # Fallback if area is not a valid number
        return f"📐 Планировка {area} м²\n\n📞 Для уточнения цены свяжитесь с менеджером"


def split_message(text: str, max_length: int = 4000) -> List[str]:
    """
    Split long message into chunks
    """
    if len(text) <= max_length:
        return [text]
    
    chunks = []
    while text:
        if len(text) <= max_length:
            chunks.append(text)
            break
        
        # Find last newline before max_length
        split_pos = text.rfind('\n', 0, max_length)
        if split_pos == -1:
            split_pos = max_length
        
        chunks.append(text[:split_pos])
        text = text[split_pos:].lstrip()
    
    return chunks