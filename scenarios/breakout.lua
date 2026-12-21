-- Plays Breakout: the driver chases the ball with the paddle, with lapses.
local lazy = false
-- Past its frame budget the driver gives up, so a game played too well still
-- reaches game over (and the checker sees it) rather than timing out; at twice
-- the budget it stops waiting.
local function play(frames, skill)
  return {call = function(ctx, age)
    local y = ctx.u8(22)
    local py = ctx.u8(23)
    if age % 90 == 0 then lazy = math.random(100) <= skill end
    local c = py + 15
    local up, dn = false, false
    if not lazy then
      if c < y - 4 then dn = true elseif c > y + 6 then up = true end
    end
    if age >= frames then up, dn = c < y, c >= y end -- dodge the ball
    ctx.key("W", up) ctx.key("Z", dn)
    if age % 600 == 0 then
      print(string.format("f=%d state=%d score=%02x%02x ball=%d left=%d broken=%d fast=%d", ctx.frames(),
        ctx.u8(20), ctx.u8(16), ctx.u8(17), ctx.u8(19), ctx.u8(21), ctx.u8(24), ctx.u8(25)))
    end
    if age % 900 == 300 then manager.machine.video:snapshot() end
    if ctx.u8(20) == 4 then
      print(string.format("RESULT game over score=%02x%02x", ctx.u8(16), ctx.u8(17)))
      ctx.key("W", false) ctx.key("Z", false) return false
    end
    return age < 2 * frames
  end}
end
return {
  {level = 1, tap = true, timeout = 3000},
  {wait = 30},
  {press = "2", hold = 12},
  {level = 3, timeout = 3000},
  {wait = 30},
  {snap = "start"},
  {press = "SPACE"},
  {wait = 30},
  {snap = "ready"},
  play(40000, 8),
  {wait = 30},
  {snap = "over"},
  {press = "BREAK"},
  {level = 1, timeout = 3000},
  {wait = 30},
  {snap = "lobby"},
}
