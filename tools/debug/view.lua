-- Loop DEMO's first MesHit. Only the viewer overwrites later, unused DEMO code.
local queue = assert(io.open(OUT.."/queue.tsv","r"))
local index, start, key, tag, seen = 0
local code, pc = 0x222c008, 0x222bf74
local buf = code + 0x500
local again
local function byteword(a,v)
  for i=0,3 do memory.writebyte(a+i,math.floor(v/256^i)%256) end
end
L.on_read(buf,buf,function()
  if tag and not seen then
    seen=true
    L.log("TEXT "..tag)
  end
end)
L.on_exec(0x2037420,function()
  local args=memory.getregister("arm9.r1")
  local p=memory.readdword(pc)
  assert(memory.getregister("arm9.r0")==3 and p<0x500 and memory.readbyte(code+p)==0x80)
  if not again then
    -- Resume just after MesInfo, even if earlier operands have moved.
    for off=p-13,0,-1 do
      if memory.readbyte(code+off)==0x80 and memory.readbyte(code+off+1)==0x28
          and memory.readbyte(code+off+2)==0x75 and memory.readbyte(code+off+3)==3
          and memory.readbyte(code+off+4)==2 then
        again=off+13
        break
      end
    end
    assert(again and memory.readbyte(code+again)==0x29)
  end
  local line=assert(queue:read("*l"))
  local hex
  key,tag,hex=line:match("^(%S+)%s+(%x+)%s*(%x*)")
  local data=hex:gsub("..",function(s) return string.char(tonumber(s,16)) end)
  assert(#data<0x300)
  index=index+1
  start=L.frame
  seen=false
  for i=1,#data do memory.writebyte(buf+i-1,data:byte(i)) end
  memory.writebyte(buf+#data,0)
  byteword(args+4,buf)
  byteword(args+8,buf+#data)
  -- Jump after 80, 2A and 31 to the start of the argument list.
  memory.writebyte(code+p+13,0x11)
  byteword(code+p+14,again)
end)
L.on_frame(function(n)
  if not start or n-start<HOLD then return end
  if n-start==HOLD then
    L.shot(string.format("page%05d.png",index))
    L.log("VIEW "..key.." frame "..n)
    if not queue:read(0) then queue:close() L.stop() return end
  end
  if (n-start-HOLD)%15==0 then L.press("a",3) end
end)
