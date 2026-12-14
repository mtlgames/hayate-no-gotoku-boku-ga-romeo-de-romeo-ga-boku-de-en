-- Fast text-coverage viewer: loops DEMO's first MesHit over every row in OUT/queue.tsv,
-- logging `TEXT <tag> f<frame> <hex>` when the game reads the injected string buffer.
local queue = assert(io.open(OUT .. "/queue.tsv", "r"))
local code, pc = 0x222c008, 0x222bf74
local buf = code + 0x500
local again, tag, cur_hex, seen, start, done_flag
local count = 0

local function byteword(a, v)
  for i = 0, 3 do memory.writebyte(a + i, math.floor(v / 256 ^ i) % 256) end
end

L.on_read(buf, buf, function()
  if tag and not seen then
    seen = true
    L.log(string.format("TEXT %s f%d %s", tag, L.frame, cur_hex))
    count = count + 1
  end
end)

L.on_exec(0x2037420, function()
  local args = memory.getregister("arm9.r1")
  local p = memory.readdword(pc)
  assert(memory.getregister("arm9.r0") == 3 and p < 0x500 and memory.readbyte(code + p) == 0x80)
  if not again then
    for off = p - 13, 0, -1 do
      if memory.readbyte(code + off) == 0x80 and memory.readbyte(code + off + 1) == 0x28
          and memory.readbyte(code + off + 2) == 0x75 and memory.readbyte(code + off + 3) == 3
          and memory.readbyte(code + off + 4) == 2 then
        again = off + 13
        break
      end
    end
    assert(again and memory.readbyte(code + again) == 0x29)
  end
  local line = queue:read("*l")
  if not line then
    done_flag = true
    queue:close()
    L.log("COVER_DONE " .. count)
    L.stop()
    return
  end
  local key, t, hx = line:match("^(%S+)%s+(%x+)%s*(%x*)")
  assert(key and t, "bad queue line: " .. tostring(line))
  tag, cur_hex, seen, start = t, hx or "", false, L.frame
  local data = cur_hex:gsub("..", function(s) return string.char(tonumber(s, 16)) end)
  assert(#data < 0x300)
  for i = 1, #data do memory.writebyte(buf + i - 1, data:byte(i)) end
  memory.writebyte(buf + #data, 0)
  byteword(args + 4, buf)
  byteword(args + 8, buf + #data)
  memory.writebyte(code + p + 13, 0x11)
  byteword(code + p + 14, again)
end)

L.on_frame(function(n)
  if done_flag then return end
  if not start then return end
  if seen then
    -- Hold Y (Skip text) and pulse A to advance as fast as the engine accepts.
    if (n - start) % 2 == 0 then
      L.press("y", 2)
    else
      L.press("a", 1)
    end
  end
end)
