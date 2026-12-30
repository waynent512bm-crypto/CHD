"""logistic regression(L2)與淺層梯度提升樹的機率平均。"""
from sklearn.ensemble import HistGradientBoostingClassifier, VotingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def build_model():
    logit = make_pipeline(
        SimpleImputer(strategy="median"),
        StandardScaler(),
        LogisticRegression(C=0.01, max_iter=5000),
    )
    boost = HistGradientBoostingClassifier(
        max_depth=2, learning_rate=0.02, max_iter=200, min_samples_leaf=50,
        l2_regularization=1.0, early_stopping=False, random_state=0,
    )
    return VotingClassifier([("logit", logit), ("boost", boost)], voting="soft", weights=[3, 1])
