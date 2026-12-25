# stops at first mistake
set -e

python make_data.py > /dev/null
python load_data.py
echo
python match_payments.py
echo
python ask_ai.py
echo
python score.py
