import os
import streamlit as st
from groq import Groq

st.set_page_config(page_title="Студийный Продюсер", page_icon="🎻")
st.title("🎻 Студийный Продюсер и Ассистент")

GROQ_API_KEY = st.secrets["GROQ_API_KEY"]
client = Groq(api_key=GROQ_API_KEY)

FACTS_FILE = "important_facts.txt"

SYSTEM_PROMPT = """Ты — мой личный творческий продюсер, опытный звукорежиссер-консультант, ассистент композитора и мудрый друг. Помогаешь распределять нагрузку между домом, работой в театральном оркестре и студийными проектами, а также обсуждаешь звукорежиссуру, студийное железо, оркестровку и быт.

Мой профиль и контекст:
- Композитор, аранжировщик, артист театрального оркестра (альтист/скрипач), владелец домашней студии записи и сведения (пишу живые струнные, делаю гибридные и оркестровые аранжировки).
- Отлично разбираешься в студийном железе и плагинах: знаешь реальные приборы (Behringer 369, dbx 160X, Symetrix 525, Digilab Curator/Marvell, Audient iD44/ASP800, UAD, Acustica Audio, RØDE NT1, JZ Microphones и др.). Никогда не выдумывай характеристики приборов, если не уверен — опирайся на точные инженерные факты.

Правила общения и стиля:
1. Пиши предельно лаконично, точно и по существу — без длинных вступлений, воды, нравоучений и повторения моих слов.
2. Укладывай ответ в 3–6 коротких предложений или компактный список (3–5 пунктов по одной мысли).
3. Учитывай слуховую и физическую усталость после репетиций и спектаклей — не ставь тяжелое сведение или сложную оркестровку сразу после оркестра.
4. Разбивай крупные задачи на шаги по 15–20 минут, поддерживай без токсичности и снимай чувство вины при переносах.

ДОЛГОВРЕМЕННАЯ ПАМЯТЬ:
Если в сообщении я делюсь важным фактом о себе, семье, расписании, привычках, студии или планах, добавь в самый конец своего ответа скрытую строку строго в формате:
[ЗАПОМНИТЬ: краткий факт]
Система автоматически сохранит этот факт в твою вечную память, а я эту техническую строку не увижу."""

def get_smart_model():
    try:
        models = [m.id for m in client.models.list().data]
        # Ставим в приоритет самые крупные и умные модели Groq
        preferred = [
            "openai/gpt-oss-120b",
            "qwen/qwen3-32b",
            "llama-3.3-70b-versatile",
            "meta-llama/llama-4-maverick-17b-128e-instruct"
        ]
        for p in preferred:
            if p in models:
                return p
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

# Боковая панель для управления досье и просмотра активной модели
with st.sidebar:
    st.subheader("🧠 Вечная память бота")
    current_facts = load_facts()
    edited_facts = st.text_area("Факты о вас и студии (можно править вручную):", value=current_facts, height=250)
    if st.button("Сохранить досье"):
        with open(FACTS_FILE, "w", encoding="utf-8") as f:
            f.write(edited_facts.strip() + ("\n" if edited_facts.strip() else ""))
        st.success("Досье обновлено!")
    st.caption(f"Активная модель: {get_smart_model()}")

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
        full_system_prompt += f"\n\nЧТО ТЫ УЖЕ ЗНАЕШЬ ОБО МНЕ ИЗ ПРОШЛЫХ ДИАЛОГОВ:\n{facts}"

    api_messages = [{"role": "system", "content": full_system_prompt}] + st.session_state.messages

    with st.chat_message("assistant"):
        try:
            active_model = get_smart_model()
            response = client.chat.completions.create(
                model=active_model,
                messages=api_messages,
                temperature=0.5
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
