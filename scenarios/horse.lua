-- Bets on horse 1 every race, raising the stake, and watches four races.
local function horse_state(ctx) return ctx.u8(21) end
local function bank(ctx)
  local function bcd(b) return (b >> 4) * 10 + (b & 15) end
  return bcd(ctx.u8(13)) * 100 + bcd(ctx.u8(14))
end
local races = 0
local function race()
  return {call = function(ctx, age)
    if age == 1 then print(string.format("race %d: bank $%d odds %d %d %d %d %d", races, bank(ctx),
      ctx.u8(16), ctx.u8(17), ctx.u8(18), ctx.u8(19), ctx.u8(20))) end
    if age == 200 then manager.machine.video:snapshot() end
    if horse_state(ctx) == 3 then
      races = races + 1
      print(string.format("RESULT winner %d, bank now $%d", ctx.u8(23) + 1, bank(ctx)))
      return false
    end
    return age < 3000
  end}
end
return {
  {level = 1, tap = true, timeout = 3000},
  {wait = 30},
  {press = "5", hold = 12},
  {level = 6, timeout = 3000},
  {wait = 30},
  {snap = "bet"},
  {press = "2", hold = 8}, {wait = 10},
  {press = "UP", hold = 8}, {wait = 10}, {press = "UP", hold = 8}, {wait = 10},
  {snap = "bet2"},
  {press = "SPACE"},
  {wait = 60}, {snap = "bugle"},
  race(), {wait = 20}, {snap = "result"}, {wait = 15}, {snap = "result2"},
  {press = "SPACE"}, {wait = 30}, {press = "SPACE"}, race(), {wait = 30},
  {press = "SPACE"}, {wait = 30}, {press = "SPACE"}, race(), {wait = 30},
  {press = "SPACE"}, {wait = 30}, {press = "SPACE"}, race(), {wait = 30},
  {snap = "last"},
  {press = "BREAK"},
  {level = 1, timeout = 3000},
  {wait = 30},
  {snap = "lobby"},
}
