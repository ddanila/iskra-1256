import Iskra.Control
import Iskra.Memory
import Iskra.Decimal
import Iskra.IO
import Iskra.Encode
namespace Iskra

def execute (p : Profile) (e : Environment) (i : Instruction) (s : State) : Result :=
  let t := {s with pc := next s.pc 1}
  match i with
  | .call h l =>
    if p == .documented && s.live (s.sp + 1) then {state := s, status := .unsupported}
    else {state := push s (BitVec.ofBool s.bank ++ h ++ l)}
  | .literal k b => {state := literal p e {s with pc := next s.pc 2} k b}
  | .memory op lane src => memory p e s op lane src
  | .small sub write k => {state := small t sub write k}
  | .branch c off => {state := branch s c off}
  | .table => indexed p e s none
  | .dispatch h => indexed p e s (some h)
  | .bank => {state := {t with bank := if p == .documented then !s.bank else !s.pc.getLsbD 13}}
  | .decimal sub => decimal s sub
  | .ret => if s.live s.sp then {state := pop s} else {state := s, status := .empty}
  | .page => {state := freeFlags p e {t with page := s.acc, acc := 0}}
  | .exchange => {state := {t with acc := s.input, input := 0, output := s.acc}}
  | .poll =>
    if p != .documented && s.polled && !e.request then {state := s, status := .waiting}
    else {state := {t with acc := 0, w1 := true, w2 := e.request, polled := !e.request}}
  | .io => command e s

def runOp (p : Profile) (e : Environment) (s : State) (op arg : Byte) : Result :=
  match (decode op arg).inst with
  | some i => execute p e i s
  | none => {state := s, status := .unsupported}

def step (p : Profile) (e : Environment) (s : State) : Result :=
  let pc := s.pc
  let arg := next pc 1
  match e.rom pc with
  | none => {state := s, status := .hole, reads := [pc]}
  | some op =>
    if category op == .unknown || (category op == .alias && p != .experimental) then
      {state := s, status := .unsupported, reads := [pc]}
    else if long (canonical op) then
      match e.rom arg with
      | none => {state := s, status := .hole, reads := [pc,arg]}
      | some x =>
        let r := runOp p e s op x
        {r with reads := pc :: arg :: r.reads}
    else
      let r := runOp p e s op 0
      {r with reads := pc :: r.reads}

def Permitted (e : Environment) (i : Instruction) (s : State) (r : Result) : Prop :=
  ∃ x y, execute .documented {e with free1 := x, free2 := y} i s = r
end Iskra
