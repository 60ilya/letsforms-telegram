from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from services.form_manager import form_manager
from keyboards.form_keyboards import get_continue_keyboard
import logging

router = Router()
logger = logging.getLogger(__name__)

async def send_info_block(message: Message, session, edit_message_id: int = None):
    """Отправить информационный блок"""
    question = session.current_question
    
    text = f"ℹ️ Информация · Вопрос {session.current_question_index + 1}/{len(session.questions)}\n\n{question.text}"
    
    if edit_message_id:
        try:
            msg = await message.bot.edit_message_text(
                chat_id=message.chat.id,
                message_id=edit_message_id,
                text=text,
                reply_markup=get_continue_keyboard()
            )
            # Сохраняем ID отредактированного сообщения
            session.current_question_message_id = edit_message_id
        except Exception as e:
            logger.error(f"Error editing message: {e}")
            msg = await message.answer(text, reply_markup=get_continue_keyboard())
            # Сохраняем ID нового сообщения
            session.current_question_message_id = msg.message_id
    else:
        msg = await message.answer(text, reply_markup=get_continue_keyboard())
        # Сохраняем ID нового сообщения
        session.current_question_message_id = msg.message_id
    
    # Возвращаем ID сообщения для использования в других функциях
    return session.current_question_message_id

async def finish_form(message: Message, session, message_id: int = None):
    """Завершить форму и отправить ответы"""
    try:
        # Используем сохраненный message_id, если он не передан явно
        if message_id is None:
            message_id = getattr(session, 'current_question_message_id', None)
        
        success = await form_manager.submit_answers(session)
        
        if success:
            text = "✅ Спасибо! Форма успешно заполнена.\n\nВаши ответы сохранены."
        else:
            text = "❌ Произошла ошибка при сохранении ответов.\nПожалуйста, попробуйте позже."
        
        if message_id:
            # Пытаемся отредактировать текущее сообщение
            try:
                edited_msg = await message.bot.edit_message_text(
                    chat_id=message.chat.id,
                    message_id=message_id,
                    text=text
                )
                logger.info(f"Successfully edited finish message: {message_id}")
            except Exception as e:
                logger.error(f"Error editing finish message: {e}")
                # Если не удалось отредактировать, отправляем новое сообщение
                new_msg = await message.answer(text)
                logger.info(f"Sent new finish message: {new_msg.message_id}")
        else:
            # Если нет message_id, просто отправляем новое сообщение
            new_msg = await message.answer(text)
            logger.info(f"Sent new finish message (no message_id): {new_msg.message_id}")
            
    except Exception as e:
        logger.error(f"Error finishing form: {e}")
        error_text = "❌ Произошла ошибка при завершении формы"
        
        # Используем сохраненный message_id для ошибки
        error_message_id = getattr(session, 'current_question_message_id', None) if message_id is None else message_id
        
        if error_message_id:
            try:
                await message.bot.edit_message_text(
                    chat_id=message.chat.id,
                    message_id=error_message_id,
                    text=error_text
                )
            except Exception as e2:
                logger.error(f"Error editing error message: {e2}")
                await message.answer(error_text)
        else:
            await message.answer(error_text)
    
    finally:
        # Завершаем сессию в любом случае
        form_manager.end_session(session.user_id)