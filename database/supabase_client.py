"""
Supabase database client with caching
"""
from typing import List, Dict, Optional
import time
from supabase import create_client, Client
from config.settings import config


class SupabaseClient:
    """Singleton Supabase client with caching"""
    
    _instance = None
    _client: Client = None
    _cache: Dict = {}
    _cache_ttl: int = 600  # 10 minutes
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._client = create_client(config.SUPABASE_URL, config.SUPABASE_KEY)
        return cls._instance
    
    def _get_cache_key(self, table: str, filters: Dict) -> str:
        """Generate cache key from table and filters"""
        filter_str = "_".join(f"{k}:{v}" for k, v in sorted(filters.items()))
        return f"{table}_{filter_str}"
    
    def _is_cache_valid(self, key: str) -> bool:
        """Check if cache entry is still valid"""
        if key not in self._cache:
            return False
        return time.time() - self._cache[key]["timestamp"] < self._cache_ttl
    
    def get_all_complexes(self) -> List[Dict]:
        """Get all complexes for RAG indexing"""
        cache_key = "all_complexes"
        
        if self._is_cache_valid(cache_key):
            return self._cache[cache_key]["data"]
        
        response = self._client.table("complexes").select("*").execute()
        data = response.data
        
        self._cache[cache_key] = {
            "data": data,
            "timestamp": time.time()
        }
        
        return data
    
    def search_complexes(
        self,
        district: Optional[str] = None,
        max_budget: Optional[float] = None,
        min_area: Optional[float] = None,
        max_area: Optional[float] = None
    ) -> List[Dict]:
        """
        Search complexes by criteria
        Returns complexes that match at least one criterion
        """
        query = self._client.table("complexes").select("*")
        
        # Normalize district name (handle different languages)
        if district:
            district_normalized = self._normalize_district_name(district)
            if district_normalized:
                query = query.eq("district", district_normalized)
        
        response = query.execute()
        complexes = response.data
        
        # Additional filtering in memory for more complex criteria
        filtered = []
        for complex in complexes:
            # For now, we add all complexes
            # You can add price/area filtering here when that data is available
            filtered.append(complex)
        
        return filtered
    
    def _normalize_district_name(self, district: str) -> Optional[str]:
        """Normalize district name to match database format"""
        district_lower = district.lower().strip()
        
        # Mapping of different spellings to database names
        district_map = {
            # Мирзо-Улугбек
            "мирзо-улугбек": "Мирзо-Улугбек",
            "мирзо улугбек": "Мирзо-Улугбек",
            "mirzo-ulugbek": "Мирзо-Улугбек",
            "mirzo ulugbek": "Мирзо-Улугбек",
            "mirzo-ulug'bek": "Мирзо-Улугбек",
            "mirzo ulug'bek": "Мирзо-Улугбек",
            
            # Яшнабад
            "яшнабад": "Яшнабад",
            "yashnobod": "Яшнабад",
            "yashnabad": "Яшнабад",
            
            # Чиланзар
            "чиланзар": "Чиланзар",
            "chilonzor": "Чиланзар",
            "chilanzar": "Чиланзар",
            
            # Яккасарай
            "яккасарай": "Яккасарай",
            "yakkasaroy": "Яккасарай",
            "yakkasaray": "Яккасарай",
            
            # Юнусабад
            "юнусабад": "Юнусабад",
            "yunusobod": "Юнусабад",
            "yunusabad": "Юнусабад",
            
            # Сергели
            "сергели": "Сергели",
            "sergeli": "Сергели",
            
            # Алмазар
            "алмазар": "Алмазар",
            "olmazar": "Алмазар",
            "almazar": "Алмазар",
            
            # Янгихаят
            "янгихаят": "Янгихаят",
            "yangihayot": "Янгихаят",
            
            # Шайхантахур
            "шайхантахур": "Шайхантахур",
            "shayxontohur": "Шайхантахур",
            "shayhantahur": "Шайхантахур",
            
            # Мирабад
            "мирабад": "Мирабад",
            "mirobod": "Мирабад",
            "mirabad": "Мирабад",
            
            # Бектемир
            "бектемир": "Бектемир",
            "bektemir": "Бектемир",
            
            # Учтепа
            "учтепа": "Учтепа",
            "uchtepa": "Учтепа",
        }
        
        return district_map.get(district_lower)
    
    def get_complex_by_id(self, complex_id: int) -> Optional[Dict]:
        """Get single complex by ID"""
        cache_key = f"complex_{complex_id}"
        
        if self._is_cache_valid(cache_key):
            return self._cache[cache_key]["data"]
        
        response = self._client.table("complexes").select("*").eq("id_complex", complex_id).execute()
        
        if not response.data:
            return None
        
        data = response.data[0]
        self._cache[cache_key] = {
            "data": data,
            "timestamp": time.time()
        }
        
        return data
    
    def get_renders(self, complex_id: int) -> List[Dict]:
        """Get render images for a complex"""
        cache_key = f"renders_{complex_id}"
        
        if self._is_cache_valid(cache_key):
            return self._cache[cache_key]["data"]
        
        response = self._client.table("renders").select("*").eq("id_complex", complex_id).execute()
        data = response.data
        
        self._cache[cache_key] = {
            "data": data,
            "timestamp": time.time()
        }
        
        return data
    
    def get_layouts(self, complex_id: int) -> List[Dict]:
        """Get layout images and info for a complex"""
        cache_key = f"layouts_{complex_id}"
        
        if self._is_cache_valid(cache_key):
            return self._cache[cache_key]["data"]
        
        response = self._client.table("layouts").select("*").eq("id_complex", complex_id).execute()
        data = response.data
        
        self._cache[cache_key] = {
            "data": data,
            "timestamp": time.time()
        }
        
        return data
    
    def clear_cache(self):
        """Clear all cached data"""
        self._cache.clear()


# Singleton instance
db = SupabaseClient()