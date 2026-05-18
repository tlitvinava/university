import numpy as np
from sklearn.naive_bayes import GaussianNB
from sklearn.svm import SVC
from sklearn.neighbors import KNeighborsClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import cross_val_score
from typing import Dict, Any, Tuple
import joblib
from pathlib import Path


MODELS_DIR = Path(__file__).parent / "models"


class GenreClassifier:
    """
    Базовый класс для классификатора жанров.
    """
    
    def __init__(self, model: Any, name: str):
        self.model = model
        self.name = name
        self.is_fitted = False
    
    def fit(self, X: np.ndarray, y: np.ndarray) -> 'GenreClassifier':
        """Обучение модели."""
        self.model.fit(X, y)
        self.is_fitted = True
        return self
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """Предсказание меток."""
        if not self.is_fitted:
            raise ValueError("Model not fitted")
        return self.model.predict(X)
    
    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Предсказание вероятностей (если поддерживается)."""
        if hasattr(self.model, 'predict_proba'):
            return self.model.predict_proba(X)
        return None
    
    def score(self, X: np.ndarray, y: np.ndarray) -> float:
        """Точность на данных."""
        return self.model.score(X, y)
    
    def save(self, path: str) -> None:
        """Сохранение модели."""
        MODELS_DIR.mkdir(exist_ok=True)
        joblib.dump(self.model, path)
    
    def load(self, path: str) -> None:
        """Загрузка модели."""
        self.model = joblib.load(path)
        self.is_fitted = True


def create_naive_bayes() -> GenreClassifier:
    """
    Создание классификатора Naive Bayes (Наивный Байес).
    
    Формула Байеса:
    P(класс|признаки) = P(признаки|класс) * P(класс) / P(признаки)
    
    Гауссовский Naive Bayes предполагает, что признаки распределены
    нормально (гауссовски) для каждого класса.
    """
    model = GaussianNB()
    return GenreClassifier(model, "Naive Bayes")


def create_svm(kernel: str = 'rbf', C: float = 10.0, gamma: str = 'scale') -> GenreClassifier:
    """
    Создание классификатора SVM (Method of Support Vectors).
    
    SVM ищет гиперплоскость, которая максимально разделяет классы.
    Параметры:
    - kernel: ядро ('rbf', 'linear', 'poly')
    - C: параметр регуляризации
    - gamma: коэффициент ядра
    """
    model = SVC(kernel=kernel, C=C, gamma=gamma, probability=True)
    return GenreClassifier(model, f"SVM ({kernel})")


def create_knn(n_neighbors: int = 5, weights: str = 'distance') -> GenreClassifier:
    """
    Создание классификатора K-NN (K Nearest Neighbors).
    
    K-ближайших соседей: классификация на основе k ближайших
    соседей в пространстве признаков.
    
    Формула:
    P(класс|x) = (1/k) * Σ I(xi ∈ класс)
    """
    model = KNeighborsClassifier(n_neighbors=n_neighbors, weights=weights)
    return GenreClassifier(model, f"K-NN (k={n_neighbors})")


def create_random_forest(n_estimators: int = 100, max_depth: int = None, random_state: int = 42) -> GenreClassifier:
    """
    Создание классификатора Random Forest (Случайный лес).
    
    Ансамбль деревьев решений, где каждое дерево обучается
    на случайной подвыборке данных и признаков.
    """
    model = RandomForestClassifier(
        n_estimators=n_estimators,
        max_depth=max_depth,
        random_state=random_state,
        n_jobs=-1
    )
    return GenreClassifier(model, f"Random Forest (n={n_estimators})")


def create_all_classifiers() -> Dict[str, GenreClassifier]:
    """
    Создание всех классификаторов для сравнения.
    """
    return {
        'Naive Bayes': create_naive_bayes(),
        'SVM (RBF)': create_svm(kernel='rbf', C=10.0),
        'SVM (Linear)': create_svm(kernel='linear', C=1.0),
        'K-NN (k=5)': create_knn(n_neighbors=5, weights='distance'),
        'K-NN (k=10)': create_knn(n_neighbors=10, weights='distance'),
        'Random Forest': create_random_forest(n_estimators=100),
    }


def train_and_evaluate(classifiers: Dict[str, GenreClassifier], 
                       X_train: np.ndarray, y_train: np.ndarray,
                       X_test: np.ndarray, y_test: np.ndarray,
                       genre_names: list) -> Dict:
    """
    Обучение и оценка всех классификаторов.
    
    Returns:
        Словарь с результатами для каждого классификатора.
    """
    from sklearn.metrics import (accuracy_score, precision_score, 
                                  recall_score, f1_score, confusion_matrix,
                                  classification_report)
    import matplotlib.pyplot as plt
    import seaborn as sns
    
    results = {}
    
    for name, clf in classifiers.items():
        print(f"\nTraining {name}...")
        
        clf.fit(X_train, y_train)
        
        y_pred = clf.predict(X_test)
        
        acc = accuracy_score(y_test, y_pred)
        prec = precision_score(y_test, y_pred, average='weighted')
        rec = recall_score(y_test, y_pred, average='weighted')
        f1 = f1_score(y_test, y_pred, average='weighted')
        
        cm = confusion_matrix(y_test, y_pred)
        
        results[name] = {
            'accuracy': acc,
            'precision': prec,
            'recall': rec,
            'f1': f1,
            'confusion_matrix': cm,
            'classifier': clf
        }
        
        print(f"  Accuracy: {acc:.4f}")
        print(f"  Precision: {prec:.4f}")
        print(f"  Recall: {rec:.4f}")
        print(f"  F1-Score: {f1:.4f}")
    
    return results


def plot_confusion_matrix(cm: np.ndarray, genre_names: list, save_path: str = None):
    """
    Построение матрицы ошибок.
    """
    import matplotlib.pyplot as plt
    import seaborn as sns
    
    plt.figure(figsize=(12, 10))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
                xticklabels=genre_names, yticklabels=genre_names)
    plt.xlabel('Predicted')
    plt.ylabel('Actual')
    plt.title('Confusion Matrix')
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150)
        print(f"Saved confusion matrix to {save_path}")
    else:
        plt.show()
    
    plt.close()


def plot_accuracy_comparison(results: Dict, save_path: str = None):
    """
    Построение графика сравнения точности методов.
    """
    import matplotlib.pyplot as plt
    
    names = list(results.keys())
    accuracies = [results[n]['accuracy'] for n in names]
    
    plt.figure(figsize=(10, 6))
    bars = plt.bar(names, accuracies, color='steelblue')
    
    for bar, acc in zip(bars, accuracies):
        plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.01,
                f'{acc:.2%}', ha='center', va='bottom')
    
    plt.xlabel('Classifier')
    plt.ylabel('Accuracy')
    plt.title('Accuracy Comparison of Classifiers')
    plt.xticks(rotation=45, ha='right')
    plt.ylim(0, 1)
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=150)
        print(f"Saved accuracy comparison to {save_path}")
    else:
        plt.show()
    
    plt.close()
