#!/bin/sh
# What blinks or changes on the opening's screens and title cards, for tools/tour.py pictures (1 minute, 10 emulators in
# the slots there are; fewer at a time with EMU_SLOTS).
#   sh tools/routes/opening_shots.sh [CUE] [OUT]      -> OUT/<run>/f*.png from frame 3000 on; exit 1 if a run failed
cue=${1:-build/sailor_moon_world_en.cue}
out=${2:-work/qa/opening}
skill=$(python tools/skill.py)
mkdir -p "$out"
pids=
run() { # name of the run, scene, frames, shot every, more options
  name=$1 scene=$2 frames=$3 every=$4
  shift 4
  rm -rf "${out:?}/$name"
  python -X utf8 "$skill/scripts/emu.py" "$cue" --out "$out/$name" --script tools/debug/warp.lua --var "SCENE='$scene'" \
    --var STAY=1 --frames "$frames" --shot-every "$every" "$@" > "$out/$name.log" 2>&1 &
  pids="$pids $!"
}
run title title 3600 7                                       # the prompt fades in and out
for delay in 0 9 17 26 35; do                                # rock, scissors or paper, drawn by the moment
  run "eyecatch_$delay" eyecatch_scissors 3300 7 --var "DELAY=$delay"
done
for time in 1 2 3 4; do                                      # every play time set once
  run "parents_$time" parents 3400 40 --script tools/debug/play_time.lua --var "TIME=$time"
done
bad=0
for p in $pids; do wait "$p" || bad=1; done
for name in title parents_1 parents_2 parents_3 parents_4 eyecatch_0 eyecatch_9 eyecatch_17 eyecatch_26 eyecatch_35; do
  rm -f "$out/$name"/f00[012]???.png                         # logos and notices on the way
done
exit $bad
