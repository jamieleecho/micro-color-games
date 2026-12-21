local function dump(ctx, tag)
  local m = ctx.mem(); local cpu = manager.machine.devices[":maincpu"]
  local sp = cpu.state["S"].value
  local st = ""
  for a = sp, sp + 30 do st = st .. string.format("%02x", m:read_u8(a)) end
  print(tag, string.format("PC=%x S=%x", cpu.state["PC"].value, sp), st)
end
return {
  {level = 1, tap = true, timeout = 3000},
  {wait = 30},
  {press = "5", hold = 12},
  {wait = 1500}, {call = function(ctx) dump(ctx, "a") return false end},
  {wait = 3}, {call = function(ctx) dump(ctx, "b") return false end},
}
