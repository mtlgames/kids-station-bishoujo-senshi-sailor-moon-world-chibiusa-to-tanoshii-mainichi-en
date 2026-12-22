#!/bin/sh
# Loads each stress save (tools/debug/save.py cases work/saves) through the game's own menus and opens the sticker album
# and the story menu -> work/qa/stress/<save>_<menu>/f*.png; tools/sheets.py scenes puts them on its sheets.
#   sh tools/routes/stress_menus.sh          about 4 minutes, 3 emulators
cd "$(dirname "$0")/../.." || exit 2
EMU="$(python tools/skill.py)/scripts/emu.py"
OUT=work/qa/stress
mkdir -p "$OUT"
# the last line of load.txt waits 1800 frames on the main menu; Luna takes keys after ~2800
for menu in album:circle:2400 stories:triangle:3600; do
  name=${menu%%:*}; rest=${menu#*:}
  { cat tools/routes/load.txt; echo "1000 -"; echo "6 ${rest%%:*}"; echo "${rest#*:} -"; } > "$OUT/$name.txt"
done
fail=0
for menu in album stories; do
  pids=
  for save in work/saves/stress_*.mcd; do
    run="$(basename "$save" .mcd)_$menu"
    rm -f "$OUT/$run"/*.png
    EMU_SLOTS=3 python -X utf8 "$EMU" build/sailor_moon_world_en.cue --out "$OUT/$run" --sav "$save" \
      --route "$OUT/$menu.txt" --shot-every 300 > "$OUT/$run.log" 2>&1 &
    pids="$pids $!"
  done
  for p in $pids; do wait "$p" || fail=1; done
done
exit $fail
