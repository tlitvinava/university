import numpy as np
import librosa
from typing import Dict, Tuple


def extract_features(file_path: str, sr: int = 22050, n_mfcc: int = 13, n_fft: int = 2048, hop_length: int = 512) -> np.ndarray:
    """
    Извлечение признаков из аудиофайла.
    
    Для каждого MFCC коэффициента вычисляются:
    - математическое ожидание (mean)
    - дисперсия (variance)
    - стандартное отклонение (std)
    
    Также извлекаются спектральные признаки.
    
    Args:
        file_path: путь к аудиофайлу
        sr: частота дискретизации
        n_mfcc: количество MFCC коэффициентов
        n_fft: размер окна FFT
        hop_length: длина шага между окнами
        
    Returns:
        numpy массив признаков
    """
    y, sr = librosa.load(file_path, sr=sr)
    
    features = []
    
    mfccs = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=n_mfcc, n_fft=n_fft, hop_length=hop_length)
    for i in range(n_mfcc):
        features.append(np.mean(mfccs[i]))
        features.append(np.var(mfccs[i]))
        features.append(np.std(mfccs[i]))
    
    mfcc_delta = librosa.feature.delta(mfccs)
    for i in range(n_mfcc):
        features.append(np.mean(mfcc_delta[i]))
        features.append(np.var(mfcc_delta[i]))
    
    mfcc_delta2 = librosa.feature.delta(mfccs, order=2)
    for i in range(n_mfcc):
        features.append(np.mean(mfcc_delta2[i]))
        features.append(np.var(mfcc_delta2[i]))
    
    spectral_centroid = librosa.feature.spectral_centroid(y=y, sr=sr, n_fft=n_fft, hop_length=hop_length)
    features.append(np.mean(spectral_centroid))
    features.append(np.var(spectral_centroid))
    features.append(np.std(spectral_centroid))
    
    spectral_bandwidth = librosa.feature.spectral_bandwidth(y=y, sr=sr, n_fft=n_fft, hop_length=hop_length)
    features.append(np.mean(spectral_bandwidth))
    features.append(np.var(spectral_bandwidth))
    
    spectral_rolloff = librosa.feature.spectral_rolloff(y=y, sr=sr, n_fft=n_fft, hop_length=hop_length)
    features.append(np.mean(spectral_rolloff))
    features.append(np.var(spectral_rolloff))
    
    spectral_contrast = librosa.feature.spectral_contrast(y=y, sr=sr, n_fft=n_fft, hop_length=hop_length)
    for i in range(spectral_contrast.shape[0]):
        features.append(np.mean(spectral_contrast[i]))
        features.append(np.var(spectral_contrast[i]))
    
    spectral_flatness = librosa.feature.spectral_flatness(y=y, n_fft=n_fft, hop_length=hop_length)
    features.append(np.mean(spectral_flatness))
    features.append(np.var(spectral_flatness))
    
    zcr = librosa.feature.zero_crossing_rate(y, hop_length=hop_length)
    features.append(np.mean(zcr))
    features.append(np.var(zcr))
    features.append(np.std(zcr))
    
    rms = librosa.feature.rms(y=y, hop_length=hop_length)
    features.append(np.mean(rms))
    features.append(np.var(rms))
    features.append(np.std(rms))
    
    chroma = librosa.feature.chroma_stft(y=y, sr=sr, n_fft=n_fft, hop_length=hop_length)
    for i in range(chroma.shape[0]):
        features.append(np.mean(chroma[i]))
        features.append(np.var(chroma[i]))
    
    try:
        tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
        features.append(float(tempo))
    except:
        features.append(0.0)
    
    return np.array(features)


def get_feature_names() -> list:
    """
    Возвращает список имен признаков.
    """
    names = []
    
    for i in range(13):
        names.extend([f'mfcc{i+1}_mean', f'mfcc{i+1}_var', f'mfcc{i+1}_std'])
    
    for i in range(13):
        names.extend([f'mfcc{i+1}_delta_mean', f'mfcc{i+1}_delta_var'])
    
    for i in range(13):
        names.extend([f'mfcc{i+1}_delta2_mean', f'mfcc{i+1}_delta2_var'])
    
    names.extend(['spectral_centroid_mean', 'spectral_centroid_var', 'spectral_centroid_std'])
    names.extend(['spectral_bandwidth_mean', 'spectral_bandwidth_var'])
    names.extend(['spectral_rolloff_mean', 'spectral_rolloff_var'])
    
    for i in range(7):
        names.extend([f'spectral_contrast{i}_mean', f'spectral_contrast{i}_var'])
    
    names.extend(['spectral_flatness_mean', 'spectral_flatness_var'])
    names.extend(['zcr_mean', 'zcr_var', 'zcr_std'])
    names.extend(['rms_mean', 'rms_var', 'rms_std'])
    
    for i in range(12):
        names.extend([f'chroma{i+1}_mean', f'chroma{i+1}_var'])
    
    names.append('tempo')
    
    return names
