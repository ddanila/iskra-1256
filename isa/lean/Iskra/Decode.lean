import Iskra.Types
namespace Iskra

def category (b : Byte) : Class :=
  match b.toNat with
  | 0x33 | 0x37 | 0x38 | 0x39 | 0x3d | 0x3e => .alias
  | 0x2a | 0x2b | 0x32 | 0x34 | 0x3a | 0x3c => .unknown
  | _ => .listed

def canonical (op : Byte) : Byte :=
  if category op == .alias then op ^^^ 8 else op

def long (op : Byte) : Bool := op < 0x26 || (op >= 0x2c && op <= 0x30)

def parse (op arg : Byte) : Option Instruction :=
  if op < 32 then some (.call (op.truncate 5) arg)
  else if op < 36 then some (.literal (op.truncate 2) arg)
  else if op >= 64 then
    let group := op.toNat / 16 % 4
    let action : Alu := if op < 128 then .sub else if op < 192 then .add else .store
    let lane : Lane := if group == 1 then .low else if group == 2 then .high else .full
    if group == 0 then some (.memory action .full (.b (op.truncate 4)))
    else if action == .sub && lane != .full && op.getLsbD 3 then
      some (.small (!op.getLsbD 2) (group == 1) (op.truncate 2))
    else some (.memory action lane (.a (op.truncate 3) (op.getLsbD 3)))
  else match op.toNat with
    | 36 => some (.memory .add .full (.direct arg))
    | 37 => some (.memory .store .full (.direct arg))
    | 38 => some .table
    | 39 => some .exchange
    | 40 => some .poll
    | 41 => some .io
    | 44 => some (.branch .nw1 arg)
    | 45 => some (.branch .w1 arg)
    | 46 => some (.branch .w2 arg)
    | 47 => some (.branch .always arg)
    | 48 => some (.dispatch arg)
    | 49 => some .bank
    | 53 => some (.decimal false)
    | 54 => some (.decimal true)
    | 59 => some .ret
    | 63 => some .page
    | _ => none

def decode (op arg : Byte) : Decoded := ⟨op, category op, parse (canonical op) arg⟩
end Iskra
