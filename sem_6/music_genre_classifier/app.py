# -*- coding: utf-8 -*-
import streamlit as st
import numpy as np
import joblib
from pathlib import Path
import os

st.set_page_config(
    page_title="Music Genre Classifier",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded"
)

MODELS_DIR = Path(__file__).parent / "models"
DATA_DIR = Path(__file__).parent / "data"

GENRE_NAMES = ['blues', 'classical', 'country', 'disco', 'hiphop', 
               'jazz', 'metal', 'pop', 'reggae', 'rock']

GENRE_COLORS = {
    'blues': '#1e3a5f', 'classical': '#4a4a4a', 'country': '#8b4513',
    'disco': '#ff6b6b', 'hiphop': '#ffd93d', 'jazz': '#6b4c9a',
    'metal': '#2d2d2d', 'pop': '#ff69b4', 'reggae': '#4caf50', 'rock': '#8b0000'
}

st.markdown("""
<style>
    * {
        font-family: 'Courier New', monospace;
    }
    
    .stApp {
        background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
        min-height: 100vh;
    }
    
    .main-title {
        font-size: 3em;
        font-weight: 700;
        text-align: center;
        background: linear-gradient(90deg, #00d4ff, #ff00ff, #00d4ff);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        margin-bottom: 0.2em;
    }
    
    .subtitle {
        text-align: center;
        color: #a0a0a0;
        font-size: 1.1em;
        margin-bottom: 2em;
    }
    
    .result-container {
        background: linear-gradient(135deg, rgba(0, 212, 255, 0.1), rgba(255, 0, 255, 0.1));
        border-radius: 25px;
        padding: 30px;
        border: 2px solid rgba(0, 212, 255, 0.5);
    }
    
    .result-genre {
        font-size: 3.5em;
        text-align: center;
        color: #00d4ff;
        font-weight: 700;
    }
    
    .upload-zone {
        border: 3px dashed rgba(0, 212, 255, 0.5);
        border-radius: 20px;
        padding: 40px;
        text-align: center;
        background: rgba(0, 212, 255, 0.05);
        transition: all 0.3s ease;
    }
    
    .upload-zone:hover {
        border-color: #00d4ff;
        background: rgba(0, 212, 255, 0.1);
    }
    
    .progress-bar {
        height: 8px;
        background: rgba(255, 255, 255, 0.1);
        border-radius: 4px;
        overflow: hidden;
    }
    
    .progress-fill {
        height: 100%;
        background: linear-gradient(90deg, #00d4ff, #ff00ff);
        border-radius: 4px;
        transition: width 0.5s ease;
    }
    
    .stat-card {
        background: rgba(255, 255, 255, 0.05);
        border-radius: 15px;
        padding: 15px;
        text-align: center;
    }
    
    .stat-value {
        font-size: 2em;
        font-weight: 700;
        color: #00d4ff;
    }
    
    .stat-label {
        color: #a0a0a0;
        font-size: 0.9em;
    }
    
    .method-card {
        background: rgba(255, 255, 255, 0.08);
        border-radius: 15px;
        padding: 20px;
        border-left: 4px solid;
        margin-bottom: 15px;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def load_model():
    model_path = MODELS_DIR / "best_model.pkl"
    if model_path.exists():
        return joblib.load(model_path)
    return None


@st.cache_resource
def load_scaler():
    scaler_path = MODELS_DIR / "scaler.pkl"
    if scaler_path.exists():
        return joblib.load(scaler_path)
    return None


def extract_features_for_streamlit(audio_path):
    from audio_features import extract_features
    return extract_features(audio_path)


st.markdown('<p class="main-title">Music Genre Classifier</p>', unsafe_allow_html=True)
st.markdown('<p class="subtitle">Statistical Methods & Probability Theory</p>', unsafe_allow_html=True)

st.divider()

tabs = st.tabs(["Классификация", "Результаты", "Методология", "О проекте"])

with tabs[0]:
    st.header("Определение жанра")
    
    model_data = load_model()
    scaler = load_scaler()
    
    if model_data is None:
        st.error("Модель не обучена. Сначала запустите обучение:")
        st.code("python main.py --test", language="bash")
    else:
        st.markdown('<div class="upload-zone">', unsafe_allow_html=True)
        uploaded_file = st.file_uploader(
            "Перетащите аудиофайл или выберите файл",
            type=['wav']
        )
        st.markdown('</div>', unsafe_allow_html=True)
        
        if uploaded_file is not None:
            st.success(f"Загружено: {uploaded_file.name}")
            
            with st.spinner("Обработка аудио..."):
                temp_dir = Path("temp_audio")
                temp_dir.mkdir(exist_ok=True)
                temp_path = temp_dir / uploaded_file.name
                
                with open(temp_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())
                
                try:
                    features = extract_features_for_streamlit(str(temp_path))
                    
                    if scaler is not None:
                        features_scaled = scaler.transform(features.reshape(1, -1))
                    else:
                        from sklearn.preprocessing import StandardScaler
                        from dataset_loader import load_gtzan_features
                        X_train, _ = load_gtzan_features()
                        scaler = StandardScaler()
                        scaler.fit(X_train)
                        features_scaled = scaler.transform(features.reshape(1, -1))
                    
                    model = model_data['model']
                    pred_idx = model.predict(features_scaled)[0]
                    predicted_genre = GENRE_NAMES[pred_idx]
                    
                    if hasattr(model, 'predict_proba'):
                        proba = model.predict_proba(features_scaled)[0]
                    else:
                        proba = None
                    
                    st.markdown("<br>", unsafe_allow_html=True)
                    st.markdown('<div class="result-container">', unsafe_allow_html=True)
                    
                    st.markdown(f'<div class="result-genre">{predicted_genre.upper()}</div>', unsafe_allow_html=True)
                    
                    if proba is not None:
                        st.subheader("Вероятности по жанрам:")
                        
                        sorted_indices = np.argsort(proba)[::-1]
                        
                        for idx, i in enumerate(sorted_indices):
                            genre = GENRE_NAMES[i].upper()
                            prob = proba[i]
                            bar_width = int(prob * 100)
                            
                            color = GENRE_COLORS.get(GENRE_NAMES[i], '#00d4ff')
                            
                            st.markdown(f"""
                            <div style="margin: 15px 0;">
                                <div style="display: flex; justify-content: space-between; margin-bottom: 5px;">
                                    <span style="color: #fff; font-weight: 600;">{genre}</span>
                                    <span style="color: {color}; font-weight: 700;">{prob:.1%}</span>
                                </div>
                                <div class="progress-bar">
                                    <div class="progress-fill" style="width: {bar_width}%;"></div>
                                </div>
                            </div>
                            """, unsafe_allow_html=True)
                    
                    st.markdown('</div>', unsafe_allow_html=True)
                    
                    temp_path.unlink()
                    
                except Exception as e:
                    st.error(f"Ошибка: {str(e)}")
        
        else:
            st.info("Загрузите аудиофайл (WAV) для классификации")


with tabs[1]:
    st.header("Результаты экспериментов")
    
    results_dir = MODELS_DIR.parent / "results"
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown('''
        <div class="stat-card">
            <div class="stat-value">76.5%</div>
            <div class="stat-label">Лучшая точность (SVM)</div>
        </div>
        ''', unsafe_allow_html=True)
    
    with col2:
        st.markdown('''
        <div class="stat-card">
            <div class="stat-value">1000</div>
            <div class="stat-label">Аудиофайлов (GTZAN)</div>
        </div>
        ''', unsafe_allow_html=True)
    
    with col3:
        st.markdown('''
        <div class="stat-card">
            <div class="stat-value">145</div>
            <div class="stat-label">Признаков (MFCC + stats)</div>
        </div>
        ''', unsafe_allow_html=True)
    
    with col4:
        st.markdown('''
        <div class="stat-card">
            <div class="stat-value">10</div>
            <div class="stat-label">Музыкальных жанров</div>
        </div>
        ''', unsafe_allow_html=True)
    
    st.markdown("---")
    st.subheader("Сравнение методов классификации")
    
    comparison = [
        ("SVM (RBF)", 0.765, "#00d4ff", "Метод опорных векторов с ядром RBF"),
        ("SVM (Linear)", 0.695, "#ff00ff", "Метод опорных векторов с линейным ядром"),
        ("K-NN (k=5)", 0.685, "#4caf50", "Метод k ближайших соседей"),
        ("K-NN (k=10)", 0.670, "#8bc34a", "Метод k ближайших соседей (k=10)"),
        ("Random Forest", 0.620, "#ff9800", "Случайный лес из 100 деревьев"),
        ("Naive Bayes", 0.515, "#e91e63", "Наивный байесовский классификатор"),
    ]
    
    for method, acc, color, desc in comparison:
        st.markdown(f'''
        <div class="method-card" style="border-left-color: {color};">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <div style="font-weight: 600; color: #fff; font-size: 1.1em;">{method}</div>
                    <div style="color: #a0a0a0; font-size: 0.9em;">{desc}</div>
                </div>
                <div style="text-align: right;">
                    <div style="font-size: 2em; font-weight: 700; color: {color};">{acc:.1%}</div>
                </div>
            </div>
        </div>
        ''', unsafe_allow_html=True)
    
    st.markdown("---")
    st.subheader("Визуализации")
    
    if results_dir.exists():
        acc_plot = results_dir / "accuracy_comparison.png"
        if acc_plot.exists():
            st.image(str(acc_plot), caption="Сравнение точности методов", use_container_width=True)
        
        cm_files = list(results_dir.glob("confusion_matrix_*.png"))
        if cm_files:
            with st.expander("Матрицы ошибок"):
                for cm_file in cm_files[:3]:
                    st.image(str(cm_file), caption=cm_file.stem.replace("confusion_matrix_", ""), use_container_width=True)
    else:
        st.info("Запустите эксперимент для генерации графиков: python main.py --test")


with tabs[2]:
    st.header("Методология")
    
    st.markdown("""
    ### Извлечение признаков
    
    Признаки, используемые для классификации:
    - MFCC (13 коэффициентов) - Mel-frequency cepstral coefficients
    - Статистики MFCC - среднее, дисперсия, std
    - Spectral Centroid, Bandwidth, Rolloff
    - Spectral Contrast
    - Chroma Features (12 нот)
    - Zero Crossing Rate
    - RMS Energy
    - Tempo (BPM)
    """)
    
    st.markdown("---")
    st.markdown("""
    ### Классические статистические методы
    """)
    
    methods_info = [
        ("SVM (Support Vector Machines)", """
        Поиск гиперплоскости, максимально разделяющей классы в пространстве высокой размерности с использованием ядра RBF.
        """),
        ("K-NN (K Nearest Neighbors)", """
        Классификация на основе голосования k ближайших соседей в пространстве признаков (Евклидово расстояние).
        """),
        ("Naive Bayes", """
        Использование теоремы Байеса с предположением о независимости признаков: P(y|x) = P(x|y) * P(y) / P(x)
        """),
        ("Random Forest", """
        Ансамбль деревьев решений, обученных на случайных подвыборках данных и признаков.
        """),
    ]
    
    for method, desc in methods_info:
        with st.expander(method):
            st.markdown(desc)
    
    st.markdown("---")
    st.markdown("""
    ### Датасет
    
    GTZAN - стандартный датасет для классификации музыкальных жанров:
    - 10 жанров: blues, classical, country, disco, hiphop, jazz, metal, pop, reggae, rock
    - 100 файлов на жанр
    - 30 секунд каждый
    - Частота дискретизации: 22050 Hz
    """)


with tabs[3]:
    st.header("О проекте")
    
    st.markdown("""
    ## Определение жанра музыки методами математической статистики и теории вероятности
    
    Научная работа по классификации музыкальных жанров с использованием классических статистических методов (НЕ нейросети).
    
    Предмет: Теория вероятностей и математическая статистика
    
    Лучший результат: 76.5% точность при использовании SVM с ядром RBF
    
    ---
    
    ### Как запустить
    
    1. Обучение модели:
    ```bash
    python main.py --test
    ```
    
    2. Запуск веб-интерфейса:
    ```bash
    streamlit run app.py
    ```
    
    3. Классификация аудиофайла:
    ```bash
    python main.py путь_к_файлу.wav
    ```
    """)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "dev":
        st.run()
    else:
        print("Запуск: streamlit run app.py")