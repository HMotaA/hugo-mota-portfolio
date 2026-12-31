# The whole run, from this folder. First: cc -O3 -shared -fPIC -o libgbm.dylib gbm.c; python moments.py
cd "$(dirname "$0")"
for w in 0 1 2 3; do ( for wd in A B; do nice -n 10 ../../../../.venv/bin/python run.py r$w.jsonl $w 4 0 320 $wd line:0 rand:0 line:0.5 line:1 line:1.5 prod:1; done; nice -n 10 ../../../../.venv/bin/python run.py r$w.jsonl $w 4 320 600 A line:0 rand:0 line:0.5 line:1 line:1.5 prod:1 ) > log$w.txt 2>&1 & done; wait
