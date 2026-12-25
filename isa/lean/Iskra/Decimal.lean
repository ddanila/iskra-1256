import Iskra.Arithmetic
namespace Iskra

def validBCD (v : Byte) := decide (lo v < 10 ∧ v >>> 4 < 10)

-- Incoming and outgoing bits denote a positive borrow on subtraction.
def digit (a b : Nat) (sub c : Bool) : Nat × Bool :=
  let x := if sub then a + 10 - (b + c.toNat) else a + b + c.toNat
  (x % 10, if sub then decide (x < 10) else decide (10 ≤ x))

def pair (a b : Byte) (sub c : Bool) : Byte × Bool × Bool :=
  let l := digit (lo a).toNat (lo b).toNat sub c
  let h := digit (a >>> 4).toNat (b >>> 4).toNat sub l.2
  (byte (l.1 + 16 * h.1), l.2, h.2)

def decimal (s : State) (sub : Bool) : Result := Id.run do
  let off := s.acc.toNat % 8
  let first := s.acc.getLsbD 3
  let base := if first then 8 else 16
  let mut ram := s.ram
  let mut carry := s.acc.getLsbD 7
  let mut w := false
  for i in [:8-off] do
    let a := s.ram (addr i)
    let b := s.ram (addr (base + off + i))
    if !(validBCD a && validBCD b) then return {state := s, status := .invalidDigit}
    let v := pair a b sub carry
    ram := put ram (addr i) v.1
    w := v.2.1 != sub
    carry := v.2.2
  let w2 := if sub && !first then w else carry != sub
  -- The address counter ends on source byte seven and the last destination.
  let ea := addr ((if first then 240 else 112) + (7 - off))
  return {state := {s with pc := next s.pc 1, acc := 0, ram, w1 := w, w2, ea}}
end Iskra
