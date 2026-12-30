"""中位數插補 + 兩兩交互作用項 + 標準化 + 強正則化 logistic regression。"""
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler


def build_model():
    return make_pipeline(
        SimpleImputer(strategy="median"),
        PolynomialFeatures(degree=2, interaction_only=True, include_bias=False),
        StandardScaler(),
        LogisticRegression(C=0.001, max_iter=5000),
    )
