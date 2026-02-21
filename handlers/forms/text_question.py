# handlers/forms/text_question.py
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from services.form_manager import form_manager
from services.session_manager import session_manager
from keyboards.form_keyboards import get_navigation_keyboard
from utils.validators import validate_text_answer
from utils.formatters import format_answer_display
import logging

router = Router()
logger = logging.getLogger(__name__)

async def send_text_question(message: Message, session, edit_message_id: int = None):
    """Отправить текстовый вопрос (с учетом сохраненного ответа)"""
    question = session.current_question
    user_id = message.from_user.id
    
    # Проверяем, есть ли уже сохраненный ответ на этот вопрос
    current_answer = session.answers.get(question.id)
    
    if current_answer:
        # Показываем подтверждение сохраненного ответа
        answer_display = format_answer_display(current_answer, 'text')
        text = (
            f"{session.title} · Вопрос {session.current_question_index + 1}/{len(session.questions)}\n\n"
            f"*{question.text}*\n\n"
            f"✅ *Ответ уже сохранен*\n\n"
            f"✏️ *Ваш ответ:* {answer_display}\n\n"
            f"_Напишите новый ответ для редактирования_"
        )
        
        # Клавиатура для редактирования и навигации
        has_previous = session.current_question_index > 0
        has_next = session.current_question_index < len(session.questions) - 1
        is_required = session.current_question.is_required
        
        keyboard = get_navigation_keyboard(has_previous, has_next, is_required, True)
    else:
        # Показываем чистый вопрос для ответа
        text = f"{session.title} · Вопрос {session.current_question_index + 1}/{len(session.questions)}\n\n*{question.text}*"
        if question.is_required:
            text += "\n\n🔴 _Обязательный вопрос_"
        
        text += "\n\n_Напишите ваш ответ:_"
        
        # Клавиатура навигации
        has_previous = session.current_question_index > 0
        has_next = session.current_question_index < len(session.questions) - 1
        is_required = session.current_question.is_required
        
        keyboard = get_navigation_keyboard(has_previous, has_next, is_required, False)
    
    if edit_message_id:
        try:
            msg = await message.bot.edit_message_text(
                chat_id=message.chat.id,
                message_id=edit_message_id,
                text=text,
                reply_markup=keyboard,
                parse_mode="Markdown"
            )
            # Сохраняем ID отредактированного сообщения
            session.current_question_message_id = edit_message_id
        except Exception as e:
            logger.error(f"Error editing message: {e}")
            msg = await message.answer(text, reply_markup=keyboard, parse_mode="Markdown")
            # Сохраняем ID нового сообщения
            session.current_question_message_id = msg.message_id
    else:
        msg = await message.answer(text, reply_markup=keyboard, parse_mode="Markdown")
        # Сохраняем ID нового сообщения
        session.current_question_message_id = msg.message_id
    
    # Возвращаем ID сообщения для использования в других функциях
    return session.current_question_message_id

@router.message(F.text)
async def handle_text_answer(message: Message):
    """Обработка текстового ответа"""
    user_id = message.from_user.id
    session = form_manager.get_session(user_id)
    
    if not session or session.current_question.type not in ['text', 'text_area']:
        return
    
    # Игнорируем команды
    if message.text.startswith('/'):
        return
    
    question = session.current_question
    
    # Валидация ответа
    is_valid, error_msg = validate_text_answer(message.text)
    if not is_valid:
        # Удаляем сообщение пользователя с ошибкой
        try:
            await message.delete()
        except Exception as e:
            logger.error(f"Error deleting user message: {e}")
        
        try:
            # Получаем ID сообщения с вопросом
            question_message_id = getattr(session, 'current_question_message_id', None)
            
            if question_message_id is None:
                # Если ID не сохранен, используем текущее сообщение как точку отсчета
                question_message_id = message.message_id - 1
            
            # Создаем текст с ошибкой
            error_text = (
                f"{session.title} · Вопрос {session.current_question_index + 1}/{len(session.questions)}\n\n"
                f"*{question.text}*\n\n"
                f"❌ {error_msg}\n\n"
                f"_Пожалуйста, введите ответ еще раз:_"
            )
            
            # Получаем клавиатуру вопроса
            keyboard = get_navigation_keyboard(
                session.current_question_index > 0,
                session.current_question_index < len(session.questions) - 1,
                question.is_required,
                False
            )
            
            # Пытаемся отредактировать сообщение с вопросом
            edited_msg = await message.bot.edit_message_text(
                chat_id=message.chat.id,
                message_id=question_message_id,
                text=error_text,
                reply_markup=keyboard,
                parse_mode="Markdown"
            )
            # Сохраняем ID отредактированного сообщения
            session.current_question_message_id = question_message_id
            
        except Exception as e:
            logger.error(f"Error editing question message with error: {e}")
            # Если не удалось отредактировать, отправляем новое сообщение
            error_msg_obj = await message.answer(
                f"❌ {error_msg}\n\nПожалуйста, введите ответ еще раз:",
                parse_mode="Markdown"
            )
            # Сохраняем ID нового сообщения
            session.current_question_message_id = error_msg_obj.message_id
        
        return
    
    # Сохраняем ответ
    session.answers[question.id] = message.text
    session_manager.update_answer(user_id, question.id, message.text)
    
    # Удаляем сообщение пользователя
    try:
        await message.delete()
    except Exception as e:
        logger.error(f"Error deleting user message: {e}")
    
    # Форматируем ответ для отображения
    answer_display = format_answer_display(message.text, 'text')
    
    # Создаем текст подтверждения
    response_text = (
        f"{session.title} · Вопрос {session.current_question_index + 1}/{len(session.questions)}\n\n"
        f"*{question.text}*\n\n"
        f"✅ *Ответ сохранен*\n\n"
        f"✏️ *Ваш ответ:* {answer_display}\n\n"
        f"_Напишите новый ответ для редактирования_"
    )
    
    # Клавиатура для редактирования и навигации
    has_previous = session.current_question_index > 0
    has_next = session.current_question_index < len(session.questions) - 1
    is_required = session.current_question.is_required
    
    keyboard = get_navigation_keyboard(has_previous, has_next, is_required, True)
    
    try:
        # Пытаемся отредактировать существующее сообщение с вопросом
        question_message_id = getattr(session, 'current_question_message_id', None)
        
        if question_message_id is None:
            # Если ID не сохранен, используем предыдущее сообщение
            question_message_id = message.message_id - 1
        
        # Редактируем сообщение с вопросом
        edited_msg = await message.bot.edit_message_text(
            chat_id=message.chat.id,
            message_id=question_message_id,
            text=response_text,
            reply_markup=keyboard,
            parse_mode="Markdown"
        )
        # Сохраняем ID отредактированного сообщения
        session.current_question_message_id = question_message_id
        
    except Exception as e:
        logger.error(f"Error editing question message: {e}")
        
        # Если не удалось отредактировать, удаляем старое сообщение (если знаем его ID)
        old_message_id = getattr(session, 'current_question_message_id', None)
        if old_message_id:
            try:
                await message.bot.delete_message(
                    chat_id=message.chat.id,
                    message_id=old_message_id
                )
            except Exception as delete_e:
                logger.error(f"Error deleting old message: {delete_e}")
        
        # Отправляем новое сообщение
        new_msg = await message.answer(
            response_text,
            reply_markup=keyboard,
            parse_mode="Markdown"
        )
        # Сохраняем ID нового сообщения
        session.current_question_message_id = new_msg.message_id