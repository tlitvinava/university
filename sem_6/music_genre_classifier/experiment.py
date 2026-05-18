import numpy as np
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import joblib

from dataset_loader import (
    load_gtzan_features, split_data, normalize_features,
    get_genre_names, GENRES
)
from classifiers import (
    create_all_classifiers, train_and_evaluate,
    plot_confusion_matrix, plot_accuracy_comparison, MODELS_DIR
)


RESULTS_DIR = Path(__file__).parent / "results"


def run_experiment():
    """
    Запуск эксперимента: загрузка данных, обучение классификаторов,
    сравнение результатов.
    """
    print("=" * 60)
    print("MUSIC GENRE CLASSIFICATION EXPERIMENT")
    print("Using Statistical Methods (NOT Neural Networks)")
    print("=" * 60)
    
    print("\n[1/5] Loading GTZAN dataset...")
    X, y = load_gtzan_features()
    print(f"  Dataset loaded: {X.shape[0]} samples, {X.shape[1]} features")
    print(f"  Genres: {GENRES}")
    
    print("\n[2/5] Splitting data (80% train, 20% test)...")
    X_train, X_test, y_train, y_test = split_data(X, y, test_size=0.2)
    print(f"  Train: {X_train.shape[0]} samples")
    print(f"  Test: {X_test.shape[0]} samples")
    
    print("\n[3/5] Normalizing features...")
    X_train_scaled, X_test_scaled, scaler = normalize_features(X_train, X_test)
    print("  Features normalized (StandardScaler)")
    
    print("\n[4/5] Training and evaluating classifiers...")
    classifiers = create_all_classifiers()
    results = train_and_evaluate(
        classifiers, X_train_scaled, y_train, 
        X_test_scaled, y_test, GENRES
    )
    
    print("\n[5/5] Saving results...")
    RESULTS_DIR.mkdir(exist_ok=True)
    
    plot_accuracy_comparison(results, str(RESULTS_DIR / "accuracy_comparison.png"))
    
    for name, res in results.items():
        cm = res['confusion_matrix']
        safe_name = name.replace(' ', '_').replace('(', '').replace(')', '').replace(',', '')
        plot_confusion_matrix(cm, GENRES, str(RESULTS_DIR / f"confusion_matrix_{safe_name}.png"))
    
    print("\n" + "=" * 60)
    print("FINAL RESULTS SUMMARY")
    print("=" * 60)
    
    sorted_results = sorted(results.items(), key=lambda x: x[1]['accuracy'], reverse=True)
    
    print("\n| Rank | Classifier       | Accuracy | Precision | Recall  | F1-Score |")
    print("|------|------------------|----------|------------|---------|----------|")
    for i, (name, res) in enumerate(sorted_results, 1):
        print(f"| {i:4} | {name:16} | {res['accuracy']:.4f}  | {res['precision']:.4f}   | {res['recall']:.4f}  | {res['f1']:.4f}  |")
    
    best_name, best_res = sorted_results[0]
    print(f"\nBest classifier: {best_name}")
    print(f"  Accuracy: {best_res['accuracy']:.2%}")
    print(f"  Precision: {best_res['precision']:.2%}")
    print(f"  Recall: {best_res['recall']:.2%}")
    print(f"  F1-Score: {best_res['f1']:.2%}")
    
    print("\n[6/6] Saving best model...")
    best_clf = best_res['classifier']
    MODELS_DIR.mkdir(exist_ok=True)
    model_path = MODELS_DIR / "best_model.pkl"
    joblib.dump({
        'model': best_clf.model,
        'genre_names': GENRES
    }, model_path)
    print(f"  Model saved to {model_path}")
    
    scaler_path = MODELS_DIR / "scaler.pkl"
    joblib.dump(scaler, scaler_path)
    print(f"  Scaler saved to {scaler_path}")
    
    results_file = RESULTS_DIR / "results.txt"
    with open(results_file, 'w') as f:
        f.write("MUSIC GENRE CLASSIFICATION - EXPERIMENT RESULTS\n")
        f.write("=" * 50 + "\n\n")
        f.write(f"Dataset: GTZAN\n")
        f.write(f"Features: MFCC + Spectral + Chroma (statistical features: mean, variance, std)\n")
        f.write(f"Train/Test split: 80/20\n\n")
        f.write("RESULTS:\n")
        f.write("-" * 50 + "\n")
        for name, res in sorted_results:
            f.write(f"{name}:\n")
            f.write(f"  Accuracy:  {res['accuracy']:.4f}\n")
            f.write(f"  Precision: {res['precision']:.4f}\n")
            f.write(f"  Recall:    {res['recall']:.4f}\n")
            f.write(f"  F1-Score:  {res['f1']:.4f}\n\n")
        f.write(f"\nBest: {best_name} ({best_res['accuracy']:.4f})\n")
    
    print(f"\nResults saved to {RESULTS_DIR}")
    
    return results, best_name


if __name__ == "__main__":
    run_experiment()
