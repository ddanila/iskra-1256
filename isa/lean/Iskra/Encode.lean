import Iskra.Decode
namespace Iskra

-- Invalid combinations such as an indirect nibble subtract have no encoding.
def encode : Instruction → Option Encoding
  | .call h l => some ⟨h.zeroExtend 8, some l⟩
  | .literal k x => some ⟨32 + k.zeroExtend 8, some x⟩
  | .memory a lane src =>
    let base : Byte := match a with | .sub => 64 | .add => 128 | .store => 192
    match src with
    | .direct x => if lane != .full || a == .sub then none else
        some ⟨if a == .add then 36 else 37, some x⟩
    | .b idx => if lane != .full then none else some ⟨base + idx.zeroExtend 8, none⟩
    | .a idx ind =>
      let family : Byte := match lane with | .full => 48 | .low => 16 | .high => 32
      if ind && lane != .full && a == .sub then none else
        some ⟨base + family + (if ind then 8 else 0) + idx.zeroExtend 8, none⟩
  | .small sub write k =>
    some ⟨(if write then 88 else 104) + (if sub then 0 else 4) + k.zeroExtend 8, none⟩
  | .branch c i => some ⟨44 + byte c.ctorIdx, some i⟩
  | .dispatch i => some ⟨48, some i⟩
  | .table => some ⟨38, none⟩
  | .exchange => some ⟨39, none⟩
  | .poll => some ⟨40, none⟩
  | .io => some ⟨41, none⟩
  | .bank => some ⟨49, none⟩
  | .decimal sub => some ⟨if sub then 54 else 53, none⟩
  | .ret => some ⟨59, none⟩
  | .page => some ⟨63, none⟩
end Iskra
