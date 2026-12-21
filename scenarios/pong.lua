-- Plays Pong against the computer: the driver works the left paddle by
-- reading the ball's state out of memory and chasing it, imperfectly.
local COT_PTR = 0x2089
local BALL_GROUP = 4

local function ball(ctx)
  local m = ctx.mem()
  local cot = m:read_u16(COT_PTR)
  for i = 0, 40 do
    local cob = cot + i * 16
    if m:read_u8(cob) == BALL_GROUP then return cob, m:read_u16(cob + 8) end
  end
end

local function s16(v) if v >= 0x8000 then return v - 0x10000 end return v end

local lazy = false
-- Past its frame budget the driver gives up, so a game played too well still
-- reaches game over (and the checker sees it) rather than timing out; at twice
-- the budget it stops waiting.
local function play(frames, skill)
  return {call = function(ctx, age)
    local m = ctx.mem()
    local cob, st = ball(ctx)
    if st then
      local y = s16(m:read_u16(st + 12)) // 16
      local ly = s16(m:read_u16(st + 18)) // 16
      local vx = s16(m:read_u16(st + 14))
      local target = y + 3
      if vx > 0 then target = 112 end
      -- a sloppy player: reacts only every few frames
      local c = ly + 14
      local up, dn = false, false
      -- now and then the driver loses concentration for a second
      if age % 90 == 0 then lazy = math.random(100) <= skill end
      if not lazy then
        if c < target - 6 then dn = true elseif c > target + 6 then up = true end
      end
      if age >= frames then up, dn = c < y + 3, c >= y + 3 end -- dodge the ball
      ctx.key("W", up)
      ctx.key("Z", dn)
      if age % 300 == 0 then
        print(string.format("f=%d state=%d L=%02x R=%02x rally=%d ball=%d,%d vx=%d", ctx.frames(),
          ctx.u8(20), ctx.u8(17), ctx.u8(19), ctx.u8(21), s16(m:read_u16(st + 10)) // 16, y, vx))
      end
      if age % 240 == 120 then manager.machine.video:snapshot() end
    end
    if ctx.u8(20) == 4 then
      print(string.format("RESULT game over L=%02x R=%02x", ctx.u8(17), ctx.u8(19)))
      ctx.key("W", false) ctx.key("Z", false) return false
    end
    return age < 2 * frames
  end}
end

return {
  {level = 1, tap = true, timeout = 3000},
  {wait = 30},
  {press = "ENTER"},
  {level = 2, timeout = 3000},
  {wait = 30},
  {snap = "choose"},
  {press = "1"},
  {wait = 40},
  {snap = "serve"},
  play(30000, 30),
  {snap = "end"},
  {wait = 60},
  {snap = "end2"},
  {press = "SPACE"},
  {wait = 60},
  {snap = "again"},
  {press = "BREAK"},
  {level = 1, timeout = 3000},
  {wait = 30},
  {snap = "back-in-lobby"},
}
