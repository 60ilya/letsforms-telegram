# handlers/forms/text_answer.py
from aiogram import Router, F
from aiogram.types import Message
from services.form_manager import form_manager
import logging

router = Router()
logger = logging.getLogger(__name__)

@router.message(F.text)
async def handle_all_text_answers(message: Message):
    """Универсальный обработчик текстовых ответов"""
    user_id = message.from_user.id
    session = form_manager.get_session(user_id)
    
    if not session:
        return
    
    # Игнорируем команды
    if message.text.startswith('/'):
        return
    
    question_type = session.current_question.type
    
    # Делегируем обработку в зависимости от типа вопроса
    if question_type in ['number']:
        # Импортируем и вызываем числовой обработчик
        from .numeric_question import handle_numeric_answer
        await handle_numeric_answer(message)
    elif question_type in ['text', 'text_area']:
        # Импортируем и вызываем текстовый обработчик
        from .text_question import handle_text_answer
        await handle_text_answer(message)
    # Можно добавить другие типы