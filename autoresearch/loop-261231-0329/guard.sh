#!/usr/bin/env bash
# evaluate.py / split_data.py 未被更動、train.csv 未變、model.py 不讀任何檔案
git diff --quiet 6bef6e6 -- evaluate.py split_data.py || { echo "evaluator changed"; exit 1; }
echo "cd70fa1fc65dbda75c9125da35ef8098d20844bf008a079b752b02a239bdcc97 *data/processed/train.csv" | sha256sum -c --quiet || exit 1
! grep -nE "open\(|read_|loadtxt|genfromtxt|test\.csv|QC|data/" model.py
