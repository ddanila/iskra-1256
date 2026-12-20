import Iskra.State
namespace Iskra

def taken (s : State) : Condition → Bool
  | .always => true
  | .nw1 => !s.w1
  | .w1 => s.w1
  | .w2 => s.w2

def branch (s : State) (c : Condition) (i : Byte) : State :=
  {s with pc := if taken s c then withOffset s.pc i else next s.pc 2,
          acc := if c == .always then s.acc else 0}

def push (s : State) (target : PC) : State :=
  let sp := s.sp + 1
  {s with sp, pc := target, stack := put s.stack sp (next s.pc 2), live := put s.live sp true}

def pop (s : State) : State :=
  let pc := s.stack s.sp
  {s with pc, sp := s.sp - 1, live := put s.live s.sp false, bank := pc.getLsbD 13}

def indexed (p : Profile) (env : Environment) (s : State) (dest : Option Byte) : Result :=
  let slot := if dest.isSome then next s.pc (2 + s.acc.toNat) else withOffset s.pc s.acc
  match env.rom slot with
  | none => {state := s, status := .hole, reads := [slot]}
  | some v =>
    match dest with
    | none => {state := freeFlags p env {s with pc := next s.pc 1, acc := v}, reads := [slot]}
    | some page =>
      if page >= 64 then {state := s, status := .invalidPage, reads := [slot]}
      else if p == .documented && s.acc >= 254 then
        {state := s, status := .unsupported, reads := [slot]}
      else
        let pc := (page.truncate 6) ++ v
        {state := freeFlags p env {s with pc, acc := 0, bank := page.getLsbD 5}, reads := [slot]}
end Iskra
