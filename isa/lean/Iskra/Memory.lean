import Iskra.Arithmetic
import Iskra.Addressing
namespace Iskra

def memory (p : Profile) (env : Environment) (s : State) (op : Alu) (l : Lane) (src : Source) : Result :=
  let ea := resolve s src
  let available := ea.toNat < env.capacity
  if !decide available && p == .documented then {state := s, status := .absent} else
  let x := if available then s.ram ea else 0
  let t := {s with ea, pc := next s.pc (match src with | .direct _ => 2 | _ => 1)}
  if op == .store then
    let ram := if available then put s.ram ea (mergeLane x s.acc l) else s.ram
    {state := {t with ram, acc := 0}}
  else {state := arithmetic t (selectLane x l) (op == .sub)}

def small (s : State) (sub write : Bool) (k : BitVec 2) : State :=
  let t := arithmetic s (k.zeroExtend 8 + 1) sub
  let ea := s.ea &&& 255
  if write then {t with ram := put s.ram ea t.acc, acc := 0, ea} else t
end Iskra
