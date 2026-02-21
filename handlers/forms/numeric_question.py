# handlers/forms/numeric_question.py
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from services.form_manager import form_manager
from services.session_manager import session_manager
from keyboards.form_keyboards import get_navigation_keyboard, get_scale_keyboard
from utils.validators import (
    validate_scale_answer, 
    validate_number_answer, 
    get_number_range_text,
    is_number_range_option
)
from utils.formatters import format_answer_display
import logging

router = Router()
logger = logging.getLogger(__name__)

async def send_numeric_question(message: Message, session, edit_message_id: int = None):
    """Отправить числовой вопрос (с учетом сохраненного ответа)"""
    question = session.current_question
    user_id = message.from_user.id
    
    # Проверяем, есть ли уже сохраненный ответ на этот вопрос
    current_answer = session.answers.get(question.id)
    
    # Получаем текст диапазона для числового вопроса
    range_text = ""
    if question.type == 'number' and is_number_range_option(question.options):
        range_text = get_number_range_text(question.options)
    
    if current_answer is not None:
        # Показываем подтверждение сохраненного ответа
        answer_display = format_answer_display(current_answer, question.type)
        
        # Формируем заголовок с диапазоном если есть
        question_header = f"{session.title} · Вопрос {session.current_question_index + 1}/{len(session.questions)}"
        
        text = f"{question_header}\n\n*{question.text}*\n\n✅ *Ответ уже сохранен*\n\n✏️ *Ваш ответ:* {answer_display}"
        
        if question.type == 'scale':
            text += "\n\n_Нажмите на цифру для изменения оценки_"
        else:  # number
            if range_text:
                text += f"\n\n_Введите новое число {range_text} для редактирования_"
            else:
                text += "\n\n_Введите новое число для редактирования_"
        
        # Клавиатура в зависимости от типа вопроса
        has_previous = session.current_question_index > 0
        has_next = session.current_question_index < len(session.questions) - 1
        is_required = question.is_required
        
        if question.type == 'scale':
            # Для scale показываем клавиатуру с оценками
            keyboard = get_scale_keyboard(
                selected_value=int(current_answer) if current_answer is not None else None,
                is_required=is_required,
                has_previous=has_previous,
                has_next=has_next
            )
        else:
            # Для number показываем навигацию
            keyboard = get_navigation_keyboard(has_previous, has_next, is_required, True)
            
    else:
        # Показываем чистый вопрос для ответа
        question_header = f"{session.title} · Вопрос {session.current_question_index + 1}/{len(session.questions)}"
        
        text = f"{question_header}\n\n*{question.text}*"
        
        # Добавляем подсказку о типе ответа с учетом диапазона
        if question.type == 'scale':
            text += "\n\n⭐ _Оцените от 1 до 10_"
        else:  # number
            if range_text:
                text += f"\n\n_Введите число {range_text}:_"
            else:
                text += "\n\n_Введите число:_"
        
        if question.is_required:
            text += "\n\n🔴 _Обязательный вопрос_"
        
        # Клавиатура в зависимости от типа вопроса
        has_previous = session.current_question_index > 0
        has_next = session.current_question_index < len(session.questions) - 1
        is_required = session.current_question.is_required
        
        if question.type == 'scale':
            # Для scale показываем клавиатуру с оценками
            keyboard = get_scale_keyboard(None, is_required, has_previous, has_next)
        else:
            # Для number показываем навигацию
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

@router.callback_query(F.data.startswith("scale_select:"))
async def handle_scale_selection(callback: CallbackQuery):
    """Обработка выбора оценки от 1 до 10"""
    user_id = callback.from_user.id
    session = form_manager.get_session(user_id)
    
    if not session or session.current_question.type != 'scale':
        await callback.answer("❌ Ошибка: сессия не найдена или неверный тип вопроса")
        return
    
    question = session.current_question
    
    # Получаем выбранную оценку
    try:
        rating = int(callback.data.replace("scale_select:", ""))
        
        # Валидация (должно быть от 1 до 10)
        if not 1 <= rating <= 10:
            await callback.answer("❌ Оценка должна быть от 1 до 10")
            return
        
        # Сохраняем ответ
        session.answers[question.id] = rating
        session_manager.update_answer(user_id, question.id, rating)
        
        # Показываем подтверждение
        answer_display = format_answer_display(rating, 'scale')
        text = (
            f"{session.title} · Вопрос {session.current_question_index + 1}/{len(session.questions)}\n\n"
            f"*{question.text}*\n\n"
            f"✅ *Ответ сохранен*\n\n"
            f"⭐ *Ваша оценка:* {answer_display}\n\n"
            f"_Нажмите на цифру для изменения оценки_"
        )
        
        # Обновляем клавиатуру с выбранной оценкой
        keyboard = get_scale_keyboard(
            selected_value=rating,
            is_required=question.is_required,
            has_previous=session.current_question_index > 0,
            has_next=session.current_question_index < len(session.questions) - 1
        )
        
        try:
            # Редактируем сообщение с вопросом
            await callback.message.edit_text(
                text,
                reply_markup=keyboard,
                parse_mode="Markdown"
            )
            # Сохраняем ID сообщения после редактирования
            session.current_question_message_id = callback.message.message_id
            await callback.answer(f"✅ Выбрана оценка: {rating}")
        except Exception as e:
            logger.error(f"Error editing message: {e}")
            await callback.answer("❌ Ошибка обновления сообщения")
        
    except ValueError:
        await callback.answer("❌ Ошибка при выборе оценки")

@router.message(F.text)
async def handle_numeric_answer(message: Message):
    """Обработка текстового ввода числового ответа"""
    user_id = message.from_user.id
    session = form_manager.get_session(user_id)
    
    if not session or session.current_question.type not in ['number', 'scale']:
        return
    
    # Игнорируем команды
    if message.text.startswith('/'):
        return
    
    question = session.current_question
    
    # Проверяем тип вопроса и валидируем ответ
    if question.type == 'scale':
        is_valid, result = validate_scale_answer(message.text)
        validator_result = result if not is_valid else None
    elif question.type == 'number':
        # Передаем options для проверки диапазона
        is_valid, result = validate_number_answer(message.text, question.options)
        validator_result = result if not is_valid else None
    else:
        return
    
    # Если валидация не прошла - показываем ошибку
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
                # Пытаемся найти сообщение бота перед сообщением пользователя
                question_message_id = message.message_id - 1
            
            # Получаем текст диапазона для числового вопроса
            range_text = ""
            if question.type == 'number' and is_number_range_option(question.options):
                range_text = get_number_range_text(question.options)
            
            # Создаем текст с ошибкой
            error_text = (
                f"{session.title} · Вопрос {session.current_question_index + 1}/{len(session.questions)}\n\n"
                f"*{question.text}*\n\n"
                f"❌ {validator_result}\n\n"
            )
            
            # Добавляем подсказку о типе ответа с учетом диапазона
            if question.type == 'scale':
                error_text += "⭐ _Оцените от 1 до 10_"
            else:  # number
                if range_text:
                    error_text += f"_Введите число {range_text}:_"
                else:
                    error_text += "_Введите число:_"
            
            if question.is_required:
                error_text += "\n\n🔴 _Обязательный вопрос_"
            
            # Получаем клавиатуру вопроса
            has_previous = session.current_question_index > 0
            has_next = session.current_question_index < len(session.questions) - 1
            is_required = question.is_required
            
            if question.type == 'scale':
                keyboard = get_scale_keyboard(None, is_required, has_previous, has_next)
            else:
                keyboard = get_navigation_keyboard(has_previous, has_next, is_required, False)
            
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
            error_msg = await message.answer(
                f"❌ {validator_result}\n\nПожалуйста, введите корректный ответ:",
                parse_mode="Markdown"
            )
            # Сохраняем ID нового сообщения
            session.current_question_message_id = error_msg.message_id
        
        return
    
    # ВАЛИДАЦИЯ УСПЕШНА - сохраняем ответ
    session.answers[question.id] = result
    session_manager.update_answer(user_id, question.id, result)
    
    # Удаляем сообщение пользователя
    try:
        await message.delete()
    except Exception as e:
        logger.error(f"Error deleting user message: {e}")
    
    # Форматируем ответ для отображения
    answer_display = format_answer_display(result, question.type)
    
    # Получаем текст диапазона для числового вопроса
    range_text = ""
    if question.type == 'number' and is_number_range_option(question.options):
        range_text = get_number_range_text(question.options)
    
    # Создаем текст подтверждения
    if question.type == 'scale':
        response_text = (
            f"{session.title} · Вопрос {session.current_question_index + 1}/{len(session.questions)}\n\n"
            f"*{question.text}*\n\n"
            f"✅ *Ответ сохранен*\n\n"
            f"⭐ *Ваша оценка:* {answer_display}\n\n"
            f"_Нажмите на цифру для изменения оценки_"
        )
        
        # Для scale показываем клавиатуру с оценками
        keyboard = get_scale_keyboard(
            selected_value=int(result),
            is_required=question.is_required,
            has_previous=session.current_question_index > 0,
            has_next=session.current_question_index < len(session.questions) - 1
        )
    else:  # number
        response_text = (
            f"{session.title} · Вопрос {session.current_question_index + 1}/{len(session.questions)}\n\n"
            f"*{question.text}*\n\n"
            f"✅ *Ответ сохранен*\n\n"
            f"✏️ *Ваш ответ:* {answer_display}\n\n"
        )
        
        if range_text:
            response_text += f"_Введите новое число {range_text} для редактирования_"
        else:
            response_text += "_Введите новое число для редактирования_"
        
        # Для number показываем навигацию
        has_previous = session.current_question_index > 0
        has_next = session.current_question_index < len(session.questions) - 1
        is_required = question.is_required
        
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