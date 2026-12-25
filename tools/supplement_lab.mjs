import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
const { instance } = await WebAssembly.instantiate(readFileSync("build/adoption/lab.wasm"));
const lab = instance.exports;
lab._initialize();
for (const port of [0,36,37,38,39]) {
  for (const wide of [0,1]) {
    for (let channel=1;channel<=32;channel++) {
      for (let n=-500;n<=500;n++) {
        const word=lab.convert(channel,port,n*(wide?10:1),wide);
        assert.equal(word, Math.abs(n) | (n<0?32768:0));
        assert.equal(lab.micros(),(port?100:0)+(wide?50:100));
      }
    }
  }
}
for (const tracks of [1,2,3]) {
  assert.equal(lab.reverse(tracks,0),tracks);
  assert.equal(lab.reverse(tracks,1),0);
}
console.log("PASS isolated converter and tape browser benches");
