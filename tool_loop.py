# tool_loop.py — полный круг tool use:
# сообщение клиента → модель просит save_lead → наш код сохраняет → модель отвечает клиенту
import json
import anthropic
from leads import run_save_lead
from dotenv import load_dotenv
from datetime import datetime
from zoneinfo import ZoneInfo

load_dotenv()                          # берёт ключ API из .env
client = anthropic.Anthropic()

with open("tools/save_lead.json", encoding="utf-8") as f:
    save_lead = json.load(f)           # спецификация инструмента — «меню» для модели

MODEL = "claude-haiku-5-5"
today = datetime.now(ZoneInfo("Europe/Madrid")).strftime("%Y-%m-%d, %A")   # то же, что в scratch, в одну строку
system = f"Ты консультант кондитерской. Сегодня: {today}. Часовой пояс: Europe/Madrid."

# имитация вебхука WhatsApp: текст уходит модели, номер остаётся у кода
message = "Здравствуйте, я Лусия. Хочу шоколадный торт на день рождения в эту субботу. Да, оформите заявку."  # text.body
contact = "+34600000000"                                                                                     # from  # НОВОЕ


messages = [{"role": "user", "content": message}]            # сообщение 1: Лусия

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

messages.append({"role": "assistant", "content": response.content})          # что бот ответил Лусии
messages.append({"role": "user", "content": "Ой, лучше на воскресенье"})     # что Лусия написала потом

print("\n=== тетрадка ===")
for m in messages:
    print(m["role"])                                                         # только кто говорил

response = client.messages.create(                       # третий вызов: модель читает все 5 записей
    model=MODEL, max_tokens=500, system=system,
    tools=[save_lead], messages=messages,
)
print("вызов 3, stop_reason:", response.stop_reason)
for block in response.content:
    if block.type == "tool_use":                             # модель просит инструмент
        print("модель просит:", block.input)
        result = run_save_lead(block.input, contact)         # исправляем заявку
        print("результат кода:", result)

        # действие 1: пишем в тетрадку просьбу модели и результат
        messages.append({"role": "assistant", "content": response.content})
        messages.append({"role": "user", "content": [{
            "type": "tool_result",
            "tool_use_id": block.id,                         # на какую просьбу отвечаем
            "content": json.dumps(result, ensure_ascii=False),
        }]})

        # действие 2: снова зовём модель
        response = client.messages.create(
            model=MODEL, max_tokens=500, system=system,
            tools=[save_lead], messages=messages,
        )
        print("вызов 4, stop_reason:", response.stop_reason)

for block in response.content:                               # печатаем ответ Лусии
    if block.type == "text":
        print("ответ клиенту:", block.text)