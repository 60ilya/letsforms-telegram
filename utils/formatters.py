from typing import Any


def format_answer_display(answer: Any, question_type: str) -> str:
    """Форматирование ответа для отображения"""
    if answer is None:
        return "—"
    
    if question_type == 'scale':
        return f"⭐ {answer}/10"
    elif question_type == 'number':
        # Форматируем число (убираем лишние нули)
        if isinstance(answer, float):
            # Если это целое число в float формате (например, 4.0)
            if answer.is_integer():
                return str(int(answer))
            # Округляем до 2 знаков после запятой
            return f"{answer:.2f}".rstrip('0').rstrip('.')
        return str(answer)
    elif question_type in ['single_choice', 'select']:
        return f"`{answer}`"
    elif question_type == 'multiple_choice':
        if isinstance(answer, list):
            return ", ".join([f"`{item}`" for item in answer])
        return f"`{answer}`"
    elif question_type == 'date':
        return f"📅 {answer}"
    else:
        if isinstance(answer, str) and len(answer) > 50:
            return f"{answer[:50]}..."
        return str(answer)