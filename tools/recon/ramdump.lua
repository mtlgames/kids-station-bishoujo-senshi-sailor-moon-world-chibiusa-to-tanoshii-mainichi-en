-- Dump main RAM 30 frames after a savestate loads: --var "OUTRAM='C:/abs/path.bin'" (needs --state-in).
L.on_frame(function(n)
  if n == 30 then
    L.dump_ram(OUTRAM)
    L.stop()
  end
end)
