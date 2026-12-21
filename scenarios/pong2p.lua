-- Two players: the right paddle answers P and /, the left W and Z.
local function s16(v) if v >= 0x8000 then return v - 0x10000 end return v end
local function paddles(ctx)
  local m = ctx.mem()
  local cot = m:read_u16(0x2089)
  for i = 0, 40 do
    local cob = cot + i * 16
    if m:read_u8(cob) == 4 then
      local st = m:read_u16(cob + 8)
      return s16(m:read_u16(st + 18)) // 16, s16(m:read_u16(st + 20)) // 16
    end
  end
end
local function report(tag)
  return {call = function(ctx) local l, r = paddles(ctx)
    print(string.format("%s: left=%d right=%d players=%d", tag, l, r, ctx.u8(21) or -1)) return false end}
end
return {
  {level = 1, tap = true, timeout = 3000},
  {wait = 30},
  {press = "1", hold = 12},       -- "1" picks Pong from the selection screen
  {level = 2, timeout = 3000},
  {wait = 30},
  {press = "2"},
  {wait = 70},
  report("start"),
  {press = "P", hold = 30},
  report("after P"),
  {press = "/", hold = 60},
  report("after /"),
  {press = "W", hold = 30},
  report("after W"),
  {press = "Z", hold = 60},
  report("after Z"),
  {snap = "2p"},
  {press = "BREAK"},
  {level = 1, timeout = 3000},
}
