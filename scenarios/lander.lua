-- Flies Lunar Lander: brakes to a speed that falls with altitude, then
-- holds thrust 2-3 for the last thousand feet.  The first flight is left to
-- fall, to see the shields burn and the lander burn up.
local function bcd(b) return (b >> 4) * 10 + (b & 15) end
local function alt(ctx) return bcd(ctx.u8(16)) * 10000 + bcd(ctx.u8(17)) * 100 + bcd(ctx.u8(18)) end
local function vel(ctx) local v = ctx.u8(28) * 256 + ctx.u8(29) if v >= 32768 then v = v - 65536 end return v end
local cur = -1
local function set(ctx, r)
  if r ~= cur then
    if cur >= 0 then ctx.key(tostring(cur), false) end
    ctx.key(tostring(r), true)
    cur = r
  end
end
local function fly(frames, pilot)
  return {call = function(ctx, age)
    local a, v = alt(ctx), vel(ctx)
    if pilot then
      local r
      if a < 1000 then r = (v > 40) and 3 or 2
      else
        local target = math.max(80, math.min(360, a / 60))
        r = (v > target + 60) and 9 or ((v > target) and 1 or 0)
      end
      set(ctx, r)
    end
    if age % 240 == 0 then
      print(string.format("f=%d state=%d alt=%d vel=%d thrust=%d fuel=%x%02x", ctx.frames(), ctx.u8(26), a, v, ctx.u8(27), ctx.u8(21), ctx.u8(22)))
    end
    if age % 900 == 450 then manager.machine.video:snapshot() end
    if ctx.u8(26) == 2 then
      print(string.format("RESULT flight over alt=%d vel=%d", a, v))
      if cur >= 0 then ctx.key(tostring(cur), false) cur = -1 end
      return false
    end
    return age < frames
  end}
end
return {
  {level = 1, tap = true, timeout = 3000},
  {wait = 30},
  {press = "4", hold = 12},
  {level = 5, timeout = 3000},
  {wait = 30},
  {snap = "start"},
  {press = "SPACE"},
  fly(4000, false),
  {wait = 20}, {snap = "boom"},
  {wait = 60}, {snap = "burned"},
  {press = "SPACE"},
  fly(8000, true),
  {wait = 30}, {snap = "landed"},
  {wait = 60}, {snap = "landed2"},
  {press = "BREAK"},
  {level = 1, timeout = 3000},
  {wait = 30},
  {snap = "lobby"},
}
