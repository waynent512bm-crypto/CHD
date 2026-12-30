"""衍生特徵 + 中位數插補(含缺失指標) + 標準化 + logistic regression(L2)。"""
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler


def add_features(X):
    X = X.copy()
    X["pulsePressure"] = X["sysBP"] - X["diaBP"]
    X["age_x_cigs"] = X["age"] * X["cigsPerDay"]
    X["age_x_male"] = X["age"] * X["male"]
    return X


def build_model():
    return make_pipeline(
        FunctionTransformer(add_features),
        SimpleImputer(strategy="median", add_indicator=True),
        StandardScaler(),
        LogisticRegression(C=0.01, max_iter=5000),
    )
