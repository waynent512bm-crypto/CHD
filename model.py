"""中位數插補 + 連續欄位樣條 + logistic regression(L2)。"""
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import SplineTransformer, StandardScaler

CONT = ["age", "cigsPerDay", "totChol", "sysBP", "diaBP", "BMI", "heartRate", "glucose"]


def build_model():
    spline = make_pipeline(
        SimpleImputer(strategy="median"),
        SplineTransformer(n_knots=4, degree=3, knots="quantile", extrapolation="linear"),
        StandardScaler(),
    )
    other = make_pipeline(SimpleImputer(strategy="median"), StandardScaler())
    return make_pipeline(
        ColumnTransformer([("spline", spline, CONT)], remainder=other),
        LogisticRegression(C=0.01, max_iter=5000),
    )
