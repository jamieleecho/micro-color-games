-- Headless playtest driver for MAME.
--
-- Boots the disk, types the LOADM, then works through a scenario: a Lua file
-- (named by the MCG_SCENARIO environment variable) returning a list of steps.
-- Each step is a table with one of:
--
--   {level = n}            wait until McgGlobals says level n is running,
--                          tapping SPACE meanwhile if `tap` is set
--   {wait = frames}        do nothing for a while
--   {press = "KEY", hold = frames}   press and release a key
--   {down = "KEY"} / {up = "KEY"}    hold or let go of a key
--   {snap = "name"}        save a screenshot as build/playtest/<name>.png
--   {trace = frames, every = n}      print the game's 14 bytes for a while
--   {call = function(ctx) ... end}   arbitrary; return true to stay on step
--
-- Keys are named as on the CoCo keyboard: A-Z, 0-9, UP, DOWN, LEFT, RIGHT,
-- SPACE, ENTER, BREAK, SHIFT, CTRL, ALT, CLEAR, and / , . - : ;
--
-- The level number and a magic number sit at the start of DynoSprite's
-- UserGlobals block ($2620); see McgGlobals in game/shared/mcg.h.

local GLOBALS = 0x2620
local MAGIC0, MAGIC1 = 0x4d, 0x43
local BOOT = 240

local scenario_path = os.getenv("MCG_SCENARIO")
local steps = dofile(scenario_path)
local snapdir = os.getenv("MCG_SNAPDIR") or "build/playtest"

local keymap = nil
local function build_keymap()
  keymap = {}
  for tag, port in pairs(manager.machine.ioport.ports) do
    if tag:match("^:row") then
      for name, f in pairs(port.fields) do
        local k = name:match("^(%S+)")
        if k then keymap[k:upper()] = f end
      end
    end
  end
end

local function set_key(k, on)
  if not keymap then build_keymap() end
  local f = keymap[k]
  if not f then print("no such key " .. k) return end
  f:set_value(on and 1 or 0)
end

local frames = 0
local step = 1
local step_start = nil
local held = {}

local function mem()
  return manager.machine.devices[":maincpu"].spaces["program"]
end

-- A level counts as running once its controller's tick (McgGlobals.tick)
-- has moved: objects initialise, and set the level number, while the level
-- is still loading.
local last_tick, last_level = -1, -1
local function level_running()
  local m = mem()
  if m:read_u8(GLOBALS + 1) ~= MAGIC0 or m:read_u8(GLOBALS + 2) ~= MAGIC1 then
    return -1
  end
  local lv, tk = m:read_u8(GLOBALS + 3), m:read_u8(GLOBALS + 15)
  local moving = lv == last_level and tk ~= last_tick and tk > 2
  last_tick, last_level = tk, lv
  if moving then return lv end
  return -1
end

local function snap(name)
  manager.machine.video:snapshot()
  print(string.format("snap %s at frame %d", name, frames))
end

local ctx = {}
ctx.mem = mem
ctx.key = set_key
ctx.level = level_running
ctx.globals = GLOBALS
ctx.frames = function() return frames end
ctx.u8 = function(off) return mem():read_u8(GLOBALS + off) end

local function trace_line()
  local m = mem()
  local t = {}
  for i = 0, 15 do t[#t + 1] = string.format("%02x", m:read_u8(GLOBALS + 16 + i)) end
  return table.concat(t, " ")
end
ctx.trace = trace_line

local function tick()
  frames = frames + 1
  if frames == BOOT then
    manager.machine.natkeyboard:post('LOADM"MCG":EXEC\n')
    return
  end
  -- Typing the command takes a while, and a SPACE tapped meanwhile lands in
  -- the middle of it.
  if frames < BOOT + 400 then return end
  local s = steps[step]
  if s == nil then
    if not ctx.done then
      ctx.done = true
      print(string.format("scenario complete at frame %d", frames))
      manager.machine:exit()
    end
    return
  end
  if step_start == nil then step_start = frames end
  local age = frames - step_start
  local advance = false

  if s.level then
    local lv = level_running()
    if s.tap then set_key("SPACE", (age % 90) < 20) end
    if s.snapwait and age % s.snapwait == 0 then snap("waiting") end
    if lv == s.level then
      if s.tap then set_key("SPACE", false) end
      print(string.format("level %d running at frame %d", lv, frames))
      advance = true
    elseif s.timeout and age > s.timeout then
      print(string.format("TIMEOUT waiting for level %d (now %d) at frame %d", s.level, lv, frames))
      snap("timeout")
      ctx.failed = true
      step = #steps + 1
    end
  elseif s.wait then
    advance = age >= s.wait
  elseif s.press then
    local hold = s.hold or 10
    if age == 0 then set_key(s.press, true) end
    if age == hold then set_key(s.press, false) end
    advance = age >= hold + (s.gap or 6)
  elseif s.down then
    set_key(s.down, true)
    advance = true
  elseif s.up then
    set_key(s.up, false)
    advance = true
  elseif s.snap then
    snap(s.snap)
    advance = true
  elseif s.trace then
    if age % (s.every or 15) == 0 then
      print(string.format("f=%d L=%d | %s", frames, level_running(), trace_line()))
    end
    advance = age >= s.trace
  elseif s.call then
    advance = not s.call(ctx, age)
  end
  if advance then
    step = step + 1
    step_start = nil
  end
end

-- The subscription must be kept, or it is collected and the driver stops.
frame_notifier = emu.add_machine_frame_notifier(tick)
