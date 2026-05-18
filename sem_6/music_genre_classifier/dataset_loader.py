import os
import sys
import numpy as np
from pathlib import Path
from typing import Tuple, List, Optional, Any
import shutil
from tqdm import tqdm

from audio_features import extract_features


DATA_DIR = Path(__file__).parent / "data"
GTZAN_DIR = DATA_DIR / "gtzan"

GENRES = [
    "blues", "classical", "country", "disco", "hiphop",
    "jazz", "metal", "pop", "reggae", "rock"
]


def download_gtzan_from_kaggle(root: Optional[str] = None, verbose: bool = True) -> None:
    """
    Инструкция по загрузке GTZAN.
    """
    if root is None:
        root = str(DATA_DIR)
    
    root_path = Path(root)
    gtzan_path = root_path / "gtzan"
    
    has_files = False
    if gtzan_path.exists():
        for genre in GENRES:
            genre_dir = gtzan_path / genre
            if genre_dir.exists() and any(genre_dir.glob("*.wav")):
                has_files = True
                break
    
    if has_files:
        if verbose:
            print("GTZAN already exists")
        return
    
    print("=" * 60)
    print("GTZAN DATASET NOT FOUND")
    print("=" * 60)
    print("""
Для работы программы нужен датасет GTZAN.
Пожалуйста, скачайте его вручную:

1. Перейдите по ссылке:
   https://www.kaggle.com/datasets/achgls/gtzan-music-genre

2. Скачайте архив (около 1ГБ)

3. Распакуйте в папку:
   music_genre_classifier/data/gtzan/
   
   Структура должна быть:
   gtzan/
   ├── blues/
   │   ├── blues.00000.wav
   │   ├── blues.00001.wav
   │   └── ...
   ├── classical/
   ├── country/
   └── ... (все 10 жанров)

4. Запустите программу снова
    """)
    sys.exit(1)


def load_gtzan_features(root: Optional[str] = None, force_recompute: bool = False, use_cache: bool = True) -> Tuple[np.ndarray, np.ndarray]:
    """
    Загрузка или извлечение признаков из GTZAN.
    """
    if root is None:
        root = str(DATA_DIR)
    
    root_path = Path(root)
    gtzan_path = root_path / "gtzan"
    
    cache_path = root_path / "features_cache.npz"
    
    if use_cache and cache_path.exists() and not force_recompute:
        data = np.load(cache_path)
        if data['X'].shape[0] > 0:
            return data['X'], data['y']
    
    if not gtzan_path.exists():
        download_gtzan_from_kaggle(root)
    
    X_list = []
    y_list = []
    
    print("Extracting features from GTZAN dataset...")
    
    for genre_idx, genre in enumerate(GENRES):
        genre_path = gtzan_path / genre
        
        if not genre_path.exists():
            print(f"Warning: genre folder '{genre}' not found")
            continue
            
        audio_files = list(genre_path.glob("*.wav"))
        
        if not audio_files:
            print(f"Warning: no .wav files found in '{genre}'")
            continue
        
        for audio_file in tqdm(audio_files, desc=f"Processing {genre}", leave=False):
            try:
                features = extract_features(str(audio_file))
                X_list.append(features)
                y_list.append(genre_idx)
            except Exception as e:
                print(f"Error processing {audio_file}: {e}")
    
    X = np.array(X_list)
    y = np.array(y_list)
    
    if X.shape[0] > 0:
        np.savez(cache_path, X=X, y=y)
        print(f"Features cached to {cache_path}")
    else:
        print("ERROR: No features extracted!")
        download_gtzan_from_kaggle()
    
    return X, y


def get_genre_name(genre_idx: int) -> str:
    return GENRES[genre_idx]


def get_genre_names() -> List[str]:
    return GENRES.copy()


def split_data(X: np.ndarray, y: np.ndarray, test_size: float = 0.2, random_state: int = 42) -> Tuple:
    from sklearn.model_selection import train_test_split
    return train_test_split(X, y, test_size=test_size, random_state=random_state, stratify=y)


def normalize_features(X_train: np.ndarray, X_test: np.ndarray) -> Tuple[np.ndarray, np.ndarray, Any]:
    from sklearn.preprocessing import StandardScaler
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    return X_train_scaled, X_test_scaled, scaler
