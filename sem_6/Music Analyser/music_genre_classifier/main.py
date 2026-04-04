# -*- coding: utf-8 -*-
import sys
import argparse
from pathlib import Path

from audio_features import extract_features
import numpy as np


def main():
    parser = argparse.ArgumentParser(
        description="Music Genre Classifier - Statistical Methods"
    )
    parser.add_argument(
        "audio_file",
        nargs="?",
        help="Path to audio file to classify"
    )
    parser.add_argument(
        "--features",
        action="store_true",
        help="Extract features only (no classification)"
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Run experiment on GTZAN dataset"
    )
    
    args = parser.parse_args()
    
    if args.test:
        from experiment import run_experiment
        run_experiment()
        return
    
    if not args.audio_file:
        parser.print_help()
        print("\n" + "="*50)
        print("EXAMPLES:")
        print("="*50)
        print("1. Extract features from audio:")
        print("   python main.py music.wav --features")
        print("")
        print("2. Run GTZAN experiment:")
        print("   python main.py --test")
        print("")
        print("3. Classify audio file:")
        print("   python main.py music.wav")
        print("")
        print("NOTE: Run --test first to train the model!")
        return
    
    audio_path = Path(args.audio_file)
    if not audio_path.exists():
        print("Error: file not found: {}".format(audio_path))
        sys.exit(1)
    
    print("="*60)
    print("MUSIC GENRE CLASSIFIER")
    print("Statistical Methods and Probability Theory")
    print("="*60)
    
    # Check if model exists
    from classifiers import MODELS_DIR
    model_path = MODELS_DIR / "best_model.pkl"
    
    if not model_path.exists():
        print("\n[ERROR] Model not found!")
        print("Please run the experiment first:")
        print("  python main.py --test")
        print("\nThis will train the model on GTZAN dataset.")
        sys.exit(1)
    
    print("\n[1/3] Loading trained model...")
    import joblib
    model_data = joblib.load(model_path)
    model = model_data['model']
    genre_names = model_data['genre_names']
    print("  Model loaded!")
    
    print("\n[2/3] Extracting features from: {}".format(audio_path.name))
    features = extract_features(str(audio_path))
    print("  Features extracted: {}".format(len(features)))
    
    print("\n[3/3] Classifying...")
    
    # Need to normalize features using the same scaler
    # For simplicity, we'll use the training data statistics
    from dataset_loader import load_gtzan_features
    X_train, y_train = load_gtzan_features()
    
    from sklearn.preprocessing import StandardScaler
    scaler = StandardScaler()
    scaler.fit(X_train)
    features_scaled = scaler.transform(features.reshape(1, -1))
    
    # Predict
    predicted_idx = model.predict(features_scaled)[0]
    predicted_genre = genre_names[predicted_idx]
    
    # Get probabilities if available
    proba = None
    if hasattr(model, 'predict_proba'):
        proba = model.predict_proba(features_scaled)[0]
    
    print("\n" + "="*60)
    print("RESULT:")
    print("  Genre: {}".format(predicted_genre.upper()))
    print("="*60)
    
    if proba is not None:
        print("\nProbabilities by genre:")
        # Sort by probability
        indices = np.argsort(proba)[::-1]
        for i in indices[:5]:
            print("  {:12s}: {:.2%}".format(genre_names[i], proba[i]))


if __name__ == "__main__":
    main()
