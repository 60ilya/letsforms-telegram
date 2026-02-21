from typing import Union, Tuple

def validate_text_answer(text: str, max_length: int = 4000) -> Tuple[bool, str]:
    """Валидация текстового ответа"""
    if not text.strip():
        return False, "Ответ не может быть пустым"
    
    if len(text) > max_length:
        return False, f"Ответ слишком длинный. Максимум {max_length} символов."
    
    return True, ""

def validate_numeric_answer(text: str, min_val: int = 1, max_val: int = 10) -> Tuple[bool, Union[int, str]]:
    """Валидация числового ответа"""
    try:
        value = int(text)
        if value < min_val or value > max_val:
            return False, f"Число должно быть от {min_val} до {max_val}"
        return True, value
    except ValueError:
        return False, "Пожалуйста, введите целое число"

def validate_number_answer(text: str, options: list = None) -> Tuple[bool, Union[str, float]]:
    """
    Валидация числового ответа
    options может содержать [min, max] диапазон
    """
    try:
        # Пытаемся преобразовать в число (дробное или целое)
        if '.' in text or ',' in text:
            # Заменяем запятую на точку для корректного парсинга
            text_normalized = text.replace(',', '.')
            value = float(text_normalized)
        else:
            value = int(text)
        
        # Если есть диапазон в options
        if options and isinstance(options, list) and len(options) == 2:
            min_val, max_val = options[0], options[1]
            
            # Проверяем, что это числа
            if not (isinstance(min_val, (int, float)) and isinstance(max_val, (int, float))):
                return True, value  # Если не числа, пропускаем проверку
            
            # Проверяем диапазон
            if min_val <= value <= max_val:
                return True, value
            else:
                min_display = int(min_val) if min_val.is_integer() else min_val
                max_display = int(max_val) if max_val.is_integer() else max_val
                return False, f"Число должно быть от {min_display} до {max_display}"
        
        return True, value
        
    except ValueError:
        return False, "Пожалуйста, введите корректное число"
    
def get_number_range_text(options: list = None) -> str:
    """Получить текст с диапазоном для числового вопроса"""
    if options and isinstance(options, list) and len(options) == 2:
        min_val, max_val = options[0], options[1]
        
        # Форматируем числа для отображения
        if isinstance(min_val, (int, float)) and isinstance(max_val, (int, float)):
            min_display = int(min_val) if isinstance(min_val, (int, float)) and min_val.is_integer() else min_val
            max_display = int(max_val) if isinstance(max_val, (int, float)) and max_val.is_integer() else max_val
            return f"от {min_display} до {max_display}"
    
    return ""

def is_number_range_option(options: list) -> bool:
    """Проверяет, является ли options диапазоном чисел"""
    if not options or not isinstance(options, list) or len(options) != 2:
        return False
    
    # Проверяем, что оба элемента - числа
    try:
        min_val = float(options[0]) if not isinstance(options[0], (int, float)) else options[0]
        max_val = float(options[1]) if not isinstance(options[1], (int, float)) else options[1]
        return isinstance(min_val, (int, float)) and isinstance(max_val, (int, float))
    except (ValueError, TypeError):
        return False

def validate_scale_answer(text: str) -> Tuple[bool, Union[str, int]]:
    """Валидация ответа для шкалы от 1 до 10"""
    try:
        value = int(text)
        if 1 <= value <= 10:
            return True, value
        return False, "Оценка должна быть от 1 до 10"
    except ValueError:
        return False, "Пожалуйста, введите целое число от 1 до 10"

def validate_date_answer(text: str) -> tuple[bool, str]:
    """Валидация даты"""
    
    from datetime import datetime 
    
    try:
        # Пробуем разные форматы даты
        formats = ["%d.%m.%Y", "%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"]
        
        for fmt in formats:
            try:
                date_obj = datetime.strptime(text, fmt)
                # Возвращаем в стандартном формате
                return True, date_obj.strftime("%Y-%m-%d")
            except ValueError:
                continue
        
        return False, "Неверный формат даты. Используйте ДД.ММ.ГГГГ"
    except Exception as e:
        return False, f"Ошибка валидации даты: {str(e)}"