"""淺層梯度提升樹(缺失值由模型原生處理)。"""
from sklearn.ensemble import HistGradientBoostingClassifier


def build_model():
    return HistGradientBoostingClassifier(
        max_depth=2, learning_rate=0.02, max_iter=200, min_samples_leaf=50,
        l2_regularization=1.0, early_stopping=False, random_state=0,
    )
