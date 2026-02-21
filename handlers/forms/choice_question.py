# handlers/forms/choice_question.py
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from services.form_manager import form_manager
from services.session_manager import session_manager
from keyboards.form_keyboards import get_choice_keyboard
from utils.formatters import format_answer_display
import logging

router = Router()
logger = logging.getLogger(__name__)

async def send_choice_question(message: Message, session, edit_message_id: int = None):
    """Отправить вопрос с выбором"""
    question = session.current_question
    user_id = message.from_user.id
    
    text = f"{session.title} · Вопрос {session.current_question_index + 1}/{len(session.questions)}\n\n*{question.text}*"
    
    if question.type == 'multiple_choice':
        text += "\n\n_Выберите несколько вариантов ответа_"
    else:
        text += "\n\n_Выберите один вариант ответа_"   
    if question.is_required:
        text += "\n\n🔴 _Обязательный вопрос_"
    
    # Получаем текущие выбранные варианты
    current_answer = session.answers.get(question.id, [])
    if not isinstance(current_answer, list):
        current_answer = [current_answer] if current_answer else []
        
    # Клавиатура для редактирования и навигации
    has_previous = session.current_question_index > 0
    has_next = session.current_question_index < len(session.questions) - 1
    
    keyboard = get_choice_keyboard(
        question.options or [],
        current_answer,
        multiple=question.type == 'multiple_choice',
        is_required=session.current_question.is_required,
        has_previous=has_previous,
        has_next=has_next
    )
    
    if edit_message_id:
        try:
            await message.bot.edit_message_text(
                chat_id=message.chat.id,
                message_id=edit_message_id,
                text=text,
                reply_markup=keyboard,
                parse_mode="Markdown"
            )
        except Exception as e:
            logger.error(f"Error editing message: {e}")
            # Если не удалось отредактировать, отправляем новое
            await message.answer(text, reply_markup=keyboard, parse_mode="Markdown")
    else:
        await message.answer(text, reply_markup=keyboard, parse_mode="Markdown")

@router.callback_query(F.data.startswith("toggle:"))
async def handle_choice_toggle(callback: CallbackQuery):
    """Переключение варианта в множественном выборе"""
    user_id = callback.from_user.id
    session = form_manager.get_session(user_id)
    
    if not session or session.current_question.type != 'multiple_choice':
        await callback.answer("❌ Ошибка: сессия не найдена или неверный тип вопроса")
        return
    
    question = session.current_question
    option = callback.data.replace("toggle:", "")
    
    # Обновляем выбранные варианты
    current_answers = session.answers.get(question.id, [])
    
    if option in current_answers:
        current_answers.remove(option)
        feedback = f"❌ Убрано: {option}"
    else:
        current_answers.append(option)
        feedback = f"✅ Выбрано: {option}"
    
    session.answers[question.id] = current_answers
    session_manager.update_answer(user_id, question.id, current_answers)
    
    # Обновляем текст сообщения
    text = f"{session.title} · Вопрос {session.current_question_index + 1}/{len(session.questions)}\n\n*{question.text}*"
    text += "\n\n_Выберите несколько вариантов ответа_"
    if question.is_required:
        text += "\n\n🔴 _Обязательный вопрос_"
    
    # Клавиатура для редактирования и навигации
    has_previous = session.current_question_index > 0
    has_next = session.current_question_index < len(session.questions) - 1
    
    # Обновляем клавиатуру
    keyboard = get_choice_keyboard(
        question.options or [],
        current_answers,
        multiple=True,
        is_required=session.current_question.is_required,
        has_previous=has_previous,
        has_next=has_next
    )
    
    try:
        await callback.message.edit_text(
            text,
            reply_markup=keyboard,
            parse_mode="Markdown"
        )
        await callback.answer(feedback)
    except Exception as e:
        logger.error(f"Error editing message: {e}")
        await callback.answer("❌ Ошибка обновления сообщения")

@router.callback_query(F.data.startswith("select:"))
async def handle_single_choice(callback: CallbackQuery):
    """Выбор одного варианта"""
    user_id = callback.from_user.id
    session = form_manager.get_session(user_id)
    
    if not session or session.current_question.type not in ['single_choice', 'select']:
        await callback.answer("❌ Ошибка: сессия не найдена или неверный тип вопроса")
        return
    
    question = session.current_question
    option = callback.data.replace("select:", "")
    
    # Получаем текущий ответ
    current_answer = session.answers.get(question.id)
    
    # Если нажали на уже выбранный вариант - отменяем выбор
    if current_answer == option:
        # Удаляем ответ
        if question.id in session.answers:
            del session.answers[question.id]
            session_manager.update_answer(user_id, question.id, None)
        new_answer = None
        feedback = "❌ Выбор отменён"
    else:
        # Сохраняем новый ответ
        session.answers[question.id] = option
        session_manager.update_answer(user_id, question.id, option)
        new_answer = option
        feedback = f"✅ Выбрано: {option}"
    
    # Обновляем текст сообщения
    text = f"{session.title} · Вопрос {session.current_question_index + 1}/{len(session.questions)}\n\n*{question.text}*"
    text += "\n\n_Выберите один вариант ответа_"
    if question.is_required:
        text += "\n\n🔴 _Обязательный вопрос_"
        
    # Клавиатура для редактирования и навигации
    has_previous = session.current_question_index > 0
    has_next = session.current_question_index < len(session.questions) - 1
    
    # Получаем обновленную клавиатуру
    keyboard = get_choice_keyboard(
        question.options or [],
        [new_answer] if new_answer else [],  # Передаем список с ответом или пустой список
        multiple=False,
        is_required=session.current_question.is_required,
        has_previous=has_previous,
        has_next=has_next
    )
    
    try:
        await callback.message.edit_text(
            text,
            reply_markup=keyboard,
            parse_mode="Markdown"
        )
        await callback.answer(feedback)
    except Exception as e:
        logger.error(f"Error editing message: {e}")
        await callback.answer("❌ Ошибка обновления сообщения")