#!/bin/bash
set -eu
cd "$(dirname "$0")"
for f in training testing; do
 if ! test -f "$f.csv"; then
 curl -fSL --retry 2 "https://raw.githubusercontent.com/tichill/UNSW_DATA/be2bd5e78efd3205e0391d53334718409b6bd06e/UNSW_NB15_${f}-set.csv" -o "$f.csv"
 fi
done
sha256sum -c unsw.sha256
