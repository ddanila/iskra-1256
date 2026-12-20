import Iskra.Types
namespace Iskra

structure State where
  pc : PC
  acc : Byte
  w1 : Bool
  w2 : Bool
  bank : Bool
  page : Byte
  ea : Addr
  ram : Addr → Byte
  sp : Slot
  stack : Slot → PC
  live : Slot → Bool
  input : Byte
  output : Byte
  device : Byte
  polled : Bool := false

inductive Reply where
  | pending | timeout | answer (status : BitVec 4) (data : Option Byte)

structure Environment where
  rom : PC → Option Byte
  capacity : Nat := 4096
  request : Bool := false
  reply : Byte → Byte → Byte → Reply := fun _ _ _ => .timeout
  -- Choices for effects left open by the printed contract.
  free1 : Bool := false
  free2 : Bool := false

inductive Status where
  | retired | waiting | hole | unsupported | empty | invalidPage | invalidDigit | absent
  deriving BEq, Repr
structure Result where
  state : State
  status : Status := .retired
  reads : List PC := []

def next (pc : PC) (n : Nat) : PC :=
  (pc &&& 0x3f00) ||| ((pc + pcOf n) &&& 255)

def withOffset (pc : PC) (x : Byte) : PC := (pc &&& 0x3f00) ||| x.zeroExtend 14

def enter (s : State) (warm : Bool) : State :=
  {s with pc := if warm then 256 else 0, acc := 0, sp := 0, bank := false, live := fun _ => false}

def put {α β} [DecidableEq α] (f : α → β) (i : α) (v : β) : α → β :=
  fun j => if j = i then v else f j

def freeFlags (p : Profile) (env : Environment) (s : State) : State :=
  if p == .documented then {s with w1 := env.free1, w2 := env.free2} else s
end Iskra
