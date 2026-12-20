import Iskra.State
namespace Iskra

def command (env : Environment) (s : State) : Result :=
  let device := if s.acc == 0 then s.output else s.device
  let t := {s with device, pc := next s.pc 1, polled := s.polled && s.acc != 13, w2 := false}
  match env.reply device s.acc s.output with
  | .pending => {state := s, status := .waiting}
  | .timeout => {state := {t with w1 := false, acc := 0}}
  | .answer status data =>
    {state := {t with w1 := true, acc := status.zeroExtend 8, input := data.getD s.input}}
end Iskra
