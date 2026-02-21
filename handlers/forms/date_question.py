# handlers/forms/date_question.py
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from services.form_manager import form_manager
from services.session_manager import session_manager
from keyboards.date_keyboard import DatePicker
from utils.validators import validate_date_answer
from utils.formatters import format_answer_display
import logging

router = Router()
logger = logging.getLogger(__name__)
date_picker = DatePicker(allow_future=True)

async def send_date_question(message: Message, session, edit_message_id: int = None):
    """Отправить вопрос с выбором даты"""
    question = session.current_question
    user_id = message.from_user.id
    
    # Проверяем, есть ли уже сохраненный ответ
    current_answer = session.answers.get(question.id)
    selected_day = None
    
    if current_answer:
        # Парсим дату для определения выбранного дня
        try:
            from datetime import datetime
            date_obj = datetime.strptime(current_answer, "%Y-%m-%d")
            selected_year = date_obj.year
            selected_month = date_obj.month
            selected_day = date_obj.day
            
            # Показываем подтверждение сохраненного ответа
            answer_display = format_answer_display(current_answer, 'date')
            text = (
                f"{session.title} · Вопрос {session.current_question_index + 1}/{len(session.questions)}\n\n"
                f"*{question.text}*\n\n"
                f"✅ *Ответ уже сохранен*\n\n"
                f"📅 *Ваш ответ:* {answer_display}"
            )
            
            # Клавиатура с календарем и выбранной датой
            keyboard = date_picker.generate_calendar(
                view_mode="day",
                selected_year=selected_year,
                selected_month=selected_month,
                selected_day=selected_day,
                show_next_button=True,  # Показываем кнопку "Далее" так как есть ответ
                has_previous=session.current_question_index > 0
            )
        except Exception as e:
            logger.error(f"Error parsing date: {e}")
            # Если ошибка парсинга, показываем обычный календарь
            text = f"{session.title} · Вопрос {session.current_question_index + 1}/{len(session.questions)}\n\n*{question.text}*"
            if question.is_required:
                text += "\n\n🔴 _Обязательный вопрос_"
            
            text += "\n\n📅 _Выберите дату из календаря:_"
            keyboard = date_picker.generate_calendar(view_mode="year", has_previous=session.current_question_index > 0)
    else:
        # Показываем чистый вопрос
        text = f"{session.title} · Вопрос {session.current_question_index + 1}/{len(session.questions)}\n\n*{question.text}*"
        if question.is_required:
            text += "\n\n🔴 _Обязательный вопрос_"
        
        text += "\n\n📅 _Выберите дату из календаря:_"
        
        # Клавиатура с календарем (начинаем с выбора года)
        keyboard = date_picker.generate_calendar(view_mode="year", has_previous=session.current_question_index > 0)
    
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

@router.callback_query(F.data.startswith("date_"))
async def handle_date_selection(callback: CallbackQuery):
    """Обработка выбора даты из календаря"""
    user_id = callback.from_user.id
    session = form_manager.get_session(user_id)
    
    if not session or session.current_question.type != 'date':
        await callback.answer("❌ Ошибка: сессия не найдена или неверный тип вопроса")
        return
    
    question = session.current_question
    callback_data = callback.data
    
    # Парсим callback_data
    action, data = DatePicker.parse_callback_data(callback_data)
    
    if action == "select" and "date" in data:
        # Выбрана конкретная дата
        date_str = data["date"]
        
        # Валидация даты
        is_valid, error_msg = validate_date_answer(date_str)
        if not is_valid:
            await callback.answer(f"❌ {error_msg}")
            return
        
        # Сохраняем ответ
        session.answers[question.id] = date_str
        session_manager.update_answer(user_id, question.id, date_str)
        
        # Показываем подтверждение
        answer_display = format_answer_display(date_str, 'date')
        text = (
            f"{session.title} · Вопрос {session.current_question_index + 1}/{len(session.questions)}\n\n"
            f"*{question.text}*\n\n"
            f"✅ *Ответ сохранен*\n\n"
            f"📅 *Ваш ответ:* {answer_display}"
        )
        
        # Парсим дату для отображения в календаре
        try:
            from datetime import datetime
            date_obj = datetime.strptime(date_str, "%Y-%m-%d")
            
            # Обновляем календарь с выбранной датой и кнопкой "Далее"
            keyboard = date_picker.generate_calendar(
                view_mode="day",
                selected_year=date_obj.year,
                selected_month=date_obj.month,
                selected_day=date_obj.day,
                show_next_button=True,  # Показываем кнопку "Далее"
                has_previous=session.current_question_index > 0
            )
        except Exception as e:
            logger.error(f"Error parsing date: {e}")
            keyboard = date_picker.generate_calendar(view_mode="year", has_previous=session.current_question_index > 0)
        
        try:
            # Сохраняем ID сообщения перед редактированием
            old_message_id = callback.message.message_id
            await callback.message.edit_text(
                text,
                reply_markup=keyboard,
                parse_mode="Markdown"
            )
            # Сохраняем ID отредактированного сообщения
            session.current_question_message_id = old_message_id
            await callback.answer(f"📅 Выбрана дата: {answer_display}")
        except Exception as e:
            logger.error(f"Error editing message: {e}")
            # Проверяем, если это ошибка "message is not modified"
            if "message is not modified" in str(e).lower():
                # Сообщение уже содержит этот текст, просто отвечаем пользователю
                await callback.answer(f"📅 Дата уже выбрана: {answer_display}")
            else:
                await callback.answer("❌ Ошибка обновления сообщения")
        
    elif action == "year" and "year" in data:
        # Навигация по годам
        year = data["year"]
        
        text = f"{session.title} · Вопрос {session.current_question_index + 1}/{len(session.questions)}\n\n*{question.text}*\n\n📅 _Выберите год:_"
        
        keyboard = date_picker.generate_calendar(
            view_mode="year",
            selected_year=year,
            has_previous=session.current_question_index > 0
        )
        
        try:
            # Сохраняем ID сообщения перед редактированием
            old_message_id = callback.message.message_id
            await callback.message.edit_text(
                text,
                reply_markup=keyboard,
                parse_mode="Markdown"
            )
            # Сохраняем ID отредактированного сообщения
            session.current_question_message_id = old_message_id
            await callback.answer()
        except Exception as e:
            logger.error(f"Error editing message: {e}")
            # Проверяем, если это ошибка "message is not modified"
            if "message is not modified" in str(e).lower():
                await callback.answer()  # Просто сбрасываем часы
            else:
                await callback.answer("❌ Ошибка обновления сообщения")
        
    elif action == "month" and "year" in data:
        # Выбор месяца
        year = data["year"]
        
        text = f"{session.title} · Вопрос {session.current_question_index + 1}/{len(session.questions)}\n\n*{question.text}*\n\n📅 _Выберите месяц:_"
        
        keyboard = date_picker.generate_calendar(
            view_mode="month",
            selected_year=year,
            has_previous=session.current_question_index > 0
        )
        
        try:
            # Сохраняем ID сообщения перед редактированием
            old_message_id = callback.message.message_id
            await callback.message.edit_text(
                text,
                reply_markup=keyboard,
                parse_mode="Markdown"
            )
            # Сохраняем ID отредактированного сообщения
            session.current_question_message_id = old_message_id
            await callback.answer()
        except Exception as e:
            logger.error(f"Error editing message: {e}")
            # Проверяем, если это ошибка "message is not modified"
            if "message is not modified" in str(e).lower():
                await callback.answer()  # Просто сбрасываем часы
            else:
                await callback.answer("❌ Ошибка обновления сообщения")
        
    elif action == "day" and "year" in data and "month" in data:
        # Выбор дня
        year = data["year"]
        month = data["month"]
        
        # Проверяем, есть ли уже сохраненный ответ
        current_answer = session.answers.get(question.id)
        selected_day = None
        
        if current_answer:
            try:
                from datetime import datetime
                date_obj = datetime.strptime(current_answer, "%Y-%m-%d")
                if date_obj.year == year and date_obj.month == month:
                    selected_day = date_obj.day
            except Exception as e:
                logger.error(f"Error parsing saved date: {e}")
        
        text = f"{session.title} · Вопрос {session.current_question_index + 1}/{len(session.questions)}\n\n*{question.text}*\n\n📅 _Выберите день:_"
        
        # Показываем кнопку "Далее" только если вопрос не обязательный или уже есть ответ
        show_next_button = not question.is_required or current_answer is not None
        
        keyboard = date_picker.generate_calendar(
            view_mode="day",
            selected_year=year,
            selected_month=month,
            selected_day=selected_day,
            show_next_button=show_next_button,
            has_previous=session.current_question_index > 0
        )
        
        try:
            # Сохраняем ID сообщения перед редактированием
            old_message_id = callback.message.message_id
            await callback.message.edit_text(
                text,
                reply_markup=keyboard,
                parse_mode="Markdown"
            )
            # Сохраняем ID отредактированного сообщения
            session.current_question_message_id = old_message_id
            await callback.answer()
        except Exception as e:
            logger.error(f"Error editing message: {e}")
            # Проверяем, если это ошибка "message is not modified"
            if "message is not modified" in str(e).lower():
                await callback.answer()  # Просто сбрасываем часы
            else:
                await callback.answer("❌ Ошибка обновления сообщения")
        
    elif action == "nav":
        # Пустое действие
        await callback.answer()
        
    else:
        # Неизвестное действие
        await callback.answer("❌ Неизвестная команда календаря")

@router.message(F.text)
async def handle_date_text_answer(message: Message):
    """Обработка текстового ввода даты"""
    user_id = message.from_user.id
    session = form_manager.get_session(user_id)
    
    if not session or session.current_question.type != 'date':
        return
    
    # Игнорируем команды
    if message.text.startswith('/'):
        return
    
    question = session.current_question
    
    # Валидация ответа
    is_valid, result = validate_date_answer(message.text)
    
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
                f"❌ {result}\n\n"
                f"📅 _Введите дату в формате ДД.ММ.ГГГГ:_"
            )
            
            keyboard = date_picker.generate_calendar(
                view_mode="year", 
                has_previous=session.current_question_index > 0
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
            logger.error(f"Error editing message with error: {e}")
            # Если не удалось отредактировать, отправляем новое сообщение
            error_msg_obj = await message.answer(
                f"❌ {result}\n\nПожалуйста, введите дату в формате ДД.ММ.ГГГГ или выберите из календаря:",
                parse_mode="Markdown"
            )
            # Сохраняем ID нового сообщения
            session.current_question_message_id = error_msg_obj.message_id
        
        return
    
    # Сохраняем ответ
    session.answers[question.id] = result
    session_manager.update_answer(user_id, question.id, result)
    
    # Удаляем сообщение пользователя
    try:
        await message.delete()
    except Exception as e:
        logger.error(f"Error deleting user message: {e}")
    
    # Показываем подтверждение ответа
    await show_date_answer_confirmation(message, question, result)

async def show_date_answer_confirmation(message: Message, question, answer: str):
    """Показать подтверждение даты"""
    session = form_manager.get_session(message.from_user.id)
    if not session:
        return
    
    answer_display = format_answer_display(answer, 'date')
    
    # Парсим дату для календаря
    try:
        from datetime import datetime
        date_obj = datetime.strptime(answer, "%Y-%m-%d")
        
        response_text = (
            f"{session.title} · Вопрос {session.current_question_index + 1}/{len(session.questions)}\n\n"
            f"*{question.text}*\n\n"
            f"✅ *Ответ сохранен*\n\n"
            f"📅 *Ваш ответ:* {answer_display}"
        )
        
        # Клавиатура с календарем
        keyboard = date_picker.generate_calendar(
            view_mode="day",
            selected_year=date_obj.year,
            selected_month=date_obj.month,
            selected_day=date_obj.day,
            show_next_button=True,  # Показываем кнопку "Далее"
            has_previous=session.current_question_index > 0
        )
        
    except Exception as e:
        logger.error(f"Error parsing date: {e}")
        response_text = (
            f"{session.title} · Вопрос {session.current_question_index + 1}/{len(session.questions)}\n\n"
            f"*{question.text}*\n\n"
            f"✅ *Ответ сохранен*\n\n"
            f"📅 *Ваш ответ:* {answer_display}"
        )
        keyboard = date_picker.generate_calendar(
            view_mode="year", 
            has_previous=session.current_question_index > 0
        )
    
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