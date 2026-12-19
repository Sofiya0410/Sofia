import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path


class Deal:
    """Базовый класс для сделки с недвижимостью."""

    def __init__(self, data):
        self.__contract_id = data["contract_id"]
        self.property_type = data["property_type"]
        self.deal_type = data["deal_type"]
        self.client_name = data["client_name"]
        self.agent_name = data["agent_name"]
        self.status = data["status"]
        self.start_date = data["start_date"]
        self.end_date = data["end_date"]
        self.price = float(data["price"])
        self.area_sqm = float(data["area_sqm"])

    def get_contract_id(self):
        """Возвращает приватный идентификатор договора."""
        return self.__contract_id

    def __str__(self):
        return (
            f"Сделка {self.__contract_id}: {self.deal_type}, "
            f"{self.property_type}, статус: {self.status}"
        )

    def __eq__(self, other):
        if not isinstance(other, Deal):
            return NotImplemented
        return self.__contract_id == other.__contract_id


class SaleDeal(Deal):
    """Сделка купли-продажи недвижимости."""


class RentalDeal(Deal):
    """Сделка аренды недвижимости."""

    def get_rental_months(self):
        """Вычисляет продолжительность аренды в месяцах."""
        start = datetime.strptime(self.start_date, "%d.%m.%Y")
        end = datetime.strptime(self.end_date, "%d.%m.%Y")

        months = (end.year - start.year) * 12 + end.month - start.month
        if end.day > start.day:
            months += 1
        return max(months, 0)

    def get_total_rent(self):
        """Возвращает общую стоимость аренды за весь срок."""
        return self.price * self.get_rental_months()


def load_data(file_path):
    """Читает данные из JSON и создает объекты сделок."""
    with open(file_path, "r", encoding="utf-8") as file:
        records = json.load(file)

    deals = []
    for record in records:
        deal_type = record["deal_type"]
        if deal_type == "Sale":
            deals.append(SaleDeal(record))
        elif deal_type == "Rental":
            deals.append(RentalDeal(record))
        else:
            deals.append(Deal(record))
    return deals


def count_deals(deals):
    """Считает сделки по типам недвижимости, статусам и их сочетаниям."""
    property_types = ["Apartment", "House", "Office", "Commercial"]
    statuses = ["Active", "Completed", "Terminated"]

    by_property_type = {
        property_type: sum(
            deal.property_type == property_type for deal in deals
        )
        for property_type in property_types
    }
    by_status = {
        status: sum(deal.status == status for deal in deals)
        for status in statuses
    }
    by_property_type_and_status = {
        property_type: {
            status: sum(
                deal.property_type == property_type and deal.status == status
                for deal in deals
            )
            for status in statuses
        }
        for property_type in property_types
    }

    return {
        "by_property_type": by_property_type,
        "by_status": by_status,
        "by_property_type_and_status": by_property_type_and_status,
    }


def find_top_sale_agent(deals):
    """Находит агента с наибольшей суммой завершенных продаж."""
    sales_by_agent = defaultdict(float)

    for deal in deals:
        if isinstance(deal, SaleDeal) and deal.status == "Completed":
            sales_by_agent[deal.agent_name] += deal.price

    if not sales_by_agent:
        return {"agent_name": None, "total_sales_amount": 0}

    agent_name = max(sales_by_agent, key=sales_by_agent.get)
    return {
        "agent_name": agent_name,
        "total_sales_amount": sales_by_agent[agent_name],
    }


def find_top_rental_client(deals):
    """Находит клиента с наибольшими расходами на завершенную аренду."""
    rent_by_client = defaultdict(float)

    for deal in deals:
        if isinstance(deal, RentalDeal) and deal.status == "Completed":
            rent_by_client[deal.client_name] += deal.get_total_rent()

    if not rent_by_client:
        return {"client_name": None, "total_rental_spent": 0}

    client_name = max(rent_by_client, key=rent_by_client.get)
    return {
        "client_name": client_name,
        "total_rental_spent": rent_by_client[client_name],
    }


def calculate_average_price_per_sqm(deals):
    """Считает среднюю цену квадратного метра по завершенным продажам."""
    property_types = ["Apartment", "House", "Office", "Commercial"]
    prices_per_sqm = defaultdict(list)

    for deal in deals:
        if (
            isinstance(deal, SaleDeal)
            and deal.status == "Completed"
            and deal.area_sqm > 0
        ):
            prices_per_sqm[deal.property_type].append(
                deal.price / deal.area_sqm
            )

    return {
        property_type: (
            round(
                sum(prices_per_sqm[property_type])
                / len(prices_per_sqm[property_type]),
                2,
            )
            if prices_per_sqm[property_type]
            else None
        )
        for property_type in property_types
    }


def save_result(result, file_path):
    """Записывает результат в JSON-файл."""
    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(result, file, ensure_ascii=False, indent=4)


def main():
    """Запускает обработку входных данных."""
    folder = Path(__file__).resolve().parent
    input_path = folder / "V_14_data.json"
    output_path = folder / "result.json"

    try:
        deals = load_data(input_path)

        result = {
            "deal_counts": count_deals(deals),
            "top_sale_agent": find_top_sale_agent(deals),
            "top_rental_client": find_top_rental_client(deals),
            "average_price_per_sqm_by_property_type":
                calculate_average_price_per_sqm(deals),
        }

        save_result(result, output_path)
        print("Результат успешно записан в result.json")

    except FileNotFoundError:
        print("Ошибка: входной файл V_14_data.json не найден.")
    except json.JSONDecodeError:
        print("Ошибка: входной файл содержит некорректный JSON.")
    except KeyError as error:
        print(f"Ошибка: в данных отсутствует обязательный ключ {error}.")
    except (ValueError, TypeError) as error:
        print(f"Ошибка обработки данных: {error}")


if __name__ == "__main__":
    main()
