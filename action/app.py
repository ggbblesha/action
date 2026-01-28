import os
import time
import glob
import numpy as np
import streamlit as st
from PIL import Image
import matplotlib.pyplot as plt
import imageio.v2 as imageio

DATA_DIR = "data"
TIMELINE_DIR = os.path.join(DATA_DIR, "timeline")
ALERT_DIR = os.path.join(DATA_DIR, "alert")

# ---------------------------
# Утилиты
# ---------------------------
def load_images(folder: str):
    paths = sorted(glob.glob(os.path.join(folder, "*.*")))
    imgs = []
    for p in paths:
        try:
            img = Image.open(p).convert("RGB")
            imgs.append((os.path.basename(p), img))
        except:
            pass
    return imgs

def compute_veg_score(img: Image.Image) -> float:
    """
    Очень простой "псевдо-индекс растительности" из RGB (ExG):
    ExG = 2*G - R - B
    Это НЕ научная диагностика, но для демо показывает динамику "зелени".
    """
    arr = np.asarray(img).astype(np.float32)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    exg = 2*g - r - b
    return float(np.nanmean(exg))

def make_gif(images, out_path="timelapse.gif", duration=0.7):
    """
    images: list of PIL Images
    Делает GIF, приводя все кадры к одному размеру.
    """
    if not images:
        return None
    # приведём к одинаковому размеру (минимальный из всех)
    ws = [im.size[0] for im in images]
    hs = [im.size[1] for im in images]
    w, h = min(ws), min(hs)
    frames = [np.array(im.resize((w, h))) for im in images]
    imageio.mimsave(out_path, frames, duration=duration)
    return out_path

def init_state():
    if "screen" not in st.session_state:
        st.session_state.screen = "start"

# ---------------------------
# UI
# ---------------------------
st.set_page_config(page_title="Field Monitor MVP", layout="wide")
init_state()

st.title("Field Monitor MVP")

# Стилизация кнопок чуть приятнее (не обязательно)
st.markdown("""
<style>
.bigbtn button { font-size: 18px !important; padding: 12px 18px !important; }
</style>
""", unsafe_allow_html=True)

# Загрузка изображений
timeline = load_images(TIMELINE_DIR)  # ожидаем 7
alerts = load_images(ALERT_DIR)       # ожидаем 3

# ---------------------------
# Экран 1: Start
# ---------------------------
if st.session_state.screen == "start":
    st.subheader("Наше приложение для мониторинга поля по спутниковым снимкам")
    st.write("Нажмите **«Начать»**, затем **«Анализ»** — и вы увидите изменения поля по времени и предупреждение.")

    col1, col2 = st.columns([1, 2])
    with col1:
        st.markdown('<div class="bigbtn">', unsafe_allow_html=True)
        if st.button("Начать"):
            st.session_state.screen = "action"
        st.markdown('</div>', unsafe_allow_html=True)

    with col2:
        st.info("Подготовьте картинки в папках:\n- data/timeline/ (7 кадров)\n- data/alert/ (3 кадра)\n\nЕсли картинок нет — приложение всё равно запустится, но показывать будет нечего.")

# ---------------------------
# Экран 2: Action (кнопка Анализ)
# ---------------------------
elif st.session_state.screen == "action":
    st.subheader("Шаг 1 — Запуск анализа")
    st.write("Мы анализируем последовательность снимков и ищем резкие изменения (аномалии).")

    st.markdown('<div class="bigbtn">', unsafe_allow_html=True)
    if st.button("Анализ"):
        st.session_state.screen = "loading"
    st.markdown('</div>', unsafe_allow_html=True)

    if st.button("Назад"):
        st.session_state.screen = "start"

# ---------------------------
# Экран 3: Loading (прогресс)
# ---------------------------
elif st.session_state.screen == "loading":
    st.subheader("Идёт анализ 7 спутниковых снимков…")
    bar = st.progress(0)
    status = st.empty()

    # имитация этапов анализа
    steps = [
        "Загрузка снимков…",
        "Расчёт индекса растительности…",
        "Построение временного ряда…",
        "Поиск резких изменений…",
        "Формирование отчёта…"
    ]
    for i in range(100):
        if i < 20:
            status.write(steps[0])
        elif i < 45:
            status.write(steps[1])
        elif i < 65:
            status.write(steps[2])
        elif i < 85:
            status.write(steps[3])
        else:
            status.write(steps[4])
        bar.progress(i + 1)
        time.sleep(0.02)

    st.success("Готово!")
    st.session_state.screen = "result"
    st.rerun()

# ---------------------------
# Экран 4: Result (анимация + график)
# ---------------------------
elif st.session_state.screen == "result":
    st.subheader("Результат мониторинга")

    if len(timeline) < 2:
        st.warning("Нет достаточного числа кадров в data/timeline/. Добавь минимум 2 картинки (лучше 7).")
    else:
        names = [n for n, _ in timeline]
        imgs = [im for _, im in timeline]

        # GIF
        gif_path = make_gif(imgs, out_path=os.path.join(DATA_DIR, "timelapse.gif"), duration=0.7)

        left, right = st.columns([1, 1])

        with left:
            st.write("**Анимация изменений (таймлапс):**")
            if gif_path and os.path.exists(gif_path):
                st.image(gif_path)
            else:
                st.image(imgs[0])

        with right:
            st.write("**Простой индекс “зелени” по времени (для демо):**")
            scores = [compute_veg_score(im) for im in imgs]

            fig = plt.figure()
            plt.plot(range(1, len(scores)+1), scores, marker="o")
            plt.xticks(range(1, len(scores)+1), names, rotation=45, ha="right")
            plt.tight_layout()
            st.pyplot(fig)

            # простая логика "есть ли ухудшение"
            drop = scores[-1] - scores[0]
            if drop < -15:  # порог подбирается под ваши картинки
                st.error("Обнаружено резкое ухудшение по сравнению с первым кадром.")
            else:
                st.success("Резкого ухудшения по сравнению с первым кадром не видно (по грубой метрике).")

    c1, c2, c3 = st.columns([1, 1, 2])
    with c1:
        st.markdown('<div class="bigbtn">', unsafe_allow_html=True)
        if st.button("Предупреждение"):
            st.session_state.screen = "alert"
        st.markdown('</div>', unsafe_allow_html=True)
    with c2:
        if st.button("Назад"):
            st.session_state.screen = "action"
    with c3:
        st.caption("Важно: это демо показывает **детекцию изменения**. Причина (болезнь/уборка/засуха) требует подтверждения на месте.")

# ---------------------------
# Экран 5: Alert (3 снимка + текст)
# ---------------------------
elif st.session_state.screen == "alert":
    st.subheader("Предупреждение (Alert)")

    if len(alerts) < 3:
        st.warning("Нужно 3 картинки в data/alert/: 01.png, 02.png, 03.png")
    else:
        (n1, im1), (n2, im2), (n3, im3) = alerts[:3]
        colA, colB, colC = st.columns(3)

        with colA:
            st.write("**1) Было хорошо**")
            st.image(im1, use_container_width=True)
        with colB:
            st.write("**2) Стало хуже (стресс)**")
            st.image(im2, use_container_width=True)
        with colC:
            st.write("**3) Резкое падение / нет вегетации**")
            st.image(im3, use_container_width=True)

        s1 = compute_veg_score(im1)
        s2 = compute_veg_score(im2)
        s3 = compute_veg_score(im3)

        st.markdown("### 🚨 ALERT")
        st.error("Резкое ухудшение состояния поля. Рекомендуем выезд и проверку участка.")
        st.write(f"Сигнал (условный индекс): {s1:.1f} → {s2:.1f} → {s3:.1f}")

        st.markdown("**Почему сработал алерт:**")
        st.write("- Индекс “зелени” упал за короткий период (резкое изменение).")
        st.write("- Возможные причины: болезнь/вредители/засуха/уборка. Требуется подтверждение на месте.")

    if st.button("Назад"):
        st.session_state.screen = "result"

