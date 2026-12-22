#!/bin/sh
# Every movie with captions on a built disc, to its end and back in the game, all runs at the same time (1.5 minutes).
#   sh tools/routes/movie_shots.sh [CUE] [OUT]      -> OUT/<scene>/ and its contact sheets; exit 1 if a run failed
cue=${1:-build/sailor_moon_world_en.cue}
out=${2:-work/qa/movies}
skill=$(python tools/skill.py)
mkdir -p "$out"
pids=
run() { # scene, frames, shot every
  python -X utf8 "$skill/scripts/emu.py" "$cue" --out "$out/$1" --script tools/debug/warp.lua --var "SCENE='$1'" \
    --var STAY=1 --frames "$2" --shot-every "$3" --sheet > "$out/$1.log" 2>&1 &
  pids="$pids $!"
}
run opening_movie_2 11000 60
run dance_movie 20000 120
run transform_0 9000 30 # Sailor Moon's movie first, then Chibi Moon's
for n in 1 2 3 4 5; do run "transform_$n" 7000 30; done
bad=0
for p in $pids; do wait "$p" || bad=1; done
exit $bad
