from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import CommandStart, Command
from services.form_manager import form_manager
from services.api_client import api_client
import logging

router = Router()
logger = logging.getLogger(__name__)


@router.message(CommandStart())
async def cmd_start(message: Message):
    """Обработчик команды /start с автоматической авторизацией"""
    try:
        user = message.from_user
        user_id = user.id
        
        logger.info(f"User {user_id} started bot")
        
        # 1. Автоматическая авторизация пользователя
        telegram_data = {
            'id': user_id,
            'first_name': user.first_name or '',
            'last_name': user.last_name or '',
            'username': user.username or '',
            'is_bot': user.is_bot
        }
        
        auth_result = await api_client.authenticate_user(telegram_data)
        
        if not auth_result:
            logger.error(f"Failed to authenticate user {user_id}")
            # Продолжаем работу даже без авторизации
            # (на случай если API недоступен)
        
        # 2. Извлекаем hash из параметра start (если есть)
        args = message.text.split()
        if len(args) > 1 and args[1].startswith('form_'):
            hash = args[1].replace('form_', '')
            
            # Начинаем сессию формы
            session = await form_manager.start_form_session(user_id, hash)
            if session:
                from handlers.forms.router import start_form_flow
                await start_form_flow(message, session)
                return
        
        # 3. Если форма не указана - показываем стандартное сообщение
        await message.answer(
            "👋 Добро пожаловать в LetsForms Bot!\n\n"
            "Для прохождения опроса перейдите по специальной ссылке."
        )
    
    except Exception as e:
        logger.error(f"Error in start command: {e}", exc_info=True)
        await message.answer("❌ Произошла ошибка при запуске формы.")


@router.message(Command('test'))
async def cmd_test(message: Message):
    """Обработчик команды /test"""
    try:
        user = message.from_user
        user_id = user.id
        
        logger.info(f"User {user_id} started test command")
        
        # 1. Автоматическая авторизация пользователя (ТАК ЖЕ КАК В /start)
        telegram_data = {
            'id': user_id,
            'first_name': user.first_name or '',
            'last_name': user.last_name or '',
            'username': user.username or '',
            'is_bot': user.is_bot
        }
        
        auth_result = await api_client.authenticate_user(telegram_data)
        
        if not auth_result:
            logger.error(f"Failed to authenticate user {user_id} for test")
            # Продолжаем работу даже без авторизации
            # (на случай если API недоступен)
            # Можно добавить информационное сообщение в логи
            logger.warning(f"Test command continues without authentication for user {user_id}")
        
        # 2. Тестовая форма
        session = await form_manager.start_form_session(user_id, "AmHLoayn")
        if session:
            from handlers.forms.router import start_form_flow
            await start_form_flow(message, session)
            return
        else:
            # Если сессия не создана
            await message.answer(
                "❌ Не удалось запустить тестовую форму.\n"
                "Возможно, API недоступен или форма не найдена."
            )
    
    except Exception as e:
        logger.error(f"Error in test command: {e}", exc_info=True)
        await message.answer("❌ Произошла ошибка при запуске тестовой формы.")