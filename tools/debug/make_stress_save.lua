-- Seed RAM state (STRESS='full' or STRESS='zero') before warp.lua's save_slot saves Slot 1.
-- Run alongside warp.lua with --var "SCENE='save_slot'" --var "STRESS='full'".
local applied = false
local function put(a, s)
  for i = 1, #s do memory.writebyte(a + i - 1, s:byte(i)) end
end
local function set_pathos(val)
  local w = memory.readdword(0x0209C8B4)
  local cur = math.floor(w / 32) % 131072
  w = (w - cur * 32) + val * 32
  memory.writedword(0x0209C8B4, w)
end

L.on_frame(function(n)
  if not applied and n >= 450 and memory.readbyte(0x0238D090) == 0x0F then
    applied = true
    if STRESS == "full" then
      set_pathos(99999)
      put(0x0209B82C, string.char(0xFF))                              -- all routes cleared
      put(0x0209B841, string.rep(string.char(0xFF), 0x55))            -- all CGs, voices, costumes
      put(0x0209B896, string.char(15))                                -- all 4 bonus scenarios
      put(0x0209B897, string.rep(string.char(0xFF), 7))               -- remaining gallery/system unlocks
      L.log("STRESS_SEED full pathos=99999 frame=" .. n)
    else
      set_pathos(0)
      put(0x0209B82C, string.char(0))
      put(0x0209B841, string.rep(string.char(0), 0x55))
      put(0x0209B896, string.char(0))
      put(0x0209B897, string.rep(string.char(0), 7))
      L.log("STRESS_SEED zero pathos=0 frame=" .. n)
    end
  end
end)
