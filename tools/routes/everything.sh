#!/bin/sh
# All the emulator runs tools/qa.py judges, one after another, on build/sailor_moon_world_en.cue. Finished runs of the same
# disc are kept, so it can be started again after a stop. About 75 minutes with 3 emulators (~300 MB each).
#   sh tools/routes/everything.sh [JOBS]      then: python -X utf8 tools/qa.py sheets
cd "$(dirname "$0")/../.." || exit 2
jobs=${1:-3}
export EMU_SLOTS="${EMU_SLOTS:-10}"
fail=0
step() { # name, log, command..
  name=$1 log=work/qa/$2
  shift 2
  "$@" > "$log" 2>&1
  code=$?
  [ $code = 0 ] || fail=1
  echo "$(date +%H:%M) $name: exit $code, $(tail -1 "$log" | cut -c1-120)"
}
mkdir -p work/qa
step "opening screens" opening.log sh tools/routes/opening_shots.sh
step "stress saves' menus" stress.log sh tools/routes/stress_menus.sh
step "directed runs" tour_extra.log python -X utf8 tools/tour.py run --extra --jobs "$jobs"
step "every menu and event" tour_1.log python -X utf8 tools/tour.py run --jobs "$jobs"
step "games, easy and hard" tour_23.log python -X utf8 tools/tour.py run --seeds 2,3 --only "game_*" --jobs "$jobs"
step "scenes and saves" debug_en.log python -X utf8 tools/debug/check.py build/sailor_moon_world_en.cue --jobs "$jobs"
step "every line" linecheck.log python -X utf8 tools/linecheck.py --shoot --jobs "$jobs"
step "movies" movies.log sh tools/routes/movie_shots.sh
exit $fail
