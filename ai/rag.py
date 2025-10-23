"""
RAG (Retrieval-Augmented Generation) system for complex knowledge base
"""
from typing import List, Dict, Optional
import numpy as np
from openai import OpenAI
from database.supabase_client import db
from config.settings import config
from utils.formatters import extract_pricing_from_caption


class RAGSystem:
    """RAG system for embedding and retrieving complex information"""
    
    def __init__(self):
        self.client = OpenAI(api_key=config.OPENAI_API_KEY)
        self.embeddings: Dict[int, np.ndarray] = {}
        self.complex_texts: Dict[int, str] = {}
        self.indexed = False
        # Synonyms/aliases per district to make retrieval robust to typos and transliterations
        self.district_aliases: Dict[str, List[str]] = {
            # Canonical: aliases
            "Мирзо-Улугбек": ["мирзо-улугбек", "мирзо улугбек", "mirzo-ulugbek", "mirzo ulugbek", "mirzo-ulug'bek", "mirzo ulug'bek"],
            "Яшнабад": ["яшнабад", "yashnobod", "yashnabad"],
            "Чиланзар": ["чиланзар", "chilonzor", "chilanzar"],
            "Яккасарай": ["яккасарай", "yakkasaroy", "yakkasaray"],
            "Юнусабад": ["юнусабад", "yunusobod", "yunusabad"],
            "Сергели": ["сергели", "sergeli"],
            "Алмазар": ["алмазар", "olmazar", "almazar"],
            "Янгихаят": ["янгихаят", "yangihayot"],
            "Шайхантахур": ["шайхантахур", "shayxontohur", "shayhantahur"],
            "Мирабад": ["мирабад", "mirobod", "mirabad"],
            "Бектемир": ["бектемир", "bektemir"],
            "Учтепа": ["учтепа", "uchtepa"],
        }
    
    def _create_complex_text(self, complex: Dict) -> str:
        """Create structured table-like text representation of a complex for indexing and context"""
        complex_id = complex.get('id_complex')
        district = complex.get('district', 'не указан')
        caption = (complex.get('caption', '') or '').strip()
        caption_short = caption[:500]

        # Aliases for better recall
        aliases = []
        if district in self.district_aliases:
            aliases = self.district_aliases[district]
        alias_blob = ", ".join(sorted(set(aliases)))

        # Fetch related data
        renders = db.get_renders(complex_id) if complex_id is not None else []
        layouts = db.get_layouts(complex_id) if complex_id is not None else []
        num_renders = len(renders)
        num_layouts = len(layouts)
        areas = sorted({l.get('area') for l in layouts if l.get('area')})

        # Pricing signals
        pricing = extract_pricing_from_caption(caption)
        price_cash = pricing.get('price_cash')
        price_inst = pricing.get('price_installment')
        has_inst = pricing.get('has_installment')
        inst_terms = pricing.get('installment_terms')

        # Structured, table-like block
        lines = [
            "[КОМПЛЕКС]",
            f"ID: {complex_id}",
            f"Район: {district}",
            f"Алиасы района: {alias_blob}",
            "-- МЕДИА --",
            f"Рендеров: {num_renders}",
            f"Планировок: {num_layouts}",
            f"Планировки (м²): {', '.join(map(str, areas)) if areas else 'н/д'}",
            "-- ЦЕНЫ --",
            f"Цена за м² (100%): {price_cash if price_cash else 'н/д'}",
            f"Цена за м² (рассрочка): {price_inst if price_inst else 'н/д'}",
            f"Рассрочка: {'да' if has_inst else 'нет'}",
            f"Условия рассрочки: {inst_terms if inst_terms else 'н/д'}",
            "-- ОПИСАНИЕ --",
            caption_short,
        ]
        return "\n".join(lines)
    
    def _get_embedding(self, text: str) -> np.ndarray:
        """Get embedding vector for text"""
        response = self.client.embeddings.create(
            model=config.EMBEDDING_MODEL,
            input=text
        )
        return np.array(response.data[0].embedding)
    
    def index_database(self):
        """Index all complexes from database"""
        print("🔄 Indexing database for RAG...")
        
        complexes = db.get_all_complexes()
        
        for complex in complexes:
            complex_id = complex["id_complex"]
            text = self._create_complex_text(complex)
            
            self.complex_texts[complex_id] = text
            self.embeddings[complex_id] = self._get_embedding(text)
        
        self.indexed = True
        print(f"✅ Indexed {len(complexes)} complexes")
    
    def search_similar(self, query: str, top_k: int = 5) -> List[int]:
        """
        Find complexes similar to query
        Returns list of complex IDs sorted by similarity
        """
        if not self.indexed:
            self.index_database()
        
        query_embedding = self._get_embedding(query)
        
        # Calculate cosine similarity with all complexes
        similarities = {}
        for complex_id, embedding in self.embeddings.items():
            similarity = np.dot(query_embedding, embedding) / (
                np.linalg.norm(query_embedding) * np.linalg.norm(embedding)
            )
            similarities[complex_id] = similarity
        
        # Sort by similarity
        sorted_complexes = sorted(
            similarities.items(),
            key=lambda x: x[1],
            reverse=True
        )
        # First try with threshold
        top_with_threshold = [cid for cid, sim in sorted_complexes[:top_k] if sim >= config.SIMILARITY_THRESHOLD]
        if top_with_threshold:
            return top_with_threshold
        # Fallback: return top_k without threshold to avoid "нет вариантов" on typos
        return [cid for cid, _ in sorted_complexes[:top_k]]
    
    def get_context_for_query(self, query: str, max_complexes: int = 3) -> str:
        """
        Get relevant context from database for a query
        Returns formatted string with complex information
        """
        similar_ids = self.search_similar(query, top_k=max_complexes)
        
        if not similar_ids:
            return "Не найдено подходящих комплексов в базе данных."
        
        context_parts = []
        for complex_id in similar_ids:
            complex = db.get_complex_by_id(complex_id)
            if complex:
                # Provide the structured block directly
                context_parts.append(self.complex_texts[complex_id])
        return "\n\n".join(context_parts)


# Singleton instance
rag = RAGSystem()