from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, date
from pathlib import Path
from threading import RLock
from typing import Any, Dict, Iterable, List, Optional


class ValidationError(ValueError):
    """Ошибка валидации данных."""


class DrinkSaleStore:
    """JSON-хранилище для записей о продажах напитков."""

    REQUIRED_FIELDS = {
        "drink_name",
        "drink_type",
        "category",
        "location",
        "date",
        "price_rub",
        "quantity_sold",
        "customer_count",
        "payment_method",
    }

    NUMERIC_FIELDS = {
        "price_rub",
        "quantity_sold",
        "total_revenue",
        "customer_count",
        "profit_margin_percent",
        "top_selling_hour",
    }

    DRINK_TYPES = ["газированный", "сок", "вода", "энергетик", "алкоголь", "чай", "кофе"]
    CATEGORIES = ["прохладительный", "горячий", "алкогольный"]
    PAYMENT_METHODS = ["наличные", "карта", "онлайн"]

    def __init__(self, data_file: Optional[Path] = None) -> None:
        base_dir = Path(__file__).resolve().parent.parent
        default_path = base_dir / "data" / "drink_sales.json"
        self.data_file = Path(data_file or default_path)
        self.data_file.parent.mkdir(parents=True, exist_ok=True)
        self._lock = RLock()
        if not self.data_file.exists():
            self._write([])

    # ------------------------------------------------------------------
    # CRUD методы
    # ------------------------------------------------------------------
    def list(
            self,
            sort_by: Optional[str] = None,
            order: str = "asc",
            filters: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        items = self._read()

        # Применение фильтров
        if filters:
            for key, value in filters.items():
                if value in (None, ""):
                    continue
                items = [
                    item for item in items
                    if str(item.get(key, "")).lower() == str(value).lower()
                ]

        # Автоматически вычисляем total_revenue если его нет
        for item in items:
            if "total_revenue" not in item:
                price = item.get("price_rub", 0)
                quantity = item.get("quantity_sold", 0)
                item["total_revenue"] = round(price * quantity, 2)

        # Сортировка
        if sort_by and items:
            if sort_by not in items[0]:
                raise ValidationError(f"Неизвестное поле для сортировки '{sort_by}'")
            reverse = order.lower() == "desc"
            items.sort(key=lambda item: self._sort_key(item.get(sort_by)), reverse=reverse)

        return items

    def get(self, sale_id: str) -> Optional[Dict[str, Any]]:
        return next((item for item in self._read() if item.get("id") == sale_id), None)

    def create(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        data = self._normalize_payload(payload)
        data["id"] = self._generate_id(data)

        # Автоматически вычисляем total_revenue
        price = data.get("price_rub", 0)
        quantity = data.get("quantity_sold", 0)
        data["total_revenue"] = round(price * quantity, 2)

        with self._lock:
            items = self._read()
            if any(item["id"] == data["id"] for item in items):
                # Генерируем новый ID если коллизия
                data["id"] = self._generate_id(data, force_unique=True)
            items.append(data)
            self._write(items)

        return data

    def update(self, sale_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock:
            items = self._read()
            index = self._index_of(items, sale_id)
            updated = {**items[index], **self._normalize_payload(payload, partial=True)}

            # Пересчитываем total_revenue если изменились цена или количество
            if "price_rub" in payload or "quantity_sold" in payload:
                price = updated.get("price_rub", 0)
                quantity = updated.get("quantity_sold", 0)
                updated["total_revenue"] = round(price * quantity, 2)

            items[index] = updated
            self._write(items)

        return updated

    def delete(self, sale_id: str) -> None:
        with self._lock:
            items = self._read()
            index = self._index_of(items, sale_id)
            del items[index]
            self._write(items)

    def stats(self) -> Dict[str, Dict[str, float]]:
        """Базовая статистика по числовым полям."""
        items = self._read()
        stats: Dict[str, Dict[str, float]] = {}

        for field in self.NUMERIC_FIELDS:
            numbers = [
                float(item[field])
                for item in items
                if self._is_number(item.get(field))
            ]
            if numbers:
                stats[field] = {
                    "count": len(numbers),
                    "min": min(numbers),
                    "max": max(numbers),
                    "avg": round(sum(numbers) / len(numbers), 3),
                    "sum": round(sum(numbers), 2),
                }

        stats["total_sales"] = {"count": len(items)}
        return stats

    def revenue_by_type(self) -> Dict[str, float]:
        """Выручка по типам напитков."""
        items = self._read()
        revenue_by_type = {}

        for item in items:
            drink_type = item.get("drink_type", "неизвестно")
            total = item.get("total_revenue", 0)
            if not self._is_number(total):
                continue
            revenue_by_type[drink_type] = revenue_by_type.get(drink_type, 0) + float(total)

        # Сортируем по убыванию выручки
        return dict(sorted(revenue_by_type.items(), key=lambda x: x[1], reverse=True))

    def daily_report(self, target_date: Optional[str] = None) -> Dict[str, Any]:
        """Отчёт по продажам за день."""
        if not target_date:
            target_date = datetime.now().strftime("%Y-%m-%d")

        items = self._read()
        daily_items = [item for item in items if item.get("date") == target_date]

        if not daily_items:
            return {"date": target_date, "message": "Нет продаж за этот день"}

        total_revenue = sum(item.get("total_revenue", 0) for item in daily_items)
        total_quantity = sum(item.get("quantity_sold", 0) for item in daily_items)
        unique_drinks = len(set(item.get("drink_name") for item in daily_items))

        # Самый популярный напиток
        drink_counts = {}
        for item in daily_items:
            name = item.get("drink_name", "")
            quantity = item.get("quantity_sold", 0)
            drink_counts[name] = drink_counts.get(name, 0) + quantity

        top_drink = max(drink_counts.items(), key=lambda x: x[1]) if drink_counts else ("нет данных", 0)

        return {
            "date": target_date,
            "total_sales": len(daily_items),
            "total_revenue": round(total_revenue, 2),
            "total_quantity_sold": total_quantity,
            "unique_drinks": unique_drinks,
            "top_drink": {
                "name": top_drink[0],
                "quantity_sold": top_drink[1]
            },
            "average_receipt": round(total_revenue / len(daily_items), 2) if daily_items else 0,
            "sales_by_hour": self._sales_by_hour(daily_items)
        }

    def _sales_by_hour(self, items: List[Dict[str, Any]]) -> Dict[int, int]:
        """Продажи по часам."""
        hour_counts = {}
        for item in items:
            hour = item.get("top_selling_hour")
            if hour and isinstance(hour, (int, float)):
                hour_int = int(hour)
                hour_counts[hour_int] = hour_counts.get(hour_int, 0) + 1
        return dict(sorted(hour_counts.items()))

    # ------------------------------------------------------------------
    # Внутренние методы
    # ------------------------------------------------------------------
    def _read(self) -> List[Dict[str, Any]]:
        try:
            with self.data_file.open("r", encoding="utf-8") as handler:
                return json.load(handler)
        except json.JSONDecodeError:
            # Восстановление при повреждённом JSON
            try:
                corrupt_path = self.data_file.with_suffix(self.data_file.suffix + ".corrupt")
                self.data_file.replace(corrupt_path)
            except Exception:
                pass
            self._write([])
            return []

    def _write(self, items: Iterable[Dict[str, Any]]) -> None:
        with self.data_file.open("w", encoding="utf-8") as handler:
            json.dump(list(items), handler, indent=2, ensure_ascii=False)

    def _normalize_payload(self, payload: Dict[str, Any], partial: bool = False) -> Dict[str, Any]:
        if not isinstance(payload, dict):
            raise ValidationError("Тело запроса должно быть JSON-объектом")

        data = {key: payload.get(key) for key in (payload.keys() | self.REQUIRED_FIELDS)}

        # Проверка обязательных полей
        if not partial:
            missing = [
                field for field in self.REQUIRED_FIELDS
                if data.get(field) in (None, "")
            ]
            if missing:
                raise ValidationError(
                    "Отсутствуют обязательные поля: " + ", ".join(sorted(missing))
                )

        # Валидация значений перечислений
        if "drink_type" in data and data["drink_type"]:
            if data["drink_type"] not in self.DRINK_TYPES:
                raise ValidationError(
                    f"Тип напитка должен быть одним из: {', '.join(self.DRINK_TYPES)}"
                )

        if "category" in data and data["category"]:
            if data["category"] not in self.CATEGORIES:
                raise ValidationError(
                    f"Категория должна быть одной из: {', '.join(self.CATEGORIES)}"
                )

        if "payment_method" in data and data["payment_method"]:
            if data["payment_method"] not in self.PAYMENT_METHODS:
                raise ValidationError(
                    f"Способ оплаты должен быть одним из: {', '.join(self.PAYMENT_METHODS)}"
                )

        # Валидация числовых полей
        for field in self.NUMERIC_FIELDS:
            value = data.get(field)
            if value in (None, ""):
                continue

            try:
                if field == "price_rub" or field == "total_revenue" or field == "profit_margin_percent":
                    data[field] = float(value)
                else:
                    data[field] = int(float(value))
            except (TypeError, ValueError):
                raise ValidationError(f"Поле '{field}' должно быть числом")

            # Проверка диапазонов
            if field == "profit_margin_percent" and (data[field] < 0 or data[field] > 100):
                raise ValidationError("Процент маржи должен быть между 0 и 100")
            if field == "top_selling_hour" and (data[field] < 0 or data[field] > 23):
                raise ValidationError("Час должен быть между 0 и 23")

        # Валидация даты
        if "date" in data and data["date"]:
            try:
                datetime.strptime(data["date"], "%Y-%m-%d")
            except ValueError:
                raise ValidationError("Дата должна быть в формате YYYY-MM-DD")

        # Обрезка строк
        for key, value in data.items():
            if key not in self.NUMERIC_FIELDS and isinstance(value, str):
                data[key] = value.strip()

        return {k: v for k, v in data.items() if v not in (None, "")}

    @staticmethod
    def _sort_key(value: Any) -> Any:
        if isinstance(value, str):
            return value.lower()
        return value

    @staticmethod
    def _is_number(value: Any) -> bool:
        try:
            float(value)
        except (TypeError, ValueError):
            return False
        return True

    def _generate_id(self, payload: Dict[str, Any], force_unique: bool = False) -> str:
        """Генерация ID для записи о продаже."""
        drink_name = str(payload.get("drink_name") or "напиток")
        sale_date = payload.get("date", "")

        # Извлекаем год и месяц из даты
        if sale_date and len(sale_date) >= 7:
            date_part = sale_date[:7].replace("-", "")  # "2024-05"
        else:
            date_part = datetime.now().strftime("%Y%m")

        # Создаем slug из названия напитка
        slug = re.sub(r'[^\w]+', '-', drink_name.lower(), flags=re.UNICODE)
        slug = re.sub(r'-+', '-', slug).strip('-_ ')

        if not slug:
            slug = "drink"

        # Ограничиваем длину
        slug = slug[:25]

        # Добавляем уникальный суффикс
        unique_suffix = str(uuid.uuid4())[:8]

        return f"sale-{date_part}-{slug}-{unique_suffix}"

    @staticmethod
    def _index_of(items: List[Dict[str, Any]], sale_id: str) -> int:
        for index, item in enumerate(items):
            if item.get("id") == sale_id:
                return index
        raise ValidationError(f"Продажа с id '{sale_id}' не найдена")