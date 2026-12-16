import json
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

LEADS_FILE = "leads.jsonl"


def find_lead(lead_id):
    """Ищет заявку по lead_id. Возвращает ПОСЛЕДНЮЮ версию или None."""
    latest = None
    try:
        with open(LEADS_FILE, encoding="utf-8") as f:   # режим чтения (по умолчанию "r")
            for line in f:                               # идём по всем строкам сверху вниз
                record = json.loads(line)                # строка JSON → словарь
                if record.get("lead_id") == lead_id:
                    latest = record                      # каждая следующая версия перезаписывает переменную
    except FileNotFoundError:                            # файла ещё нет → заявок нет
        return None
    return latest                                        # после цикла здесь самая свежая версия


def run_save_lead(lead, contact):
    """lead — поля от модели, contact — номер из канала (подставляет код)."""
    lead_id = lead.get("lead_id")

    if lead_id is None:
        # Ветка 1: новая заявка
        lead_id = str(uuid.uuid4())[:8]
        record = dict(lead)                              # копия полей от модели
        status = "created"
    else:
        existing = find_lead(lead_id)
        # Ветки 3 и 4: не найдена ИЛИ чужая → один и тот же ответ (защита от перебора)
        if existing is None or existing.get("contact") != contact:
            return {"status": "error", "reason": "lead_not_found"}
        # Ветка 2: своя заявка → старые поля + новые поверх
        record = {**existing, **lead}
        status = "updated"

    record["lead_id"] = lead_id
    record["contact"] = contact                          # всегда из канала, не от модели
    record["saved_at"] = datetime.now(ZoneInfo("Europe/Madrid")).isoformat(timespec="seconds")  # время версии по Мадриду 

    with open(LEADS_FILE, "a", encoding="utf-8") as f:   # "a" — только дописываем
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

    return {"status": status, "lead_id": lead_id}        # контакт модели не возвращаем