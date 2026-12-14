-- Inspect the mode dispatcher, active SPC and task memory at frame boundaries.
local w = memory.readdword
local function words(a, count)
  local t = {}
  for j = 0,count-1 do t[#t+1] = string.format("%x",w(a+j*4)) end
  return table.concat(t, " ")
end
local previous
L.on_frame(function(n)
  local m = words(0x209c914,2)
  local state = m .. " " .. words(0x222bfb8,3) .. " " .. words(0x20a4bfc,1)
  if previous ~= state or (INTERVAL and n%INTERVAL==0) then
    L.log(n .. " " .. state .. " : " .. words(BASE or 0x222bfe0,COUNT or 12))
    previous = state
  end
  if DUMP and n==DUMP then L.dump_ram(OUT .. "/mem.bin") end
end)
if HOOK then
  L.on_exec(HOOK,function()
    local r = memory.getregister("arm9.r1")
    L.log(string.format("hook r0 %x r1 %x args %s",memory.getregister("arm9.r0"),r,words(r,6)))
  end)
end
