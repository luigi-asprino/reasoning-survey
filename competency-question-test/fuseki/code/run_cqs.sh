#!/bin/bash
# Run the competency questions under one Jena reasoner.
# usage: run_cqs.sh [-d dul43|lite] REASONER      (none transitive rdfs owl-micro owl-mini owl compiled)
# env:   JENA_CP  classpath with the Jena 4.x jars incl. jena-shacl (e.g. "apache-jena-4.9.0/lib/*")
#        XMX      heap (default 3g)   LIMIT  seconds per query (default 120; use 20 for owl-*)
#        BUDGET   total seconds before giving up on a reasoner that keeps timing out (default 1800)
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"; FUS="$(dirname "$HERE")"; PROFILE="$FUS/../../jena-rule-profile/code"
v=dul43; [ "$1" = "-d" ] && { v=$2; shift 2; }
r=$1; [ -n "$r" ] || { sed -n 2,7p "$0"; exit 1; }
: "${JENA_CP:?set JENA_CP to the Jena jars}"
mkdir -p "$FUS/work" "$FUS/results/raw"
cd "$FUS/work"
[ -f "$FUS/data/queries.json" ] && [ -f all_$v.txt ] || python3 "$HERE/prepare_cqs.py" --dul "$([ $v = lite ] && echo DUL-lite.ttl || echo DUL43.ttl)"
[ -f RunCQ.class ] || javac -cp "$JENA_CP" -d . "$HERE/RunCQ.java"
rules=-
if [ "$r" = compiled ]; then
  [ -f compiled_$v.rules ] || python3 "$PROFILE/compile_rules.py" -o compiled_$v.rules $(cat onto_$v.txt)
  rules=file:$PWD/compiled_$v.rules
fi
out="$FUS/results/raw/res_${v}_$r.jsonl"; log="log_${v}_$r.txt"; : > "$log"
start=$(date +%s)
# RunCQ exits with 2 after a per-query timeout (the query is recorded); restart to continue with the next one
while true; do
  set +e
  java -Xss64m -Xmx${XMX:-3g} -cp "$JENA_CP:." RunCQ $r all_$v.txt "$FUS/data/queries.json" "$out" $rules - ${LIMIT:-120} >> "$log" 2>&1; rc=$?
  set -e
  [ $rc = 2 ] && [ $(($(date +%s)-start)) -lt ${BUDGET:-1800} ] && continue
  break
done
echo "$r: exit $rc, $(wc -l < "$out") results in $out"
