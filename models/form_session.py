# models/form_session.py
from typing import Dict, Any, List, Optional
from pydantic import BaseModel

class QuestionData(BaseModel):
    id: int
    text: str
    type: str
    placeholder: Optional[str] = None
    options: Optional[List[str]] = None
    is_required: bool = True
    order: int

class FormSession(BaseModel):
    hash: str
    title: str
    description: str
    questions: List[QuestionData]
    current_question_index: int = 0
    user_id: int
    session_id: str
    is_completed: bool = False
    answers: Dict[int, Any] = {}  # question_id -> answer
    current_question_message_id: Optional[int] = None
    
    @property
    def current_question(self) -> Optional[QuestionData]:
        if self.current_question_index < len(self.questions):
            return self.questions[self.current_question_index]
        return None
    
    def next_question(self) -> Optional[QuestionData]:
        if self.current_question_index + 1 < len(self.questions):
            self.current_question_index += 1
            return self.current_question
        return None
    
    def previous_question(self) -> Optional[QuestionData]:
        if self.current_question_index > 0:
            self.current_question_index -= 1
            return self.current_question
        return None