-- Runtime drawlog probe for Hayate NDS: hooks the 12 px text reader at 0x0203D65C
-- (r0 = text box struct, r1 = string pointer, [r0+0x40] = byte offset) and logs
-- `TEXT <ptr> f<frame> <hex>` for each distinct drawn string, for jp_left.py --log.
-- Also watches ARM9 0x02092F64..0x02092F84 (password direction kanji 下右左上).
local logged = {}
local watch_hits = 0

L.on_exec(0x0203D65C, function()
  local st = memory.getregister("arm9.r0")
  local ptr = memory.getregister("arm9.r1")
  if ptr < 0x02000000 or ptr >= 0x02400000 then return end
  if memory.readdword(st + 0x40) ~= 0 then return end
  local bytes = {}
  for i = 0, 255 do
    local b = memory.readbyte(ptr + i)
    if b == 0 then break end
    bytes[#bytes + 1] = string.format("%02X", b)
  end
  if #bytes == 0 then return end
  local hx = table.concat(bytes)
  local key = string.format("%06X:%s", ptr, hx)
  if not logged[key] then
    logged[key] = true
    L.log(string.format("TEXT %06X f%d %s", ptr, L.frame, hx))
  end
end)

L.on_read(0x02092F64, 0x02092F84, function(addr)
  watch_hits = watch_hits + 1
  if watch_hits <= 20 then
    L.log(string.format("PASS_READ %08X pc=%08X f%d", addr, memory.getregister("arm9.r15"), L.frame))
  end
end)
