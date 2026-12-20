import Std
namespace Iskra
abbrev Byte := BitVec 8
abbrev PC := BitVec 14
abbrev Addr := BitVec 16
abbrev Slot := BitVec 4

inductive Profile where
  | documented | reconstructed | experimental
  deriving BEq, Repr
inductive Alu where
  | sub | add | store
  deriving BEq, Repr
inductive Lane where
  | full | low | high
  deriving BEq, Repr
inductive Source where
  | direct (cell : Byte) | b (i : Slot) | a (i : BitVec 3) (indirect : Bool)
  deriving BEq, Repr
inductive Condition where
  | nw1 | w1 | w2 | always
  deriving BEq, Repr
inductive Instruction where
  | call (page : BitVec 5) (offset : Byte)
  | literal (kind : BitVec 2) (value : Byte)
  | memory (op : Alu) (lane : Lane) (src : Source)
  | small (sub write : Bool) (field : BitVec 2)
  | branch (cond : Condition) (offset : Byte)
  | table | exchange | poll | io | dispatch (page : Byte) | bank
  | decimal (sub : Bool) | ret | page
  deriving BEq, Repr

inductive Class where
  | listed | alias | unknown
  deriving BEq, Repr, DecidableEq
structure Decoded where
  raw : Byte
  category : Class
  inst : Option Instruction
  deriving Repr
structure Encoding where
  op : Byte
  arg : Option Byte := none
  deriving BEq, Repr

def byte (n : Nat) := BitVec.ofNat 8 n
def addr (n : Nat) := BitVec.ofNat 16 n
def pcOf (n : Nat) := BitVec.ofNat 14 n
end Iskra
