set -eu
sha256sum -c plan.sha256 input.sha256
python -u fit.py >fit.log 2>&1
