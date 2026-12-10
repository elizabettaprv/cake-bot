# tool_loop.py — полный круг tool use:
# сообщение клиента → модель просит save_lead → наш код сохраняет → модель отвечает клиенту
import json
import uuid
import anthropic
from dotenv import load_dotenv

load_dotenv()                          # берёт ключ API из .env
client = anthropic.Anthropic()

with open("tools/save_lead.json", encoding="utf-8") as f:
    save_lead = json.load(f)           # спецификация инструмента — «меню» для модели

MODEL = "claude-haiku-5-5"
system = "Ты консультант кондитерской. Сегодня: 2026-11-26, четверг. Часовой пояс: Europe/Madrid."

# имитация вебхука WhatsApp: текст уходит модели, номер остаётся у кода
message = "Здравствуйте, я Анна. Хочу шоколадный торт на день рождения в эту субботу. Да, оформите заявку."  # text.body
contact = "+34600000000"                                                                                     # from  # НОВОЕ


def run_save_lead(lead, contact):                            # НОВОЕ: контакт приходит от кода, не от модели
    """Наш код выполняет инструмент. Пока просто дописывает лид строкой в файл."""
    lead_id = str(uuid.uuid4())[:8]                          # короткий случайный номер заявки
    record = {"lead_id": lead_id, "contact": contact, **lead}   # НОВОЕ: номер кладёт код
    with open("leads.jsonl", "a", encoding="utf-8") as f:    # "a" — дописать в конец, не затирая
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return {"status": "saved", "lead_id": lead_id}           # модели НЕ возвращаем номер


messages = [{"role": "user", "content": message}]            # сообщение 1: Анна

# --- Вызов 1: модель решает, нужен ли инструмент ---
response = client.messages.create(
    model=MODEL, max_tokens=500, system=system,
    tools=[save_lead], messages=messages,
)
print("вызов 1, stop_reason:", response.stop_reason)

if response.stop_reason == "tool_use":
    # записываем в протокол то, что модель только что сказала
    messages.append({"role": "assistant", "content": response.content})   # сообщение 2

    # ищем «заказ» модели среди блоков ответа
    tool_block = None
    for block in response.content:
        if block.type == "tool_use":
            tool_block = block
    print("модель просит:", tool_block.name, tool_block.input)

    result = run_save_lead(tool_block.input, contact)        # НОВОЕ: передаём номер вторым аргументом
    print("результат кода:", result)

    messages.append({                                        # сообщение 3: наш ответ модели
        "role": "user",
        "content": [{
            "type": "tool_result",
            "tool_use_id": tool_block.id,                    # связка с конкретным вызовом
            "content": json.dumps(result, ensure_ascii=False),
        }],
    })

    # смотрим протокол целиком — номера телефона здесь быть не должно
    print("\n--- протокол перед вызовом 2 ---")
    for m in messages:
        print(m["role"], "→", m["content"])
    print("---\n")

    # --- Вызов 2: модель видит результат и пишет клиенту ---
    response = client.messages.create(
        model=MODEL, max_tokens=500, system=system,
        tools=[save_lead], messages=messages,
    )
    print("вызов 2, stop_reason:", response.stop_reason)

for block in response.content:
    if block.type == "text":
        print("ответ клиенту:", block.text)