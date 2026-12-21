-- Plays Egg Catch: the driver chases the nearest egg, throws at the bird
-- when it passes overhead, and has lapses.
local lazy = false
-- Past its frame budget the driver gives up, so a game played too well still
-- reaches game over (and the checker sees it) rather than timing out; at twice
-- the budget it stops waiting.
local function play(frames, skill)
  return {call = function(ctx, age)
    local kx = ctx.u8(22) + 12
    local on = ctx.u8(23)
    local goal = nil
    for k = 0, 2 do
      if on & (1 << k) ~= 0 then
        local ex = ctx.u8(24 + k) + 3
        if goal == nil or math.abs(ex - kx) < math.abs(goal - kx) then goal = ex end
      end
    end
    if age % 120 == 0 then lazy = math.random(100) <= skill end
    if age >= frames then lazy = true end
    local l, r = false, false
    if goal and not lazy then
      if goal < kx - 3 then l = true elseif goal > kx + 3 then r = true end
    end
    ctx.key("A", l) ctx.key("S", r)
    local bx = ctx.u8(28) + 11
    ctx.key("SPACE", not lazy and age % 8 < 3 and math.abs(bx - kx) < 6)
    if age % 600 == 0 then
      print(string.format("f=%d state=%d score=%02x%02x cracked=%d caught=%d", ctx.frames(),
        ctx.u8(20), ctx.u8(16), ctx.u8(17), ctx.u8(21), ctx.u8(27)))
    end
    if age % 1200 == 400 then manager.machine.video:snapshot() end
    if ctx.u8(20) == 2 then
      print(string.format("RESULT game over score=%02x%02x cracked=%d", ctx.u8(16), ctx.u8(17), ctx.u8(21)))
      ctx.key("A", false) ctx.key("S", false) ctx.key("SPACE", false) return false
    end
    return age < 2 * frames
  end}
end
return {
  {level = 1, tap = true, timeout = 3000},
  {wait = 30},
  {press = "3", hold = 12},
  {level = 4, timeout = 3000},
  {wait = 30},
  {snap = "start"},
  {press = "SPACE"},
  {wait = 30},
  play(30000, 25),
  {wait = 60},
  {snap = "over"},
  {press = "SPACE"},
  {wait = 60},
  {snap = "again"},
  {press = "BREAK"},
  {level = 1, timeout = 3000},
  {wait = 30},
  {snap = "lobby"},
}
