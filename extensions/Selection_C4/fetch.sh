set -e
mkdir -p raw
grep -E '^(ctu|ton)' manifest.tsv|xargs -P 5 -n 3 bash -c 'f=raw/$1; if ! test -f "$f"; then curl -fsSL --retry 2 --max-time 400 "$3" -o "$f.part" && mv "$f.part" "$f"; fi; echo "$2  $f" |sha256sum -c -' _
