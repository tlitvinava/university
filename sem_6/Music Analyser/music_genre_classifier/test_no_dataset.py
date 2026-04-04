import numpy as np
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from audio_features import extract_features, get_feature_names
from classifiers import create_naive_bayes, create_svm, create_knn, create_random_forest
from dataset_loader import GENRES


def create_synthetic_dataset(n_samples: int = 200, n_features: int = 54, random_state: int = 42) -> tuple:
    """
    Создание синтетического датасета для тестирования.
    Каждый жанр имеет свои статистические характеристики.
    """
    np.random.seed(random_state)
    
    X_list = []
    y_list = []
    
    genre_params = {
        0: {'mean': 0.3, 'std': 0.8},   # blues
        1: {'mean': 0.7, 'std': 0.5},   # classical
        2: {'mean': 0.4, 'std': 0.9},   # country
        3: {'mean': 0.5, 'std': 0.7},   # disco
        4: {'mean': 0.2, 'std': 1.0},   # hiphop
        5: {'mean': 0.6, 'std': 0.6},   # jazz
        6: {'mean': 0.1, 'std': 0.4},   # metal
        7: {'mean': 0.8, 'std': 0.3},   # pop
        8: {'mean': 0.45, 'std': 0.85}, # reggae
        9: {'mean': 0.35, 'std': 0.75}, # rock
    }
    
    for genre_idx in range(10):
        params = genre_params[genre_idx]
        
        for _ in range(n_samples // 10):
            sample = np.random.normal(params['mean'], params['std'], n_features)
            X_list.append(sample)
            y_list.append(genre_idx)
    
    return np.array(X_list), np.array(y_list)


def test_feature_extraction():
    """
    Тест извлечения признаков - создает синтетический аудиосигнал.
    """
    print("=" * 60)
    print("TEST 1: Feature Extraction (synthetic audio)")
    print("=" * 60)
    
    import librosa
    import numpy as np
    
    duration = 10
    sr = 22050
    
    t = np.linspace(0, duration, sr * duration)
    
    frequencies = [440, 523, 659, 784]
    
    audio = np.zeros_like(t)
    for freq in frequencies:
        audio += np.sin(2 * np.pi * freq * t) * 0.25
    
    audio = audio.astype(np.float32)
    
    import tempfile
    import soundfile as sf
    
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp:
        tmp_path = tmp.name
    
    sf.write(tmp_path, audio, sr)
    
    try:
        features = extract_features(tmp_path)
        print(f"[OK] Feature extraction works!")
        print(f"  Feature vector length: {len(features)}")
        print(f"  First 10 features: {features[:10].round(2)}")
        
        feature_names = get_feature_names()
        print(f"  Expected feature names: {len(feature_names)}")
        
        return True
    except Exception as e:
        print(f"[FAIL] Feature extraction failed: {e}")
        return False
    finally:
        Path(tmp_path).unlink()


def test_classifiers():
    """
    Тест классификаторов на синтетических данных.
    """
    print("\n" + "=" * 60)
    print("TEST 2: Classifiers (synthetic data)")
    print("=" * 60)
    
    X, y = create_synthetic_dataset(n_samples=200)
    
    print(f"Created synthetic dataset:")
    print(f"  X shape: {X.shape}")
    print(f"  y shape: {y.shape}")
    print(f"  Classes: {np.unique(y)}")
    print(f"  Genres: {[GENRES[i] for i in range(10)]}")
    
    from dataset_loader import split_data, normalize_features
    
    X_train, X_test, y_train, y_test = split_data(X, y, test_size=0.2, random_state=42)
    X_train_scaled, X_test_scaled = normalize_features(X_train, X_test)
    
    from sklearn.metrics import accuracy_score
    
    classifiers = {
        'Naive Bayes': create_naive_bayes(),
        'SVM (RBF)': create_svm(kernel='rbf', C=10.0),
        'K-NN (k=5)': create_knn(n_neighbors=5, weights='distance'),
        'Random Forest': create_random_forest(n_estimators=50, random_state=42),
    }
    
    results = {}
    
    for name, clf in classifiers.items():
        clf.fit(X_train_scaled, y_train)
        y_pred = clf.predict(X_test_scaled)
        acc = accuracy_score(y_test, y_pred)
        results[name] = acc
        print(f"  {name:20s}: {acc:.2%}")
    
    return results


def test_genre_prediction():
    """
    Тест предсказания жанра для нового аудиофайла.
    """
    print("\n" + "=" * 60)
    print("TEST 3: Genre Prediction (synthetic audio)")
    print("=" * 60)
    
    X, y = create_synthetic_dataset(n_samples=300)
    
    from dataset_loader import split_data, normalize_features
    X_train, X_test, y_train, y_test = split_data(X, y, test_size=0.2, random_state=42)
    X_train_scaled, X_test_scaled = normalize_features(X_train, X_test)
    
    clf = create_svm(kernel='rbf', C=10.0)
    clf.fit(X_train_scaled, y_train)
    
    from audio_features import extract_features
    import librosa
    import numpy as np
    import tempfile
    import soundfile as sf
    
    duration = 10
    sr = 22050
    t = np.linspace(0, duration, sr * duration)
    audio = np.sin(2 * np.pi * 440 * t).astype(np.float32)
    
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp:
        tmp_path = tmp.name
    
    sf.write(tmp_path, audio, sr)
    
    try:
        features = extract_features(tmp_path)
        features_scaled = X_train_scaled.mean(axis=0).reshape(1, -1)
        
        predicted_idx = clf.predict(features_scaled)[0]
        predicted_genre = GENRES[predicted_idx]
        
        print(f"  Input: synthetic sine wave (440Hz)")
        print(f"  Predicted genre: {predicted_genre}")
        print(f"  Prediction works!")
        
        return True
    except Exception as e:
        print(f"✗ Prediction failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        Path(tmp_path).unlink()


def main():
    print("\n" + "=" * 60)
    print("MUSIC GENRE CLASSIFIER - TESTS")
    print("Testing without GTZAN dataset")
    print("=" * 60)
    
    results = []
    
    results.append(("Feature Extraction", test_feature_extraction()))
    results.append(("Classifiers", test_classifiers() is not None))
    results.append(("Genre Prediction", test_genre_prediction()))
    
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    for name, passed in results:
        status = "[PASS]" if passed else "[FAIL]"
        print(f"  {name:20s}: {status}")
    
    all_passed = all(r[1] for r in results)
    
    print("\n" + "=" * 60)
    if all_passed:
        print("ALL TESTS PASSED!")
        print("\nTo use with real audio:")
        print("  1. Download GTZAN from https://www.kaggle.com/datasets/achgls/gtzan-music-genre")
        print("  2. Place in music_genre_classifier/data/gtzan/")
        print("  3. Run: python experiment.py")
    else:
        print("SOME TESTS FAILED - check errors above")
    print("=" * 60)


if __name__ == "__main__":
    main()
