# handlers/common.py
from aiogram import Router
from aiogram.types import Message
from aiogram.filters import Command
from services.form_manager import form_manager

router = Router()

@router.message(Command("cancel"))
async def cancel_handler(message: Message):
    """Обработчик отмены"""
    form_manager.end_session(message.from_user.id)
    await message.answer(
        "❌ Прохождение формы отменено.",
        reply_markup=None
    )