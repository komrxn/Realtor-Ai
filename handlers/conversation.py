"""
Conversation state and handler logic
"""
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from database.supabase_client import db


@dataclass
class ConversationState:
    """Track conversation state for each user"""
    user_id: int
    current_search_results: List[int] = field(default_factory=list)
    current_index: int = 0
    viewing_complex: Optional[int] = None
    last_district: Optional[str] = None
    
    def reset_search(self):
        """Reset search state"""
        self.current_search_results = []
        self.current_index = 0
    
    def set_viewing_complex(self, complex_id: int):
        """Set currently viewing complex"""
        self.viewing_complex = complex_id
    
    def exit_complex_view(self):
        """Exit complex detailed view"""
        self.viewing_complex = None
    
    def has_more_results(self) -> bool:
        """Check if there are more results to show"""
        return self.current_index < len(self.current_search_results)
    
    def get_next_batch(self, batch_size: int = 3) -> List[int]:
        """Get next batch of complex IDs"""
        start = self.current_index
        end = min(start + batch_size, len(self.current_search_results))
        
        batch = self.current_search_results[start:end]
        self.current_index = end
        
        return batch


class ConversationManager:
    """Manage conversation states for all users"""
    
    def __init__(self):
        self.states: Dict[int, ConversationState] = {}
    
    def get_state(self, user_id: int) -> ConversationState:
        """Get or create conversation state for user"""
        if user_id not in self.states:
            self.states[user_id] = ConversationState(user_id=user_id)
        return self.states[user_id]
    
    def set_search_results(self, user_id: int, complex_ids: List[int]):
        """Set new search results for user"""
        state = self.get_state(user_id)
        state.reset_search()
        state.current_search_results = complex_ids
    
    def get_complex_for_display(self, user_id: int, complex_id: int) -> Dict:
        """Get complex with renders and layouts for display"""
        complex = db.get_complex_by_id(complex_id)
        renders = db.get_renders(complex_id)
        layouts = db.get_layouts(complex_id)
        
        return {
            "complex": complex,
            "renders": renders,
            "layouts": layouts
        }
    
    def reset_user(self, user_id: int):
        """Reset all state for user"""
        if user_id in self.states:
            del self.states[user_id]


# Singleton instance
conversation_manager = ConversationManager()