# services/session_manager.py
from typing import Dict, Any
from models.user_data import UserData

class SessionManager:
    def __init__(self):
        self.user_sessions: Dict[int, UserData] = {}
    
    def get_user_data(self, user_id: int) -> UserData:
        """Получить или создать данные пользователя"""
        if user_id not in self.user_sessions:
            self.user_sessions[user_id] = UserData(user_id=user_id)
        return self.user_sessions[user_id]
    
    def update_answer(self, user_id: int, question_id: int, answer: Any):
        """Обновить ответ пользователя"""
        user_data = self.get_user_data(user_id)
        user_data.answers[question_id] = answer
    
    def clear_user_data(self, user_id: int):
        """Очистить данные пользователя"""
        self.user_sessions.pop(user_id, None)
    
    def get_answer(self, user_id: int, question_id: int) -> Any:
        """Получить ответ пользователя на вопрос"""
        user_data = self.get_user_data(user_id)
        return user_data.answers.get(question_id)

session_manager = SessionManager()