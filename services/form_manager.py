import logging
import uuid
from typing import Optional, Dict, Any, List
from models.form_session import FormSession, QuestionData
from services.api_client import api_client

logger = logging.getLogger(__name__)


class FormManager:
    def __init__(self):
        self.active_sessions = {}  # {session_id: FormSession}
        self.user_sessions = {}    # {user_id: session_id}
    
    async def start_form_session(self, user_id: int, hash: str) -> Optional[FormSession]:
        """
        Начать сессию формы с использованием авторизации
        Возвращает объект FormSession
        """
        try:
            logger.info(f"Starting form session for user {user_id}, hash: {hash}")
            
            # 1. Получаем информацию о форме с авторизацией пользователя
            form_data = await api_client.get_form(hash, user_id)
            
            if not form_data:
                logger.error(f"Form with hash {hash} not found")
                return None
            
            # 2. Преобразуем данные формы в объект FormSession
            questions = []
            for q_data in form_data.get('questions', []):
                question = QuestionData(
                    id=q_data.get('id', 0),
                    text=q_data.get('text', ''),
                    type=q_data.get('type', 'text'),
                    placeholder=q_data.get('placeholder', ''),
                    options=q_data.get('options', []),
                    is_required=q_data.get('is_required', True),
                    order=q_data.get('order', 0)
                )
                questions.append(question)
            
            # 3. Создаем объект FormSession
            session = FormSession(
                hash=hash,
                title=form_data.get('title', ''),
                description=form_data.get('description', ''),
                questions=questions,
                user_id=user_id,
                session_id=f"{user_id}_{hash}_{uuid.uuid4().hex[:8]}"
            )
            
            # 4. Сохраняем сессию
            self.active_sessions[session.session_id] = session
            self.user_sessions[user_id] = session.session_id
            
            logger.info(f"Form session started: {session.session_id}")
            logger.info(f"Form has {len(questions)} questions")
            
            return session
            
        except Exception as e:
            logger.error(f"Error starting form session: {e}", exc_info=True)
            return None
    
    def get_session_by_id(self, session_id: str) -> Optional[FormSession]:
        """Получить объект FormSession по ID сессии"""
        return self.active_sessions.get(session_id)
    
    def get_session_by_user(self, user_id: int) -> Optional[FormSession]:
        """Получить объект FormSession по ID пользователя"""
        session_id = self.user_sessions.get(user_id)
        if session_id:
            return self.active_sessions.get(session_id)
        return None
    
    def get_session(self, identifier) -> Optional[FormSession]:
        """
        Универсальный метод получения сессии.
        Автоматически определяет тип идентификатора.
        """
        if isinstance(identifier, int):
            return self.get_session_by_user(identifier)
        elif isinstance(identifier, str):
            return self.get_session_by_id(identifier)
        return None
    
    def get_user_sessions(self, user_id: int) -> List[FormSession]:
        """Получить все активные сессии пользователя"""
        sessions = []
        for session_id, session in self.active_sessions.items():
            if session.user_id == user_id:
                sessions.append(session)
        return sessions
    
    async def submit_answers(self, session: FormSession) -> bool:
        """
        Отправить ответы на форму с авторизацией
        Принимает объект FormSession
        """
        try:
            logger.info(f"Submitting form responses for session: {session.session_id}")
            
            # Преобразуем answers из session в формат для API
            responses = []
            for question_id, answer in session.answers.items():
                responses.append({
                    'question_id': question_id,
                    'answer': answer
                })
            
            result = await api_client.submit_form(session.hash, session.user_id, responses)
            
            if result:
                session.is_completed = True
                logger.info(f"Form submitted successfully for session: {session.session_id}")
                return True
            else:
                logger.error(f"Failed to submit form for session: {session.session_id}")
                return False
                
        except Exception as e:
            logger.error(f"Error submitting form responses: {e}", exc_info=True)
            return False
    
    def update_session(self, session: FormSession):
        """Обновить сессию в хранилище"""
        self.active_sessions[session.session_id] = session
    
    def end_session(self, identifier) -> Optional[FormSession]:
        """Завершить сессию формы и вернуть объект сессии"""
        session = None
        
        if isinstance(identifier, int):
            # Если передан user_id
            session_id = self.user_sessions.pop(identifier, None)
            if session_id:
                session = self.active_sessions.pop(session_id, None)
        elif isinstance(identifier, str):
            # Если передан session_id
            session = self.active_sessions.pop(identifier, None)
            if session:
                # Удаляем связь с пользователем
                for user_id, sess_id in list(self.user_sessions.items()):
                    if sess_id == identifier:
                        self.user_sessions.pop(user_id, None)
                        break
        
        if session:
            logger.info(f"Session ended: {session.session_id}")
        
        return session


# Глобальный экземпляр менеджера форм
form_manager = FormManager()