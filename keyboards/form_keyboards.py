# keyboards/form_keyboards.py
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from typing import List, Optional

def get_choice_keyboard(options: List[str], selected: List[str] = None, multiple: bool = False, is_required: bool = False, has_previous: bool = True, has_next: bool = True) -> InlineKeyboardMarkup:
    """Клавиатура для выбора вариантов"""
    if selected is None:
        selected = []
    
    # Создаем клавиатуру для вариантов ответов
    inline_keyboard = []
    for option in options:
        prefix = "☑️ " if option in selected else ""
        callback_data = f"select:{option}"
        if multiple:
            callback_data = f"toggle:{option}"
        
        # Каждый вариант - отдельная строка
        inline_keyboard.append([InlineKeyboardButton(
            text=f"{prefix}{option}",
            callback_data=callback_data
        )])
    
    # Добавляем строку с кнопками навигации
    navigation_row = []
    if has_previous:
        navigation_row.append(InlineKeyboardButton(text="⬅️ Назад", callback_data="prev_question"))
        
    if selected or not is_required:
        if has_next:
            navigation_row.append(InlineKeyboardButton(text="Далее ➡️", callback_data="next_question"))
        else:
            navigation_row.append(InlineKeyboardButton(text="✅ Завершить", callback_data="finish_form"))
    
    # Добавляем строку навигации только если есть хотя бы одна кнопка
    if navigation_row:
        inline_keyboard.append(navigation_row)
    
    return InlineKeyboardMarkup(inline_keyboard=inline_keyboard)

def get_navigation_keyboard(has_previous: bool = True, has_next: bool = True, is_required: bool = False, is_answered: bool = False) -> InlineKeyboardMarkup:
    """Клавиатура для навигации вопросов без выбора ответа"""
    keyboard = []
    
    # Навигация
    navigation_row = []
    if has_previous:
        navigation_row.append(InlineKeyboardButton(text="⬅️ Назад", callback_data="prev_question"))
        
    if is_answered or not is_required:
        if has_next:
            navigation_row.append(InlineKeyboardButton(text="Далее ➡️", callback_data="next_question"))
        else:
            navigation_row.append(InlineKeyboardButton(text="✅ Завершить", callback_data="finish_form"))
    
    if navigation_row:
        keyboard.append(navigation_row)
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def get_continue_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура для информационных блоков"""
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="➡️ Продолжить", callback_data="next_question")
    ]])
    
def get_scale_keyboard(
    selected_value: Optional[int] = None,
    is_required: bool = False,
    has_previous: bool = True,
    has_next: bool = True
) -> InlineKeyboardMarkup:
    """Клавиатура для оценки от 1 до 10 (2 ряда по 5 кнопок)"""
    inline_keyboard = []
    
    # Первый ряд: 1-5
    row1 = []
    for i in range(1, 6):
        if selected_value == i:
            text = f"✅ {i}"
        else:
            text = str(i)
        
        row1.append(InlineKeyboardButton(
            text=text,
            callback_data=f"scale_select:{i}"
        ))
    inline_keyboard.append(row1)
    
    # Второй ряд: 6-10
    row2 = []
    for i in range(6, 11):
        if selected_value == i:
            text = f"✅ {i}"
        else:
            text = str(i)
        
        row2.append(InlineKeyboardButton(
            text=text,
            callback_data=f"scale_select:{i}"
        ))
    inline_keyboard.append(row2)
    
    # Добавляем строку с кнопками навигации
    navigation_row = []
    if has_previous:
        navigation_row.append(InlineKeyboardButton(
            text="⬅️ Назад", 
            callback_data="prev_question"
        ))
        
    if selected_value is not None or not is_required:
        if has_next:
            navigation_row.append(InlineKeyboardButton(
                text="Далее ➡️", 
                callback_data="next_question"
            ))
        else:
            navigation_row.append(InlineKeyboardButton(
                text="✅ Завершить", 
                callback_data="finish_form"
            ))
    
    # Добавляем строку навигации только если есть хотя бы одна кнопка
    if navigation_row:
        inline_keyboard.append(navigation_row)
    
    return InlineKeyboardMarkup(inline_keyboard=inline_keyboard)