import Iskra.State
namespace Iskra

def resolve (s : State) : Source → Addr
  | .direct x => x.zeroExtend 16
  | .b i => 32 + i.zeroExtend 16
  | .a i ind =>
    let cell : Addr := 24 + i.zeroExtend 16
    if ind then s.page ++ s.ram cell else cell

def selectLane (x : Byte) : Lane → Byte
  | .full => x
  | .low => x &&& 15
  | .high => x >>> 4

def mergeLane (x a : Byte) : Lane → Byte
  | .full => a
  | .low => (x &&& 240) ||| (a &&& 15)
  | .high => (x &&& 15) ||| (a <<< 4)
end Iskra
