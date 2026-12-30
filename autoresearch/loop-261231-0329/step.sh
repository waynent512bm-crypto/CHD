#!/usr/bin/env bash
# 用法: step.sh <輪次> "<改了什麼>"  — commit → verify → guard → keep/revert → 記錄
set -u
G='git -c user.name=User -c user.email=waynent512bm@gmail.com'
D=autoresearch/loop-261231-0329; R=$D/results.tsv
$G add model.py && $G commit -q -m "experiment: $2" || exit 1
C=$(git rev-parse --short HEAD)
best=$(awk -F'\t' '$8=="keep"||$8=="baseline"{b=$4}END{print b}' $R)
if m=$(python evaluate.py 2>$D/folds.tmp); then
  folds=$(tail -1 $D/folds.tmp)
  if bash $D/guard.sh; then g=pass; else g=fail; fi
  delta=$(awk -v a=$m -v b=$best 'BEGIN{printf "%+.6f",a-b}')
  if [ $g = pass ] && awk -v a=$m -v b=$best 'BEGIN{exit !(a>b)}'; then s=keep; else s=discard; fi
else m=NA; delta=NA; g=-; s=crash; folds=$(tail -3 $D/folds.tmp | tr '\n' ' '); fi
rm -f $D/folds.tmp
[ $s = keep ] || $G revert --no-edit HEAD >/dev/null
printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$1" "$(date +%T)" $C $m $delta $g "$folds" $s "$2" >> $R
tail -1 $R
