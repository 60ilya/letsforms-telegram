# handlers/forms/navigation.py
from aiogram import Router, F
from aiogram.types import CallbackQuery
from services.form_manager import form_manager
import logging

router = Router()
logger = logging.getLogger(__name__)

@router.callback_query(F.data == "start_question")
async def handle_start_question(callback: CallbackQuery):
    """Переход к первому вопросу"""
    user_id = callback.from_user.id
    session = form_manager.get_session(user_id)
    
    if not session:
        await callback.answer("Сессия не найдена")
        return
    
    from .router import send_question
    await send_question(callback.message, session, callback.message.message_id)

@router.callback_query(F.data == "next_question")
async def handle_next_question(callback: CallbackQuery):
    """Переход к следующему вопросу"""
    user_id = callback.from_user.id
    session = form_manager.get_session(user_id)
    
    if not session:
        await callback.answer("Сессия не найдена")
        return
    
    # Переходим к следующему вопросу
    next_question = session.next_question()
    
    if next_question:
        from .router import send_question
        await send_question(callback.message, session, callback.message.message_id)
    else:
        # Форма завершена
        from .info_block import finish_form
        await finish_form(callback.message, session)
    
    await callback.answer()

@router.callback_query(F.data == "prev_question")
async def handle_prev_question(callback: CallbackQuery):
    """Переход к предыдущему вопросу"""
    user_id = callback.from_user.id
    session = form_manager.get_session(user_id)
    
    if not session:
        await callback.answer("Сессия не найдена")
        return
    
    # Переходим к предыдущему вопросу
    prev_question = session.previous_question()
    
    if prev_question:
        from .router import send_question
        await send_question(callback.message, session, callback.message.message_id)
    else:
        await callback.answer("Это первый вопрос")
    
    await callback.answer()

@router.callback_query(F.data == "finish_form")
async def handle_finish_form(callback: CallbackQuery):
    """Завершение формы"""
    user_id = callback.from_user.id
    session = form_manager.get_session(user_id)
    
    if not session:
        await callback.answer("Сессия не найдена")
        return
    
    from .info_block import finish_form
    await finish_form(callback.message, session)
    await callback.answer()