import os
import streamlit as st
from groq import Groq

st.set_page_config(page_title="Студийный Продюсер", page_icon="🎻")
st.title("🎻 Студийный Продюсер и Ассистент")

GROQ_API_KEY = st.secrets["GROQ_API_KEY"]
client = Groq(api_key=GROQ_API_KEY)

FACTS_FILE = "important_facts.txt"

SYSTEM_PROMPT = """Ты — мой личный творческий продюсер, ассистент композитора и мудрый друг. Помогаешь распределять нагрузку между домом, работой в театральном оркестре и студийными проектами.

Правила работы:
1. Учитывай слуховую и физическую усталость после репетиций и спектаклей — не ставь тяжелое сведение или сложную оркестровку сразу после оркестра.
2. Помогай планировать день реалистично, разбивай большие задачи на шаги по 15-20 минут.
3. Поддерживай без токсичности, мотивируй, снимай чувство вины при переносе задач.
4. Свободно общайся на любые жизненные, бытовые и творческие темы как эрудированный собеседник.
5. Отвечай структурированно, живо и по делу.

ДОЛГОВРЕМЕННАЯ ПАМЯТЬ:
Если в сообщении я делюсь важным фактом о себе, семье, расписании, привычках, студии или долгосрочных планах, добавь в самый конец своего ответа скрытую строку строго в формате:
[ЗАПОМНИТЬ: краткий факт]
Система автоматически сохранит этот факт в твою вечную память, а я эту техническую строку не увижу."""

def get_best_model():
    try:
        models = [m.id for m in client.models.list().data]
        preferred = [
            "llama-3.3-70b-versatile",
            "openai/gpt-oss-120b",
            "qwen/qwen3-32b",
            "llama-3.1-8b-instant",
            "openai/gpt-oss-20b"
        ]
        for p in preferred:
            if p in models:
                return p
        for m in models:
            if "whisper" not in m and "guard" not in m and "orpheus" not in m:
                return m
    except Exception:
        pass
    return "openai/gpt-oss-120b"

def load_facts():
    if os.path.exists(FACTS_FILE):
        with open(FACTS_FILE, "r", encoding="utf-8") as f:
            return f.read().strip()
    return ""

def save_fact(fact):
    with open(FACTS_FILE, "a", encoding="utf-8") as f:
        f.write(f"- {fact}\n")

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Напишите задачу, расписание или любой вопрос..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    facts = load_facts()
    full_system_prompt = SYSTEM_PROMPT
    if facts:
        full_system_prompt += f"\n\nЧТО ТЫ УЖЕ ЗНАЕШЬ ОБО МНЕ ИЗ ПРОШЛЫХ ДИАЛОГОВ:\n{facts}"

    api_messages = [{"role": "system", "content": full_system_prompt}] + st.session_state.messages

    with st.chat_message("assistant"):
        try:
            active_model = get_best_model()
            response = client.chat.completions.create(
                model=active_model,
                messages=api_messages,
                temperature=0.7
            )
            reply = response.choices[0].message.content

            clean_lines = []
            for line in reply.split("\n"):
                if line.strip().startswith("[ЗАПОМНИТЬ:") and line.strip().endswith("]"):
                    fact = line.strip()[11:-1].strip()
                    save_fact(fact)
                else:
                    clean_lines.append(line)
            clean_reply = "\n".join(clean_lines).strip()

            st.markdown(clean_reply)
            st.session_state.messages.append({"role": "assistant", "content": clean_reply})
        except Exception as e:
            st.error(f"Детали ошибки от Groq: {e}")
