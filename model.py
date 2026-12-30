"""偏態欄位取 log + 中位數插補 + 標準化 + logistic regression(L2)。"""
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

SKEWED = ["totChol", "sysBP", "diaBP", "BMI", "glucose"]


def build_model():
    return make_pipeline(
        ColumnTransformer(
            [("log", FunctionTransformer(np.log), SKEWED)], remainder="passthrough"
        ),
        SimpleImputer(strategy="median"),
        StandardScaler(),
        LogisticRegression(C=0.01, max_iter=5000),
    )
