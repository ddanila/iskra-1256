import Iskra.State
namespace Iskra

def lo (a : Byte) := a &&& 15

def arithmetic (s : State) (b : Byte) (sub : Bool) : State :=
  let a := s.acc
  if sub then
    {s with acc := a - b, w1 := lo a >= lo b, w2 := a >= b}
  else
    {s with acc := a + b, w1 := lo a + lo b >= 16, w2 := a + b < a}

def literal (p : Profile) (env : Environment) (s : State) (k : BitVec 2) (b : Byte) : State :=
  if k == 3 then arithmetic s b false else
  let a := s.acc
  let v := if k == 0 then a ^^^ b else if k == 1 then a &&& b else a ||| b
  let carry := if k == 0 then decide (a + b < a) else
               k == 1 && decide (a + (a &&& ~~~b) < a)
  {s with acc := v, w1 := v == 0, w2 := if p == .documented then env.free2 else carry}
end Iskra
