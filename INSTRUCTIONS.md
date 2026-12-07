# INSTRUCTIONS

Running log of the project, one section per phase: what was done and why,
files touched, exact commands to re-run, where outputs go, key findings and
commit hashes. All commands are run from the repository root.

---

## Setup

### 1. Clone

```sh
git clone https://github.com/prabhatsin/Assignment_Junior_DataScientist.git
cd Assignment_Junior_DataScientist
```

### 2. Create the virtual environment and install dependencies

Developed and tested with Python 3.12.3.

```sh
python3 -m venv .venv
source .venv/bin/activate          # zsh / bash
pip install --upgrade pip
pip install -r requirements.txt
```

All scripts below are invoked with `.venv/bin/python` so they work even
without activating the venv.

### 3. Create the (git-ignored) data folders

```sh
mkdir -p data/raw data/clean data/processed
```

### 4. How to run each phase

| Phase | What it does | Command |
|---|---|---|
| 1 | Download + extract REFIT raw and cleaned archives | `.venv/bin/python src/download_data.py` _(added in Phase 1)_ |
| 2 | Inspect + clean raw House 1 | `.venv/bin/python src/clean_raw_house1.py` _(added in Phase 2)_ |
| 3 | Washing-machine EDA | _added in Phase 3_ |
| 4 | Disaggregation model + evaluation | _added in Phase 4_ |
| All | End-to-end run | `./run_all.sh` _(added in Phase 6)_ |

---

## Phase 0 - Setup

**What and why.** Created the project skeleton so later phases have a fixed,
reproducible place for code, data and outputs.

- `python3 -m venv .venv` gives an isolated interpreter; every command uses
  `.venv/bin/python`.
- Installed only the packages used directly: pandas, numpy (data handling),
  matplotlib (figures), scikit-learn (metrics / baselines), lightgbm (model),
  py7zr (extract `.7z` archives from Python), requests (downloads),
  jupyter (optional notebooks).
- `requirements.txt` pins exactly those packages. It is hand-written, not
  produced by `pip freeze`, so it does not lock transitive dependencies.
- `.gitignore` keeps data (`data/`, `*.7z`, CSVs), the venv, caches,
  notebook checkpoints and the assignment PDF out of the public repo.
  `reports/figures/` is committed on purpose.

**Files created.**
`.gitignore`, `requirements.txt`, `README.md` (skeleton), `INSTRUCTIONS.md`,
`src/.gitkeep`, `notebooks/.gitkeep`, `reports/figures/.gitkeep`.
`data/raw`, `data/clean`, `data/processed` exist locally but are git-ignored.

**Re-run.** Steps 2-3 of Setup above.

**Outputs.** `.venv/` (local only).

**Key findings.**
- Python 3.12.3; pinned versions: pandas 3.1.2, numpy 2.5.5,
  matplotlib 3.11.2, scikit-learn 1.9.1, lightgbm 4.7.0, py7zr 1.1.4,
  requests 2.34.2, jupyter 1.1.1.
- The GitHub remote was empty, so this is the first commit on `main`.

**Commits.** `303103b` (setup), plus a follow-up docs commit recording this hash.
