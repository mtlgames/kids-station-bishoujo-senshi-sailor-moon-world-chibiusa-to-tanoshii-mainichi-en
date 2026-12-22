#!/bin/bash
# Independent look at the image contact sheets: the review agent lists every cell that shows lettering.
# usage: bash tools/recon/survey_review.sh SPEC SHEET.png..     answers land beside each sheet as *.review.txt
S=$(python tools/skill.py)
SPEC=$1
shift
P=$(pwd -W)
for sheet in "$@"; do
  (
    out="${sheet%.png}.review.txt"
    cat > "${sheet%.png}.prompt.md" <<EOF
You are checking a survey of a Japanese PlayStation game's graphics. Look at the image $P/$sheet.
It is a contact sheet: each picture has a small yellow label above its top-left corner, such as 209_01f624.
List EVERY picture that contains Japanese lettering of any kind: kana, kanji, signs in a background, handwriting,
logos, book covers, buttons, single letters. Ignore the yellow labels, digits alone and Latin text.
Answer only with lines "label<TAB>the Japanese text you read", one per picture. If there is none, answer NONE.
EOF
    timeout 280 python -X utf8 "$S/scripts/review_agent.py" "$SPEC" --out "$out" --image "$sheet" \
      < "${sheet%.png}.prompt.md" > "${sheet%.png}.review.log" 2>&1
    echo "$sheet exit $? lines $(wc -l < "$out" 2>/dev/null)"
  ) &
  while [ "$(jobs -rp | wc -l)" -ge 5 ]; do sleep 1; done
done
wait
