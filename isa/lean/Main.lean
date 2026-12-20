import Iskra
open Iskra

-- Test adapter only. No opcode decoding or arithmetic is shared with the host.
def runRecord (input : ByteArray) (i : Nat) (out : ByteArray) : ByteArray := Id.run do
  let get := fun j => (input[i+j]!).toNat
  let b := fun j => byte (get j)
  let bit := fun j => get j != 0
  let pc := pcOf (get 3 + 256 * get 4)
  let sp := BitVec.ofNat 4 (get 11)
  let mask := get 12 + 256 * get 13
  let ram := fun (a : Addr) => if a.toNat < 24 then b (21 + a.toNat) else b 20
  let s : State := {
    pc, acc := b 2, w1 := bit 5, w2 := bit 6, bank := bit 7, page := b 8,
    ea := addr (get 9 + 256 * get 10), sp, live := fun j => mask.testBit j.toNat,
    stack := fun _ => 0x1234, ram, input := b 14, output := b 15,
    device := 0, polled := bit 19 }
  let rom := fun a => if a == pc then (if (get 18).testBit 0 then some (b 0) else none)
                      else if a == next pc 1 then (if (get 18).testBit 1 then some (b 1) else none)
                      else if (get 18).testBit 2 then some (b 17) else none
  let reply : Reply := match get 45 with
    | 1 => .answer 0 none
    | 2 => .answer 3 (some 0x67)
    | 3 => .pending
    | _ => .timeout
  let env : Environment := {rom, request := bit 16, reply := fun _ _ _ => reply, capacity := get 46 * 1024}
  let profile : Profile := match get 47 with
    | 0 => .documented
    | 1 => .reconstructed
    | _ => .experimental
  let r := step profile env s
  let t := r.state
  let mut live := 0
  for j in [:16] do
    if t.live (BitVec.ofNat 4 j) then live := live + 2^j
  let top := (t.stack t.sp).toNat
  let mut xs := out
  for v in [r.status.ctorIdx, t.pc.toNat, t.pc.toNat / 256, t.acc.toNat, t.w1.toNat,
            t.w2.toNat, t.bank.toNat, t.page.toNat, t.ea.toNat, t.ea.toNat / 256,
            t.sp.toNat, live, live / 256, top, top / 256, t.input.toNat, t.output.toNat,
            t.device.toNat, t.polled.toNat, (t.ram t.ea).toNat] do
    xs := xs.push v.toUInt8
  for j in [:8] do xs := xs.push (t.ram (addr j)).toNat.toUInt8
  xs := xs.push r.reads.length.toUInt8
  for j in [:3] do
    let a := (r.reads[j]?.getD 0).toNat
    xs := (xs.push a.toUInt8).push (a / 256).toUInt8
  let d := decode (b 0) (b 1)
  let enc := d.inst.bind encode
  let code := enc.getD ⟨0, none⟩
  xs := xs.push d.category.ctorIdx.toUInt8
  xs := xs.push code.op.toNat.toUInt8
  xs := xs.push (code.arg.getD 0).toNat.toUInt8
  return xs.push (if enc.isNone then 0 else if code.arg.isSome then 2 else 1)

def main (args : List String) : IO Unit := do
  let [source, dest] := args | throw (IO.userError "isa-batch INPUT OUTPUT")
  let input ← IO.FS.readBinFile source
  if input.size % 48 != 0 then throw (IO.userError "incomplete record")
  let mut out := ByteArray.empty
  for i in [:input.size:48] do out := runRecord input i out
  IO.FS.writeBinFile dest out
