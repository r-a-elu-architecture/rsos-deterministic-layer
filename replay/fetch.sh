#!/usr/bin/env bash
# Fetch the public inputs of one test into DIR, exactly as the published runs did.   usage: replay/fetch.sh det1|det2|det3|det4|det5|det6 DIR
set -eo pipefail
T=$1; D=$2; R=$(cd "$(dirname "$0")/.." && pwd); mkdir -p "$D"
f() { for t in 1 2 3 4 5; do git -C "$1" -c gc.auto=0 -c maintenance.auto=false fetch -q "${@:2}" && return 0; sleep 3; done; return 1; }
case $T in
  det1)
    while read name sha; do d=$D/$name; repo=$(echo $name | sed 's/_/\//'); git init -q $d
      f $d --depth 30 --filter=blob:limit=256k https://github.com/$repo.git $sha; git -C $d checkout -q FETCH_HEAD; done < $R/record/law1/PINS_LAW1.txt ;;
  det2|det3)
    mkdir -p $D/repos
    declare -A U=([astropy]=astropy/astropy [django]=django/django [flask]=pallets/flask [matplotlib]=matplotlib/matplotlib [pylint]=pylint-dev/pylint
      [pytest]=pytest-dev/pytest [requests]=psf/requests [scikit-learn]=scikit-learn/scikit-learn [sphinx]=sphinx-doc/sphinx [sqlfluff]=sqlfluff/sqlfluff
      [sympy]=sympy/sympy [xarray]=pydata/xarray [conan]=conan-io/conan [reflex]=reflex-dev/reflex [streamlink]=streamlink/streamlink)
    while read name c; do curl --retry 5 -fsSL -o $D/$name.jsonl https://huggingface.co/datasets/swe-qa/SWE-QA-Benchmark/resolve/main/$name.jsonl
      git init -q $D/repos/$name; f $D/repos/$name --depth 1 https://github.com/${U[$name]}.git $c; done < $R/record/det2/PINS_DET2.txt ;;
  det4)
    mkdir -p $D/repos; curl --retry 5 -fsSL -o $D/test.jsonl https://huggingface.co/datasets/TIGER-Lab/SWE-QA-Pro-Bench/resolve/main/data/test.jsonl
    while read repo c; do d=$D/repos/${repo//\//_}; git init -q $d; f $d --depth 1 https://github.com/$repo.git $c; done < $R/record/det4/PINS_DET4.txt ;;
  det5|det6)
    mkdir -p $D/repos; curl --retry 5 -fsSL -o $D/test.parquet https://huggingface.co/datasets/princeton-nlp/SWE-bench_Lite/resolve/main/data/test-00000-of-00001.parquet
    while read iid repo c; do d=$D/repos/${repo//\//_}; [ -d $d ] || git init -q $d; f $d --depth 1 https://github.com/$repo.git $c; done < $R/record/$T/PINS_DET5.txt ;;
  *) echo "unknown test $T"; exit 2 ;;
esac
echo "fetched $T into $D"
