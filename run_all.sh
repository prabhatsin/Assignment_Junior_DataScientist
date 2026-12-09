#!/usr/bin/env bash
# Run the whole pipeline end to end: setup -> data -> cleaning -> EDA -> model -> LOHO check -> derived stats.
#
# Usage:  ./run_all.sh
# Needs:  data/raw/REFIT_RAW_081116.7z and data/raw/CLEAN_REFIT_081116.7z
#         (download them in a browser - see README.md "Setup and run").
set -euo pipefail
cd "$(dirname "$0")"

PY=.venv/bin/python

step() {
    echo
    echo "=== $1 ==="
    local t0=$SECONDS
    shift
    "$@"
    echo "--- done in $((SECONDS - t0)) s"
}

if [ ! -x "$PY" ]; then
    step "Create .venv and install requirements" \
        bash -c "python3 -m venv .venv && .venv/bin/python -m pip install --quiet --upgrade pip && .venv/bin/python -m pip install --quiet -r requirements.txt"
fi

mkdir -p data/raw data/clean data/processed reports/figures

for f in REFIT_RAW_081116.7z CLEAN_REFIT_081116.7z; do
    if [ ! -s "data/raw/$f" ]; then
        echo "Missing data/raw/$f - the server refuses scripted downloads." >&2
        echo "Download it in a browser (URLs in README.md) and save it under that name." >&2
        exit 1
    fi
done

step "Phase 1: download readme + extract archives" "$PY" src/download_data.py
step "Phase 1: date coverage of all files"         "$PY" src/data_coverage.py
step "Phase 2: raw House 1 cleaning"               "$PY" src/clean_raw_house1.py
step "Phase 3: washing-machine EDA"                "$PY" src/wm_eda.py
step "Phase 4: disaggregation model"               "$PY" src/train_model.py
step "Phase 7: leave-one-house-out evaluation"   "$PY" src/evaluate_loho.py
step "Derived stats + check against RESULTS.md"  "$PY" src/derived_stats.py

echo
echo "All steps finished. Results: reports/ and reports/figures/; data in data/ (git-ignored)."
