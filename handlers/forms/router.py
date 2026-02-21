# handlers/forms/router.py
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from services.form_manager import form_manager
from services.session_manager import session_manager
from keyboards.form_keyboards import get_navigation_keyboard
from keyboards.common import get_start_form_ikb
import logging

router = Router()
logger = logging.getLogger(__name__)
    
async def start_form_flow(message: Message, session):
    """Отправить информацию о форме пользователю"""

    if not session.current_question:
        await message.answer("❌ В форме пока еще нет вопросов.")
        return
    
    if (session.title):
        text = f"*{session.title}*\n\n"
        
    if (session.description):
        text += f"{session.description}"
        
    keyboard = get_start_form_ikb()
    
    await message.answer(text, reply_markup=keyboard, parse_mode="Markdown")

async def send_question(message: Message, session, edit_message_id: int = None):
    """Отправить вопрос пользователю"""
    question = session.current_question
    
    # Импорты здесь чтобы избежать циклических импортов
    from .text_question import send_text_question
    from .choice_question import send_choice_question
    from .numeric_question import send_numeric_question
    from .info_block import send_info_block
    from .date_question import send_date_question
    
    handlers = {
        'info': send_info_block,
        'text': send_text_question,
        'text_area': send_text_question,
        'single_choice': send_choice_question,
        'multiple_choice': send_choice_question,
        'number': send_numeric_question,
        'scale': send_numeric_question,
        'date': send_date_question,
        'select': send_choice_question,
    }
    
    handler = handlers.get(question.type)
    if handler:
        await handler(message, session, edit_message_id)
    else:
        await message.answer(f"❌ Неподдерживаемый тип вопроса: {question.type}")

# Подключаем обработчики из других модулей
from . import text_question, choice_question, numeric_question, info_block, navigation, text_answer, date_question

router.include_router(text_answer.router)
router.include_router(text_question.router)
router.include_router(choice_question.router)
router.include_router(numeric_question.router)
router.include_router(info_block.router)
router.include_router(navigation.router)
router.include_router(date_question.router)