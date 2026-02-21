from pydantic import BaseModel
from typing import Dict, Any, List, Optional

class UserData(BaseModel):
    user_id: int
    current_form_hash: Optional[str] = None
    current_question_id: Optional[int] = None
    answers: Dict[int, Any] = {}  # question_id -> answer
    session_id: Optional[str] = None