# GTP Final Project — Brain Network Games on OASIS

Game Theory & Graph Analysis course project. See [PLAN.md](PLAN.md) for the full plan and TODO list.

## Setup
```
pip install -r requirements.txt
ln -s /path/to/unzipped/OASIS4students data   # or pass --data-dir
python code/phase1.py
python code/phase2.py   # Stag Hunt game (needs outputs/ from phase1; ~2.5 min with permutation test)
python code/baseline_levels.py   # earlier 3-level model, kept for comparison
```

## Push to GitHub (run on your own machine)
```
git remote add origin https://github.com/<user>/<repo>.git
git branch -M main
git push -u origin main
```
