import Iskra.Step
namespace Iskra

-- Exhaust the opcode only. The operand remains a free variable.
set_option maxRecDepth 4096 in
set_option maxHeartbeats 6000000 in
theorem roundTrip (op arg : Byte) :
    (decode op arg).inst.bind encode =
      if category op == .unknown then none
      else some ⟨canonical op, if long (canonical op) then some arg else none⟩ := by
  have h := op.isLt
  have he : BitVec.ofNat 8 op.toNat = op := by simp
  rw [← he]
  clear he
  generalize op.toNat = n at *
  iterate 256
    cases n
    · rfl
    rename_i n
  omega

theorem pageLocal (pc : PC) (n : Nat) :
    next pc n &&& 0x3f00 = pc &&& 0x3f00 ∧
    (next pc n).truncate 8 = pc.truncate 8 + (pcOf n).truncate 8 := by
  unfold next
  simp only [PC]
  generalize pcOf n = b
  bv_decide

theorem addFlags (s : State) (b : Byte) :
    (arithmetic s b false).acc = s.acc + b ∧
    (arithmetic s b false).w1 = ((s.acc.truncate 4).zeroExtend 5 + (b.truncate 4).zeroExtend 5).getLsbD 4 ∧
    (arithmetic s b false).w2 = (s.acc.zeroExtend 9 + b.zeroExtend 9).getLsbD 8 := by
  simp only [arithmetic, lo, Bool.false_eq_true, ↓reduceIte]
  bv_decide

theorem subFlags (s : State) (b : Byte) :
    (arithmetic s b true).acc = s.acc - b ∧
    (arithmetic s b true).w1 = decide (b.truncate 4 ≤ s.acc.truncate 4) ∧
    (arithmetic s b true).w2 = decide (b ≤ s.acc) := by
  simp only [arithmetic, lo, ↓reduceIte]
  bv_decide

theorem untouched (ram : Addr → Byte) (a b : Addr) (v : Byte) (h : b ≠ a) :
    put ram a v b = ram b := by simp [put,h]

theorem indirect (s : State) (j : BitVec 3) :
    resolve s (.a j true) = s.page ++ s.ram (24 + j.zeroExtend 16) := rfl

theorem lanes (x a : Byte) :
    mergeLane x a .low &&& 240 = x &&& 240 ∧
    mergeLane x a .high &&& 15 = x &&& 15 ∧
    selectLane (mergeLane x a .high) .high = lo a ∧
    selectLane (mergeLane x a .low) .low = lo a := by
  simp only [selectLane, mergeLane, lo, Byte]
  bv_decide

theorem matched (s : State) (dest : PC) :
    (pop (push s dest)).pc = next s.pc 2 ∧
    (pop (push s dest)).bank = s.pc.getLsbD 13 ∧
    (pop (push s dest)).sp = s.sp := by
  simp [push,pop,put,next,Slot,PC]
  <;> bv_decide

theorem stackWrap (s : State) (dest : PC) (h : s.sp = 15) :
    (push s dest).sp = 0 := by simp [push,h]

theorem conditional (s : State) (i : Byte) (c : Condition) (h : c ≠ .always) :
    (branch s c i).acc = 0 ∧ (branch s c i).w1 = s.w1 ∧ (branch s c i).w2 = s.w2 ∧
    (branch s c i).pc = if taken s c then withOffset s.pc i else next s.pc 2 := by
  cases c <;> first | contradiction | exact ⟨rfl,rfl,rfl,rfl⟩

theorem decimalDigit (a b : Nat) (ha : a < 10) (hb : b < 10) (sub c : Bool) :
    let r := digit a b sub c
    r.1 < 10 ∧ (if sub then a + 10 * r.2.toNat = b + c.toNat + r.1
                else a + b + c.toNat = r.1 + 10 * r.2.toNat) := by
  cases sub <;> cases c <;> simp [digit, Bool.toNat, Bool.cond_eq_ite] <;> split <;> omega

theorem fieldBounds (off i : Nat) (h : i < 8-off) :
    i < 8 ∧ i + off < 8 := by omega

theorem logicalRefinement (e : Environment) (s : State) (k : BitVec 2) (x : Byte) :
    Permitted e (.literal k x) s (execute .reconstructed e (.literal k x) s) := by
  refine ⟨false, (literal .reconstructed e s k x).w2, ?_⟩
  simp [execute, literal, show (Profile.documented == Profile.documented) = true from rfl, show (Profile.reconstructed == Profile.documented) = false from rfl]
  <;> split <;> simp_all

theorem bankRefinement (e : Environment) (s : State) (h : s.bank = s.pc.getLsbD 13) :
    Permitted e .bank s (execute .reconstructed e .bank s) := by
  exact ⟨false,false,by simp [execute,h]⟩

theorem pageRefinement (e : Environment) (s : State) :
    Permitted e .page s (execute .reconstructed e .page s) := by
  exact ⟨s.w1,s.w2,rfl⟩

def Common (e : Environment) (s : State) : Instruction → Prop
  | .bank => s.bank = s.pc.getLsbD 13
  | .call _ _ => s.live (s.sp+1) = false
  | .memory _ _ src => (resolve s src).toNat < e.capacity
  | .dispatch h => h < 64 ∧ s.acc < 254
  | .poll => (s.polled && !e.request) = false
  | _ => True

theorem refinement (e : Environment) (s : State) (i : Instruction) (h : Common e s i) :
    Permitted e i s (execute .reconstructed e i s) := by
  cases i with
  | literal k x => exact logicalRefinement e s k x
  | bank => exact bankRefinement e s h
  | page => exact pageRefinement e s
  | call a b =>
    refine ⟨false,false,?_⟩
    simp only [Common] at h
    simp only [execute, h, Bool.and_false]
  | memory a l src =>
    refine ⟨false,false,?_⟩
    simp only [Common] at h
    simp [execute,memory,h]
  | poll =>
    refine ⟨false,false,?_⟩
    simp only [Common] at h
    simp only [execute, Bool.and_assoc, h, Bool.and_false]
  | table =>
    refine ⟨s.w1,s.w2,?_⟩
    simp only [execute,indexed]
    split <;> rfl
  | dispatch a =>
    refine ⟨s.w1,s.w2,?_⟩
    simp only [Common] at h
    have low : decide (s.acc ≥ 254) = false := by have := h.2; bv_decide
    simp only [execute, indexed, low, Bool.and_false]
    split <;> first | rfl | split <;> rfl
  | _ => exact ⟨false,false,rfl⟩

private def nested (depth : Nat) : Bool := Id.run do
  let mut s : State := {
    pc := 0, acc := 0, w1 := false, w2 := false, bank := false, page := 0, ea := 0,
    ram := fun _ => 0, sp := 0, stack := fun _ => 0, live := fun _ => false,
    input := 0, output := 0, device := 0 }
  for j in [:depth] do
    s := push s (pcOf (256*(j+1)))
  for j in [:min depth 16] do
    if !s.live s.sp then return false
    s := pop s
    if s.pc != pcOf (256*(depth-j-1)+2) then return false
  return !s.live s.sp

#guard [1,2,15,16,17].all nested
end Iskra

namespace Iskra

theorem aliasTarget (op : Byte) (h : category op = .alias) :
    category (canonical op) = .listed ∧ canonical op ≠ op := by
  have check : ∀ i : Fin 256, category (byte i.val) = .alias →
      category (canonical (byte i.val)) = .listed ∧ canonical (byte i.val) ≠ byte i.val := by
    decide +kernel
  have atOp := check op.toFin
  simp [byte] at atOp
  exact atOp h

theorem otherSlot (s : State) (target : PC) (i : Slot) (h : i ≠ s.sp+1) :
    (push s target).stack i = s.stack i ∧ (push s target).live i = s.live i := by
  simp only [push, put, if_neg h, and_self]

theorem packedValid (a b : Byte) (sub c : Bool) :
    validBCD (pair a b sub c).1 = true := by
  let d := digit (lo a).toNat (lo b).toNat sub c
  generalize he : (pair a b sub c).1 = v
  have bound (x y : Nat) (k : Bool) : (digit x y sub k).1 < 10 := Nat.mod_lt _ (by decide)
  have hlo := bound (lo a).toNat (lo b).toNat c
  have hhi := bound (a >>> 4).toNat (b >>> 4).toNat d.2
  change byte (d.1 + 16 * (digit (a >>> 4).toNat (b >>> 4).toNat sub d.2).1) = v at he
  change d.1 < 10 at hlo
  generalize (digit (a >>> 4).toNat (b >>> 4).toNat sub d.2).1 = hi at *
  generalize d.1 = low at *
  subst v
  have valid : ∀ x y : Fin 10, validBCD (byte (x.val + 16*y.val)) = true := by decide +kernel
  exact valid ⟨low,hlo⟩ ⟨hi,hhi⟩

end Iskra
