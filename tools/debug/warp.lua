-- Hayate NDS, adapted from warp.lua.template. Run from a cold boot.
-- SCENE_FLAG/VAL come from scene_states.py. No exec hooks needed for these warps.
local peek, poke, word = memory.readbyte, memory.writebyte, memory.readdword
local mode, task, name = 0x209c914, 0x238d090, 0x222bfb8
local vm, code = 0x222bf6c, 0x222c008
local function put(a,s)
  for i=1,#s do poke(a+i-1,s:byte(i)) end
end
local function matches(a,s)
  for i=1,#s do if peek(a+i-1)~=s:byte(i) then return false end end
  return true
end

-- Mode number, then optional pad/touch steps after the initial fade.
local menus = {
  title={1}, intermission={5}, gallery={6}, dress={7}, add={8},
  load={9}, save={5,"down down down a"}, reload={5,"up a"}, extras={12}, contents={13},
  options={14}, cheap_title={16}, credits={17}, clear_save={19},
  arcade1={20}, arcade2={21}, arcade3={22}, arcade4={23}, arcade5={24},
  wardrobe={25}, password={26}, communication={27}, minigames={29},
  card_error={30}, reset={14,"up a"}, system_voice={14,"up up right"},
  outfit_price={7,"right a"}, extra_entry={12,"a"},
  outfit_warn={7,"down a"}, locked={6,"down a 100 t80,146"},
  unlock={26}, unlock_voice={26},
  cg_list={6,"a"}, cg_entry={6,"a 120 t39,105"},
  voice_list={6,"down a"}, voice_entry={6,"down a 100 t80,146"},
  costume_list={6,"down down a"}, costume_entry={6,"down down a 100 t80,146"},
  save_slot={5,"down down down a 170 a 90 up a 130 a"},
  load_slot={9,"a"}, delete_prompt={9,"a 75 down a"}, load_game={9,"a 75 a 120 a"}
}
local categories={cg_list=0,cg_entry=0,voice_list=1,voice_entry=1,costume_list=2,costume_entry=2}
local story={
  history={"PROLOGUE","a a 120 x"}, choices={"ZMINIGAME","a"},
  map={"ZMINIMAP","a a"}
}
local handlers={
  ZDEBUG=0x7b9c, map=0x8508, choices=0x7794, retro=0x881c,
  clean=0x8428, meter=0x86a8, elevator=0x8564, pudding=0x86c8,
  sumo=0x8584, mahjong=0x86e8, hamster=0x870c, shoot=0x872c,
  bad=0x8258, karaoke=0x85c8, dance=0x860c, dance_input=0x8684
}
-- Resolve a branch in the linked CODE copy by handler occurrence. Distances
-- count bytes back from 80 to the start of the call's argument sequence.
-- retro instead starts just after MesHit's stack cleanup, before a literal.
local jumps={
  quiz={0x7420,2,-13,"TOEND"},
  monologue={0x7420,9,-13,"PROLOGUE"},
  paid={0x7420,154,-13,"HINA0001"},
  clean={0x8428,1,10}, retro={0x7420,3,-13}, meter={0x86a8,1,5},
  dance={0x860c,1,57}, elevator={0x88d8,1,15}, pudding={0x88d8,2,15},
  sumo={0x7e4c,1,20}, mahjong={0x88d8,3,59}, hamster={0x88d8,4,15},
  shoot={0x88d8,5,15}, bad={0x88d8,6,15}, karaoke={0x7e4c,3,20,"HINA0001"},
  nagi_end={0x7ad0,9,15,"NAGI00082"}, hina_end={0x7228,20,25,"HINA0013"},
  ayum_end={0x7228,46,25,"AYUM0100"}, isum_end={0x7228,36,25,"ISUM0061"},
  mari_end={0x7228,13,25,"MARI0090"}, saku_end={0x7228,34,25,"SAKU0090"},
  dance_input={0x860c,1,57},
  -- Last exchange before each exit. Resume after the preceding MesHit.
  add0_end={0x7420,388,-13,"ADD0000"}, add1_end={0x7420,238,-13,"ADD1000"},
  add2_end6={0x749c,246,10,"ADD2000"}, isum_normal={0x7420,83,-13,"ISUM0060"},
  ayum_continue={0x7420,353,-13,"AYUM0100"}
}
for i,k in ipairs({61,111,172,216,269}) do jumps["add2_end"..i]={0x7420,k,-13,"ADD2000"} end
for i,k in ipairs({49,98,168,202}) do jumps["add3_end"..i]={0x7420,k,-13,"ADD3000"} end
local loss,number=(SCENE or ""):match("^bad_([A-Z0-9]+)_?(%d*)$")
if loss then
  jumps[SCENE]={0x88d8,tonumber(number) or 1,15,loss}
  handlers[SCENE]=0x8258
end
local function call(id)
  return string.char(0x80,id%256,math.floor(id/256),3,2)
end
local function branch(p,j)
  local sig,remaining=call(j[1]),j[2]
  for pos=0,word(name+0x20)-5 do
    if matches(code+pos,sig) then
      remaining=remaining-1
      if remaining==0 then
        local dest=pos-j[3]
        assert(dest>p+17 and matches(code+p+5,string.char(0x2a,0,0x31)))
        -- Unaligned writedword rounds DOWN on DeSmuME. Write 11 + u32 by byte.
        poke(code+p+13,0x11)
        for i=0,3 do poke(code+p+14+i,math.floor(dest/256^i)%256) end
        L.log(string.format("BRANCH %x -> %x",p,dest))
        return dest
      end
    end
  end
  error("No linked target for "..SCENE)
end
local function inputs(keys)
  if not keys then return end
  L.press("-",190)
  for key in keys:gmatch("%S+") do
    if tonumber(key) then L.press("-",tonumber(key))
    else L.press(key,5) L.press("-",40) end
  end
end

local menu,j,route=menus[SCENE],jumps[SCENE],story[SCENE]
local stem=j and (j[4] or "ZMINIGAME") or route and route[1] or SCENE
local warped,last,from,dest=not SCENE
local cardFailure=false
local function trigger()
  if menu then
    if not NO_RAM_CHEAT then
      if menu[1]==6 and SCENE~="locked" then
        -- Outfits, sound clips and event CGs, in RAM only.
        put(0x209b841,string.rep(string.char(255),0x55))
        put(0x209b897,string.rep(string.char(255),7))
      elseif menu[1]==12 then
        poke(0x209b896,15)
      end
    end
    if menu[1]==5 then
      put(0x209c8a8,"NAGI0001\0")
    end
    poke(mode,menu[1])
    inputs(menu[2])
  elseif stem~="DEMO" then
    assert(stem:match("^[A-Z0-9_]+$") and #stem<=10,"Unknown scene "..stem)
    put(0x209c8a8,stem.."\0")
    poke(mode,4)
    if route then inputs(route[2]) end
  end
end
local function reached()
  if not warped or peek(SCENE_FLAG)~=SCENE_VAL then return false end
  if not SCENE then return true end
  if menu then
    if categories[SCENE] then
      return word(0x238d120)==0x2048840 and word(0x238dddc)==categories[SCENE]
    elseif SCENE=="extra_entry" then
      return matches(name,"ADD0000.SPC\0")
    elseif SCENE=="load_game" then
      return matches(name,"NAGI0001.SPC\0") and matches(code+word(vm+8),call(0x7420))
    elseif SCENE=="card_error" then
      return cardFailure
    end
    return true
  end
  if not matches(name,stem..".SPC\0") then return false end
  local active,p=word(vm),word(vm+8)
  if active<0x2200000 or active>=0x2400000 or p>=0x20000 then return false end
  if j and (not dest or p<dest) then return false end
  -- The quiz runs a child SPC inside BUTLER. Use the current frame's CODE.
  return matches(word(active+0x28)+p,call(handlers[SCENE] or 0x7420))
end
L.on_frame(function(n)
  if SCENE=="quiz" and dest and n%12==0 then
    local game=word(0x20a4c00)
    if game>0x2000000 and game<0x2400000 and word(game+0x4f4c)==0 then
      L.press("a",3)
    end
  end
  if (SCENE=="unlock" or SCENE=="unlock_voice") and n==600 then
    assert(word(0x238d120)==0x206a250)
    memory.writedword(0x209cacc,SCENE=="unlock" and 0 or 10)
    memory.writeword(0x238d114,0x950)
  end
  if not warped and peek(mode)==3 and peek(task)==1 and word(task+12)==0x202ecdc then
    trigger()
    warped=true
    L.log("WARP "..SCENE.." frame "..n)
  end
  if warped and SCENE=="card_error" and not cardFailure and word(0x238d120)==0x204ed9c
      and memory.readword(0x238d114)==0x110 then
    -- Return failure to the card task, without changing the actual file.
    memory.writedword(0x238d168,-1)
    cardFailure=true
  end
  if warped and j and matches(name,stem..".SPC\0") then
    local p=word(vm+8)
    if not from and p<0x20000 and matches(code+p,call(0x7420)) then
      from,dest=p,branch(p,j)
    end
    if from==p and n%16==0 then L.press("a",3) end
    if SCENE=="dance_input" and dest and p>=dest and matches(code+p,call(0x7420))
        and n%16==0 then L.press("a",3) end
  end
  if SCENE_FLAG then
    local ok=reached()
    if ok~=last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ")..(SCENE or "-").." frame "..n)
      last=ok
    end
  end
end)
