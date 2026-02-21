from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from datetime import datetime, date
from typing import Optional, Tuple
import calendar

class DatePicker:
    """Календарь для выбора даты с блоками по 12 лет"""
    
    def __init__(self, allow_future: bool = True):
        self.current_date = datetime.now()
        self.current_year = self.current_date.year
        self.current_month = self.current_date.month
        self.current_day = self.current_date.day
        
        # Настройки
        self.min_year = 2000
        self.max_year = self.current_year + 10
        self.allow_future = allow_future
        
        # Месяцы на русском
        self.month_names = [
            'Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь',
            'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь'
        ]
        
        # Сокращенные месяцы для кнопок
        self.month_short = [
            'Янв', 'Фев', 'Мар', 'Апр', 'Май', 'Июн',
            'Июл', 'Авг', 'Сен', 'Окт', 'Ноя', 'Дек'
        ]
        
        # Дни недели на русском
        self.week_days = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']
    
    def generate_calendar(
        self, 
        view_mode: str = "year",
        selected_year: Optional[int] = None,
        selected_month: Optional[int] = None,
        selected_day: Optional[int] = None,
        show_next_button: bool = False,
        has_previous: bool = False
    ) -> InlineKeyboardMarkup:
        """Генерация календаря с разными режимами просмотра"""
        
        if view_mode == "year":
            return self._build_year_selector(selected_year, show_next_button, has_previous)
        elif view_mode == "month":
            if selected_year:
                return self._build_month_selector(selected_year, show_next_button, has_previous)
        elif view_mode == "day":
            if selected_year and selected_month:
                return self._build_day_calendar(
                    selected_year, 
                    selected_month, 
                    selected_day, 
                    show_next_button,
                    has_previous  # Передаем параметр has_previous
                )
        
        # По умолчанию показываем селектор года
        return self._build_year_selector(selected_year)
    
    def _build_year_selector(self, selected_year: Optional[int] = None, show_next_button: bool = False, has_previous: bool = False) -> InlineKeyboardMarkup:
        """Селектор года с блоками по 12 лет"""
        builder = InlineKeyboardBuilder()
        
        # Определяем текущий блок лет для отображения
        if selected_year:
            display_year = selected_year
        else:
            display_year = self.current_year
        
        # Находим начало блока (кратно 12)
        block_start = (display_year // 12) * 12
        block_end = block_start + 11
        
        # Верхняя навигация по блокам лет
        prev_block_start = max(self.min_year, block_start - 12)
        next_block_start = min(self.max_year - 11, block_start + 12) if self.allow_future else block_start
        
        builder.row(
            InlineKeyboardButton(
                text="◀️",
                callback_data=f"date_year_{prev_block_start}" if block_start > self.min_year else "date_nav"
            ),
            InlineKeyboardButton(
                text=f"{block_start}-{block_end}",
                callback_data="date_nav"
            ),
            InlineKeyboardButton(
                text="▶️",
                callback_data=f"date_year_{next_block_start}" if (self.allow_future and block_start < self.max_year - 11) else "date_nav"
            )
        )
        
        # Года в блоке (12 лет)
        years = []
        for year in range(block_start, block_start + 12):
            if self.min_year <= year <= self.max_year:
                # Проверяем будущий год
                if not self.allow_future and year > self.current_year:
                    years.append(InlineKeyboardButton(
                        text=" ",
                        callback_data="date_nav"
                    ))
                else:
                    years.append(InlineKeyboardButton(
                        text=str(year),
                        callback_data=f"date_month_{year}"
                    ))
            else:
                years.append(InlineKeyboardButton(
                    text=" ",
                    callback_data="date_nav"
                ))
        
        # Распределяем года по строкам (по 4 в строке)
        for i in range(0, 12, 4):
            builder.row(*years[i:i+4])
        
        # Кнопка текущей даты
        builder.row(
            InlineKeyboardButton(
                text="📌 Сегодня",
                callback_data=f"date_select_{self.current_year}-{self.current_month:02d}-{self.current_day:02d}"
            )
        )
        
        # Кнопки навигации (Назад и Далее)
        navigation_buttons = []
        
        # Кнопка "Назад" если есть предыдущий вопрос
        if has_previous:
            navigation_buttons.append(InlineKeyboardButton(
                text="⬅️ Назад",
                callback_data="prev_question"
            ))
        
        # Кнопка "Далее" только если показана
        if show_next_button:
            navigation_buttons.append(InlineKeyboardButton(
                text="Далее ➡️",
                callback_data="next_question"
            ))
        
        # Добавляем строку с кнопками навигации, если есть хотя бы одна кнопка
        if navigation_buttons:
            builder.row(*navigation_buttons)
        
        return builder.as_markup()
    
    def _build_month_selector(self, selected_year: int, show_next_button: bool = False, has_previous: bool = False) -> InlineKeyboardMarkup:
        """Селектор месяца для выбранного года"""
        builder = InlineKeyboardBuilder()
        
        # Верхняя навигация
        prev_year = max(self.min_year, selected_year - 1)
        next_year = min(self.max_year, selected_year + 1) if self.allow_future else selected_year
        
        builder.row(
            InlineKeyboardButton(
                text="◀️",
                callback_data=f"date_year_{prev_year}"
            ),
            InlineKeyboardButton(
                text=str(selected_year),
                callback_data=f"date_year_{selected_year}"  # Нажатие на год - возврат к выбору года
            ),
            InlineKeyboardButton(
                text="▶️",
                callback_data=f"date_year_{next_year}" if (self.allow_future and selected_year < self.max_year) else "date_nav"
            )
        )
        
        # Месяцы (по 3 в строке)
        months = []
        for month_idx in range(12):
            month_num = month_idx + 1
            
            # Проверяем будущий месяц
            is_future_month = (selected_year > self.current_year) or \
                            (selected_year == self.current_year and month_num > self.current_month)
            
            if not self.allow_future and is_future_month:
                months.append(InlineKeyboardButton(
                    text=" ",
                    callback_data="date_nav"
                ))
            else:
                months.append(InlineKeyboardButton(
                    text=self.month_short[month_idx],
                    callback_data=f"date_day_{selected_year}_{month_num:02d}"
                ))
        
        # Распределяем по 3 месяца в строке
        for i in range(0, 12, 3):
            builder.row(*months[i:i+3])
        
        # Кнопка текущей даты
        builder.row(
            InlineKeyboardButton(
                text="📌 Сегодня",
                callback_data=f"date_select_{self.current_year}-{self.current_month:02d}-{self.current_day:02d}"
            )
        )
        
        # Кнопки навигации (Назад и Далее)
        navigation_buttons = []
        
        # Кнопка "Назад" если есть предыдущий вопрос
        if has_previous:
            navigation_buttons.append(InlineKeyboardButton(
                text="⬅️ Назад",
                callback_data="prev_question"
            ))
        
        # Кнопка "Далее" только если показана
        if show_next_button:
            navigation_buttons.append(InlineKeyboardButton(
                text="Далее ➡️",
                callback_data="next_question"
            ))
        
        # Добавляем строку с кнопками навигации, если есть хотя бы одна кнопка
        if navigation_buttons:
            builder.row(*navigation_buttons)
        
        return builder.as_markup()
    
    def _build_day_calendar(
        self, 
        year: int, 
        month: int, 
        selected_day: Optional[int] = None,
        show_next_button: bool = False,
        has_previous: bool = False
    ) -> InlineKeyboardMarkup:
        """Календарь дней для выбранного года и месяца"""
        builder = InlineKeyboardBuilder()
        
        # Навигация по месяцам
        prev_month = month - 1
        prev_year = year
        if prev_month < 1:
            prev_month = 12
            prev_year -= 1
        
        next_month = month + 1
        next_year = year
        if next_month > 12:
            next_month = 1
            next_year += 1
        
        # Проверяем, разрешена ли навигация
        show_prev = True
        show_next = self.allow_future
        
        if not self.allow_future:
            is_next_future = (next_year > self.current_year) or \
                        (next_year == self.current_year and next_month > self.current_month)
            show_next = not is_next_future
        
        # Верхняя навигация
        builder.row(
            InlineKeyboardButton(
                text="◀️" if show_prev else " ",
                callback_data="date_nav" if not show_prev else f"date_day_{prev_year}_{prev_month:02d}"
            ),
            InlineKeyboardButton(
                text=f"{self.month_names[month-1]} {year}",
                callback_data=f"date_month_{year}"  # Нажатие на месяц+год - возврат к выбору месяца
            ),
            InlineKeyboardButton(
                text="▶️" if show_next else " ",
                callback_data="date_nav" if not show_next else f"date_day_{next_year}_{next_month:02d}"
            )
        )
        
        # Дни недели
        builder.row(*[
            InlineKeyboardButton(text=day, callback_data="date_nav")
            for day in self.week_days
        ])
        
        # Дни месяца
        cal = calendar.monthcalendar(year, month)
        for week in cal:
            row = []
            for day in week:
                if day == 0:
                    row.append(InlineKeyboardButton(
                        text=" ",
                        callback_data="date_nav"
                    ))
                else:
                    is_future_day = (year > self.current_year) or \
                                (year == self.current_year and month > self.current_month) or \
                                (year == self.current_year and month == self.current_month and day > self.current_day)
                    
                    is_today = (year == self.current_year and month == self.current_month and day == self.current_day)
                    is_selected = (selected_day == day)
                    
                    # Проверяем, можно ли выбрать день
                    if not self.allow_future and is_future_day and not is_today:
                        row.append(InlineKeyboardButton(
                            text=" ",
                            callback_data="date_nav"
                        ))
                    else:
                        date_str = f"{year}-{month:02d}-{day:02d}"
                        
                        # Форматируем текст кнопки
                        if is_selected:
                            button_text = f"✅ {day}"
                        elif is_today:
                            button_text = f"📍 {day}"
                        else:
                            button_text = str(day)
                        
                        row.append(InlineKeyboardButton(
                            text=button_text,
                            callback_data=f"date_select_{date_str}"
                        ))
            builder.row(*row)
        
        # Кнопка текущей даты
        builder.row(
            InlineKeyboardButton(
                text="📌 Сегодня",
                callback_data=f"date_select_{self.current_year}-{self.current_month:02d}-{self.current_day:02d}"
            )
        )
        
        # Кнопки навигации (Назад и Далее)
        navigation_buttons = []
        
        # Кнопка "Назад" если есть предыдущий вопрос
        if has_previous:
            navigation_buttons.append(InlineKeyboardButton(
                text="⬅️ Назад",
                callback_data="prev_question"
            ))
        
        # Кнопка "Далее" только если показана
        if show_next_button:
            navigation_buttons.append(InlineKeyboardButton(
                text="Далее ➡️",
                callback_data="next_question"
            ))
        
        # Добавляем строку с кнопками навигации, если есть хотя бы одна кнопка
        if navigation_buttons:
            builder.row(*navigation_buttons)
        
        return builder.as_markup()
    
    @staticmethod
    def parse_callback_data(callback_data: str) -> Tuple[str, dict]:
        """Парсинг callback_data для календаря"""
        parts = callback_data.split('_')
        
        if len(parts) < 2:
            return "unknown", {}
        
        action = parts[1]
        result = {"action": action}
        
        if action == "year" and len(parts) > 2:
            try:
                result["year"] = int(parts[2])
                result["view"] = "year"
            except (ValueError, IndexError):
                result["view"] = "unknown"
                
        elif action == "month" and len(parts) > 2:
            try:
                result["year"] = int(parts[2])
                result["view"] = "month"
            except (ValueError, IndexError):
                result["view"] = "unknown"
                
        elif action == "day" and len(parts) > 3:
            try:
                result["year"] = int(parts[2])
                result["month"] = int(parts[3])
                result["view"] = "day"
            except (ValueError, IndexError):
                result["view"] = "unknown"
                
        elif action == "select" and len(parts) > 2:
            result["date"] = parts[2]
            result["view"] = "selected"
            
        elif action == "next":
            result["view"] = "next"
            
        elif action == "nav":
            result["view"] = "nav"
            
        else:
            result["view"] = "unknown"
        
        return action, result
    
    def validate_date(self, date_str: str, allow_future: Optional[bool] = None) -> bool:
        """Валидация даты"""
        try:
            selected_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            today = date.today()
            
            if allow_future is None:
                allow_future = self.allow_future
            
            if not allow_future and selected_date > today:
                return False
            
            return True
        except:
            return False