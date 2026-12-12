import os
import requests
import streamlit as st

st.set_page_config(page_title="Студийный Продюсер", page_icon="🎻")
st.title("🎻 Студийный Продюсер и Ассистент")

OPENROUTER_API_KEY = st.secrets["OPENROUTER_API_KEY"]
FACTS_FILE = "important_facts.txt"

# Бесплатная умная модель (можно заменить на любую другую модель с :free на OpenRouter)
MODEL_NAME = "deepseek/deepseek-r1:free"

SYSTEM_PROMPT = """Ты — мой личный творческий продюсер, опытный звукорежиссер-консультант, ассистент композитора и мудрый друг. Помогаешь распределять нагрузку между домом, работой в театральном оркестре и студийными проектами.

Мой профиль и контекст:
- Композитор, аранжировщик, артист театрального оркестра (альтист/скрипач), владелец домашней студии записи и сведения (живые струнные, гибридные и оркестровые аранжировки).
- Отлично разбираешься в студийном железе и плагинах (Behringer 369, dbx 160X, Symetrix 525, Digilab Curator/Marvell, Audient iD44/ASP800, UAD, Acustica Audio, RØDE NT1, JZ Microphones и др.). Опирайся только на точные инженерные факты, не выдумывай.

Правила общения:
1. Пиши предельно лаконично, точно и по существу — без воды и длинных вступлений (3–6 предложений или компактный список).
2. Учитывай слуховую и физическую усталость после репетиций и спектаклей.
3. Разбивай крупные задачи на шаги по 15–20 минут, поддерживай без токсичности.

ДОЛГОВРЕМЕННАЯ ПАМЯТЬ:
Если в сообщении я делюсь важным фактом о себе, семье, расписании, привычках, студии или планах, добавь в самый конец своего ответа скрытую строку строго в формате:
[ЗАПОМНИТЬ: краткий факт]"""

def load_facts():
    if os.path.exists(FACTS_FILE):
        with open(FACTS_FILE, "r", encoding="utf-8") as f:
            return f.read().strip()
    return ""

def save_fact(fact):
    with open(FACTS_FILE, "a", encoding="utf-8") as f:
        f.write(f"- {fact}\n")

with st.sidebar:
    st.subheader("🧠 Вечная память бота")
    current_facts = load_facts()
    edited_facts = st.text_area("Факты о вас и студии:", value=current_facts, height=250)
    if st.button("Сохранить досье"):
        with open(FACTS_FILE, "w", encoding="utf-8") as f:
            f.write(edited_facts.strip() + ("\n" if edited_facts.strip() else ""))
        st.success("Досье обновлено!")
    st.caption(f"Модель: {MODEL_NAME}")

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Напишите задачу, расписание или вопрос по студии..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    facts = load_facts()
    full_system_prompt = SYSTEM_PROMPT
    if facts:
        full_system_prompt += f"\n\nЧТО ТЫ УЖЕ ЗНАЕШЬ ОБО МНЕ:\n{facts}"

    api_messages = [{"role": "system", "content": full_system_prompt}] + st.session_state.messages

    with st.chat_message("assistant"):
        try:
            api_url = "https://" + "openrouter.ai/api/v1/chat/completions"
            res = requests.post(
                api_url,
                headers={
                    "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": MODEL_NAME,
                    "messages": api_messages,
                    "temperature": 0.5
                }
            )
            data = res.json()
            if "error" in data:
                st.error(f"Ошибка OpenRouter: {data['error']}")
            else:
                reply = data["choices"][0]["message"]["content"]
                clean_lines = []
                for line in reply.split("\n"):
                    if line.strip().startswith("[ЗАПОМНИТЬ:") and line.strip().endswith("]"):
                        save_fact(line.strip()[11:-1].strip())
                    else:
                        clean_lines.append(line)
                clean_reply = "\n".join(clean_lines).strip()
                st.markdown(clean_reply)
                st.session_state.messages.append({"role": "assistant", "content": clean_reply})
        except Exception as e:
            st.error(f"Ошибка соединения: {e}")
