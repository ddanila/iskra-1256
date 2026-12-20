import { skipAlgorithms, checkSkip } from "./skip-algorithms.mjs";
import { boundAlgorithms, checkBounds } from "./bound-algorithms.mjs";
import { checkScience, scientificPairs, standardScience, trainerScience } from "./scientific-algorithms.mjs";
import { standardOrder, trainerOrder, checkOrder } from "./order-algorithms.mjs";
import { standardPower, trainerPower, checkPower } from "./power-algorithms.mjs";
import { standardPrinter, trainerPrinter, checkDevice } from "./printer-algorithms.mjs";
import { standardKeys, trainerKeys, checkKeys } from "./keyboard-algorithms.mjs";
import { blockAlgorithms, checkBlock } from "./block-algorithms.mjs";
import { waitAlgorithms, checkWait } from "./wait-algorithms.mjs";
import { formatAlgorithms, checkFormat } from "./format-algorithms.mjs";
import { standardQuotient, trainerQuotient, checkQuotient } from "./quotient-algorithms.mjs";
import { fractionAlgorithms, checkFraction } from "./fraction-algorithms.mjs";
import { operandAlgorithms, checkOperand } from "./operand-algorithms.mjs";
import { selectionAlgorithms, checkSelection } from "./selection-algorithms.mjs";
import { grammarAlgorithms, checkGrammar } from "./grammar-algorithms.mjs";
import { conflictAlgorithms, checkConflict } from "./conflict-algorithms.mjs";
import { parameterAlgorithms, checkParameter } from "./parameter-algorithms.mjs";
import { listAlgorithms, checkList } from "./list-algorithms.mjs";
import { returnAlgorithms, checkReturn } from "./return-algorithms.mjs";
import { linkAlgorithms, checkLink } from "./link-algorithms.mjs";
import { positionAlgorithms, checkPosition } from "./position-algorithms.mjs";
import { debugAlgorithms, checkDebug } from "./debug-algorithms.mjs";
import { callAlgorithms, checkCall } from "./call-algorithms.mjs";
import { declarationAlgorithms, checkDeclaration } from "./declaration-algorithms.mjs";
import { p7Capacity, trainerCapacity, checkCapacity } from "./capacity-algorithms.mjs";
import { transferAlgorithms, checkTransfer } from "./transfer-algorithms.mjs";
import { editorAlgorithms, checkEditor } from "./editor-algorithms.mjs";
import { hex } from "./reader.mjs";
import {
  trainerAlgorithms,
  p7DigitAlgorithms,
  checkArgumentOrDigits,
} from "./trainer-algorithms.mjs";

// A comparison links algorithmic roles, not interchangeable entry points.
// Each address is the place to inspect or to break in its own image.
const pairs = [
  ...scientificPairs,
  [
    0x1163,
    0x033c,
    "Reverse a strict comparison",
    "Both swap the two headers and eight pairs. П7 takes this path for И00 < И02 in the vector product. The trainer starts with the right operand in the first group, so uses it for > and ≤.",
  ],
  [
    0x1165,
    0x033e,
    "Compare signs, scales and digit pairs",
    "Success means the group at zero is greater than the group at eight. П7 returns zero in ACC. The trainer writes zero to B4 before dispatch. With A3.low = 4 it returns through $07F1.",
  ],
  [
    0x1196,
    0x0370,
    "Test packed equality",
    "Both overwrite the lowest pair of each group with its header. They stop at the first mismatch or the low-digit carry in A1. Compare manual-errors in П7 with order-eq-same in the trainer.",
  ],
  [
    0x1602,
    0x0302,
    "Round before multiplying",
    "Both round the first group before the product. For 3 to the twelfth power П7 retains ten digits of the logarithm here. The trainer keeps eight with RUN and fourteen with D-RUN.",
  ],
  [
    0x17a4,
    0x0700,
    "Discard pairs at B1",
    "Both add eleven to the high digit of the first discarded pair. Five or more increments the next pair. The two ROMs use different instructions to put eleven in the empty accumulator.",
  ],
  [
    0x17ab,
    0x0707,
    "Propagate a decimal carry",
    "Adding $67 tests for both a units carry and a pair of nines. In П7 the final rounding for 3^12 crosses the pair $99 and changes $40 to $41. Compare the trainer runs at both precisions.",
  ],
  [
    0x3288,
    0x1562,
    "Decode the cassette reply",
    "П7 takes IN before dispatching on A0.low. The trainer checks readiness and polls with command four. Status two leaves the data in IN until $158F. Compare the busy loops at $32A6 and $155B.",
  ],
  [
    0x32b2,
    0x155b,
    "Distinguish a missing interface from a busy drive",
    "П7 preserves W1 from command four and branches on a missing reply. The trainer masks the result instead. Zero selects $156A, one sends it back through $155B and changes B0.",
  ],
  [
    0x44b,
    0x0f49,
    "Turn a contact into a program byte",
    "П7 strips bit seven and packs the shifted characters after the shared controls. The trainer keeps that bit in the ROM index and tests the resulting byte for a command.",
  ],
  [
    0x2df,
    0x0e6c,
    "Read a key from ROM",
    "П7 stores the answer in A5. The trainer returns it in ACC and overwrites BF at $0F4C. Compare S17 in both registers.",
  ],
  [
    0x1308,
    0x000f,
    "Form the two shifted operands",
    "Both start on the high digit of $08 and stop when A0 reaches $10. Multiplication and division exchange the two output addresses. The first low digit is never copied.",
  ],
  [
    0x1b06,
    0x06ef,
    "Exchange digit groups",
    "Swap eight pairs in place. Enter six bytes earlier in either ROM to exchange the two headers first. П7 saves B2 inline. П10 calls a helper.",
  ],
  [
    0x11ac,
    0x0c1f,
    "Select an output device",
    "Both issue command zero with the device number in OUT. П7 requires a reply of two and separates errors 43 and 44. The trainer checks W1 before letting the status poll distinguish busy and fault.",
  ],
  [
    0x312c,
    0x0c26,
    "Poll before a transfer",
    "Status one polls again. Two lets П7 fetch another character and lets the trainer send the pending byte. Zero reaches error 44 in П7 and 0142 in the trainer.",
  ],
  [
    0x3100,
    0x1fc6,
    "Choose a printer command",
    "П7 frames the buffer with commands eight and ten. П10 enters once per byte and chooses a bias for command nine from the device replies. Compare print-busy and paper-list-first.",
  ],
  [
    0x1e6b,
    0x0c2b,
    "Send a console character",
    "П7 sends command nine even for a redirected prompt and tests the reply. The trainer maps codes above $5F, sends nine plus B4 and saves the reply without testing it.",
  ],
  [
    0x1321,
    0x00af,
    "Pack two decimal digits",
    "Both split A2 & $7F into tens and units. П7 uses this for program fields. In the trainer compare LN at $04D6 with wide-156 at $1476, where the tens digit becomes punctuation.",
  ],
  [
    0x1709,
    0x07aa,
    "Unpack two decimal digits",
    "All nine bytes match. Both subtract the tens digit six times. П7 has several callers. The trainer calls from $0489 after the scale check.",
  ],
  [
    0x1100,
    0x073e,
    "Shift the quotient one place",
    "Both save A0 in B3 and decrement B2. The shift drops the high digit at $07 and fills the low digit at $00 with zero.",
  ],
  [
    0x16cc,
    0x0670,
    "Test for exponent underflow",
    "Both double the nonzero masked exponent. With $40, П7 calls the group clear directly. The trainer dispatches to $09D7 and tests the mode after the clear.",
  ],
  [
    0x02ba,
    0x0c0e,
    "Keyboard command",
    "Device 1 exchanges status and character bytes. A poll can wait without retiring. Inspect the first contact in the recording before interpreting the reply.",
  ],
  [
    0x2a20,
    0x1647,
    "Choose a grammar page",
    "П7 biases the page code by −14 and indexes with A0. The trainer uses a zero-based page and offset in pointer 1. Both jump to a page-local TABLE reader.",
  ],
  [
    0x2b1d,
    0x2564,
    "Decode a grammar action",
    "П7 reserves payloads 0 and 1 before the action table. The trainer checks the descriptor family before fetching an argument or testing workspace depth.",
  ],
  [
    0x2c26,
    0x21eb,
    "Append translated input",
    "П7 checks BD:A7 before writing and allows equality with BB:A2. The trainer writes first through pointer nine, then reports RECALL if the increment reaches pointer two.",
  ],
  [
    0x1590,
    0x0854,
    "Choose the arithmetic operation",
    "П7 assigns separate slots to addition and subtraction. Both trainer languages reach the same sign handler for these examples. The slot number is local to each table.",
  ],
  [
    0x167b,
    0x03ce,
    "Add aligned packed digits",
    "For 9+3, ACC = $08 selects all eight pairs from group $08. The top digits 9 and 3 produce 2 and a carry. Both routines insert 1 and increment B2, yielding 12.",
  ],
  [
    0x169c,
    0x0640,
    "Normalize the magnitude",
    "Both scans start at the most significant pair. Only a zero pair makes 0 minus the pair succeed without a borrow. A zero high digit needs a one-place shift.",
  ],
  [
    0x178c,
    0x3e67,
    "Assign the result",
    "П7 writes the header first and then ascending pairs. The trainer copies descending pairs and appends the header. For 9+3 the increasing RAM bytes are 01 00 00 00 12 and 12 00 00 01.",
  ],
  [
    0x1791,
    0x3e55,
    "Write a byte and advance",
    "П7 selects page A2 and writes through A1. The trainer selects page A1 and writes through A2. Both propagate a low-byte carry to the destination page.",
  ],
  [
    0x3148,
    0x0c38,
    "Send the result",
    "For device 5, command 9 sends OUT to the screen. The recorded renderings are 12.000000 on П7, 12.0 in FORTRAN and A=12.0000 in ALGOL.",
  ],
  [
    0x1c1d,
    0x00ce,
    "Select the long group",
    "With ACC zero the OR and two additions yield $0F. The earlier the entry, the more bias accumulates. No digits are cleared here.",
  ],
  [
    0x1c1f,
    0x00d0,
    "Select the second group",
    "Direct calls with zero select $08. Fallthrough with seven selects $0F. The final store clears ACC and preserves the flags from adding seven.",
  ],
  [
    0x1c20,
    0x00d1,
    "Select the first group",
    "The shared tail adds seven to the incoming bias. Only the direct zero-input case selects $07.",
  ],
  [
    0x1c08,
    0x00dd,
    "Separate sign and scale",
    "B4 takes bit seven of ACC plus B2. With zero in ACC this is the numerator sign. Each scale sign-extends bit six independently.",
  ],
  [
    0x105c,
    0x0686,
    "Separate quotient and remainder",
    "Both EXP examples split 123.45 by the stored ln(10). The high pair at $17 becomes $53. П7 also enters through $1055 for INT, with a divisor of one.",
  ],
  [
    0x1092,
    0x06bc,
    "Exhaust the quotient array",
    "The low half of pair $10 has just been written. Decrement to $0F, clear the remainder and include any unspent places in the quotient scale.",
  ],
  [
    0x109d,
    0x06c7,
    "Choose which group to keep",
    "A3.low zero saves the quotient and retains the remainder. Mode six in П7 INT copies the quotient over the remainder. That exit has no observed trainer caller.",
  ],
  [
    0x10b5,
    0x06db,
    "Save the quotient for the next operation",
    "In EXP(123.45) both write the header $01 first. П7 writes the leading pair $53 at $04A5. The trainer writes it at $009C with RUN and $009F with D-RUN.",
  ],
  [
    0x3dbb,
    0x05e6,
    "Read a mathematical column",
    "П7 reads page $3D and the trainer page $05. Both store through A0 and use low-digit carry from A0 + B4 as the continuation test.",
  ],
];

const algorithms = {
  p7: {
    ...standardScience,
    ...standardOrder,
    ...standardPower,
    ...standardQuotient,
    ...p7DigitAlgorithms,
    ...p7Capacity,
    ...standardPrinter,
    ...standardKeys,
    0x1f75:
      "OUT ← $0F via exchange with ACC initially zero\nissue device command $0B\nA0 ← reply\nif !W1 report missing device\nif low(A0) is neither 1 nor 2 report device failure\nB4 ← 0 and advance input mode",
    0x3288:
      "slot ← $328A + low(A0)\nreply 0 selects $32E4, 1 selects $32A6, 2 selects $3292\nfor reply 0 issue command 1 and pass the result to $13C5",
    0x3652:
      "set A1 to $FF and read backwards\ncall $381C with ACC = A5\nif W1 go to $3664\nsave $FE at page offset $78\nread tape setting and output mode, retry at $364B",
    0x3649:
      "fetch count into A6\nrepeat on page 1\n  if RAM[1:A1] = $17 go to $3652\n  copy field at $3661\n  restore A1 from workspace offset\n  A6 ← byte(A6 − 1)\nuntil borrow",
    0x36c6:
      "with B2:A0 at the source and B3:A2 at the destination\nrepeat B5 times, walking both offsets downward\n  copy a source byte while BE remains, else insert a space\nappend $1F and save the new offset",
    0x375:
      "A5 ← ROM[$03:B4] when ACC = 0\ncaller decrements B5 and advances B4 for the next glyph",
    0x2a20:
      "A4.high ← low(ACC)\nselector ← byte(RAM[$37] − 14)\nselect reader via $2A27 + selector\nread page-local byte at offset A0",
    0x2b1d: "selector ← byte(BE − 2)\ngo to $2B:ROM[$2B:byte($21 + selector)]",
    0x1590:
      "slot ← byte($92 + A4.high − 4)\ngo to $15:ROM[$15:slot]\nslots $92…$95 select +, −, ×, ÷\nslots $97, $98 and $99 select =, > and <",
    0x178c:
      "repeat\n  B4 ← byte(ACC + RAM[PAGE:A0])\n  RAM[A2:A1] ← B4\n  PAGE ← 0\n  increment A1 and propagate carry through A2\n  A0 ← byte(A0 + 1)\n  ACC ← 0\nuntil A0 & 7 = 0\nclear expression cell and return",
    0x223f:
      "B4 ← byte(ACC + BD)\nmode ← A4.high\nif mode & 4 go to binary conversion\nelse if mode & 8 read input\nelse decrement count and select numeric output",
    0x15cc:
      "with ACC = 0, difference ← byte(B6 − B7)\nif difference ≠ 0 adjust the index at $15D3\nelse test A5.high at $1EC6, class ten admits a label transfer",
    0x13d8:
      "ACC ← byte(ACC + 20)\nBE ← byte(ACC + 5) at $0715\nzero entry yields diagnostic 25, entry with 3 yields 28",
  },
  trainer: {
    ...skipAlgorithms,
    ...boundAlgorithms,
    ...trainerScience,
    ...trainerPower,
    ...trainerQuotient,
    ...fractionAlgorithms,
    ...operandAlgorithms,
    ...selectionAlgorithms,
    ...grammarAlgorithms,
    ...conflictAlgorithms,
    ...parameterAlgorithms,
    ...listAlgorithms,
    ...returnAlgorithms,
    ...trainerOrder,
    ...trainerAlgorithms,
    ...editorAlgorithms,
    ...transferAlgorithms,
    ...trainerCapacity,
    ...callAlgorithms,
    ...debugAlgorithms,
    ...linkAlgorithms,
    ...positionAlgorithms,
    ...blockAlgorithms,
    ...waitAlgorithms,
    ...formatAlgorithms,
    ...trainerPrinter,
    ...trainerKeys,
    ...declarationAlgorithms,
    0x3f91:
      "if control_flags & $10 or pending_real = 0 return\npending_real ← 0\nif language_mode = 0 enter $0878 (ALGOL, two increments)\nelse enter $0879 (FORTRAN, one increment)\nboth calls switch from П9 to П10",
    0x8f3:
      "A2 ← byte(8 × (B2 + 1))\nA0 ← byte(7 − A2.high)\nA0 indexes the pair at the cutoff\nA2.low distinguishes a split pair from a whole pair",
    0x909:
      "add 8 to A2.low\nif nibble carry clear the low digit at A0 and step back\nelse start with the whole pair at A0\nclear the remaining pairs to the group boundary",
    0x1146:
      "if BF = $EA set boolean_value to 0\nelse if BF = $E8 set it to 1\nelse report octal 0137 and retry at $1142\nemit a space after an accepted token",
    0x1328:
      "if boolean_value = 0 use $E8 + 2 (FALSE)\nelse use $E8 (TRUE)\nsend the token to $0CAE",
    0x3f80:
      "B0 ← boolean_value\npass $74 to $223B\nRAM[pointer_7] ← B0\nrestore page zero and return",
    0x3d66:
      "if items_left = 0 resume the list at $3D72\nelse insert a space in mode zero\nadvance pointer seven and decrement items_left\nrepeat at $3D5F",
    0x3e00:
      "n ← size_high:size_low\nA3:A4 ← n\nadd n twice to make 3n\ndouble to 6n, then add n\nreturn 7n modulo 65536",
    0x3e1d:
      "displacement ← 7 × size_high:size_low\npointer_7 ← (pointer_7 + displacement) mod 65536\nused for twelve digits and one header",
    0x3e2e:
      "displacement ← size_high:size_low\ndouble twice, carrying from A4 into A3\npointer_7 ← (pointer_7 + displacement) mod 65536\nused for six digits and one header",
    0x878:
      "with ACC zero, set A3.low to 2 and select page zero\nif B2 & $40 go to $08BE\nelse test the exponent at $08E0",
    0x8d0:
      "entry from $08C5 already excludes mode zero at $08BF\nA3.low is unchanged, so subtracting one cannot borrow\nclear the group at $08C7",
    0x8e0:
      "if low(limit − 1) ≥ low(B2) go to $08D4\nelse report octal 0130 for mode zero, 0104 otherwise",
    0x900:
      "if A3.low ≥ 2 enter $0950\nelse test the sign in B2 at $0904",
    0x950:
      "shared byte $22 is ORI on this path\nACC ← $57\njoin $0922 with a bias of $57\nif low($57 + limit − B2) ≠ 0 return at $092B\nelse dispatch via $092A to the range diagnostic at $08E6",
    0x833:
      "inspect pair B1 and round at five\nin entier-tail after 255 products B1 = 6 selects $76 below $12\n7 + $B carries, so advance A0 to 7\nstore $13 and clear pairs 6…0, giving +13\nin operand-pair there were no products and B1 = 0\nclear pair zero, so A0 retreats to $FF",
    0x94b:
      "A3 ← ACC, clear ACC and the low digit at A0\nround from the high digit at that address\nif A0 = $FF this changes storage outside the first group\nentier-tail already had 13 at $0835\noperand-pair changes a reference from $EE to $E0",
    0x822:
      "repeat\n  BE ← byte(BE − 1)\n  if BE = 0 leave at $0828\n  multiply and retreat the digit source\n  restore B3 from A4\na zero initial count gives 255 products",
    0x940:
      "if ACC ≠ 0 go to $094B\nscan preceding pairs until a nonzero pair or group boundary\nif W1 return\ncall $0808, then continue at $094B",
    0x808:
      "alternate entry from $0949\nACC ← byte(ACC − B2)\njoin $0809 to add four and write A3.low",
    0x2564:
      "head ← A0 with ACC = 0\nif head < $20 save return cursor and replace it\nelse if (head & $C0) ≠ $80 enter option path\nelse\n  if head & $10 fetch argument\n  if head & $20 test depth\n  else dispatch low five bits",
    0x0854:
      "slot ← byte($56 + A0.high)\ngo to $03:ROM[$08:slot]\n$56 divides, $57 combines signs, $58 flips B3 before combining, $59 multiplies\n$5A and $5B compare in opposite orders, $5C tests equality",
    0x3e67:
      "pair ← ACC\nB1 ← B2\nA0 ← 7   B4 ← RAM[$5B]\nA1:A2 ← RAM[0:pair], RAM[0:byte(pair+1)]\ncopy pairs at $3E4F\nRAM[A1:A2] ← B1",
    0x3e4f:
      "with positive even B4, repeat\n  RAM[A1:A2] ← RAM[0:A0]\n  increment A2 and carry into A1\n  A0 ← byte(A0 − 1)\n  B4 ← byte(B4 − 2)\nuntil B4 = 0",
    0x594:
      "with ACC = 0, repeat\n  RAM[PAGE:A0] ← RAM[PAGE:A1]\n  A1 ← byte(A1 − 1)\n  if (B1 − A0) & 7 = 0 break\n  A0 ← byte(A0 − 1)\nif A0 & 8 fetch another byte, else fill",
    0x295f: "A0 ← ACC\nBF ← A0\nreturn A0 in ACC with W1 and W2 clear",
  },
};

export function routes(image, code, checked, audit) {
  const links = {};
  const p7 = image === "p7";
  for (const [left, right, title, why] of pairs)
    links[p7 ? left : right] = { peer: p7 ? right : left, title, why };
  for (const [pc, algorithm] of Object.entries(algorithms[image]))
    (links[pc] ??= {}).algorithm = algorithm;
  links[p7 ? 0x169c : 0x640].algorithm =
    "while RAM[PAGE:A0] = 0\n  B2 ← byte(B2 − 2)\n  decrement A0, exit on borrow\nif high digit = 0\n  decrement B2 and shift one digit\nelse check the group boundary";
  links[p7 ? 0x167b : 0x3ce].algorithm =
    "for each aligned pair, least significant first\n  add low digits and incoming carry\n  add high digits and low carry\n  retain each digit modulo 10\nif final carry insert leading 1 and increment B2";
  for (const [pc, item] of Object.entries(links)) {
    if (!code[pc] || (!audit.hits[pc] && !checked.prefixCounts[pc]))
      throw Error("Missing route " + hex(+pc));
    if (item.algorithm && !checked.visits[pc] && !checked.prefixCounts[pc])
      item.auditOnly = true;
  }
  return links;
}

// Independent predictions across multiple instructions. The single-step
// checks also cover calls, wrap, stores, flags and restored bank state.
// Independent decimal prediction for the negative fractional tail. Work in
// four significant digits and round half up after each multiplication.
// Never seed the prediction from a recorded intermediate result.
export function checkTailProducts(steps) {
  let digits = 1010, exponent = 0, pass = 0;
  let active = false, rounded = false, resumed = false;
  const pair = n => 16 * Math.floor(n / 10) + n % 10;
  return (i, ram) => {
    const pc = steps[i][0];
    const require = ok => {
      if (!ok) throw Error("ENTIER product " + pass + " at step " + (i + 1));
    };
    if (pc === 0x808) active = true;
    if (active && pc === 0x822) {
      require(ram[7] === pair(Math.floor(digits / 100)) &&
        ram[6] === pair(digits % 100) && ram.subarray(0, 6).every(x => !x) &&
        ram[15] === 0x10 && ram[14] === 0x10 && ram.subarray(8, 14).every(x => !x) &&
        ram[34] === (exponent | (pass % 2 ? 0 : 128)) &&
        ram[46] === ((-pass) & 255));
      if (pass < 255) {
        const product = digits * 101;
        const scale = product >= 999950 ? 1000 : 100;
        if (scale === 1000) exponent++;
        digits = Math.floor((product + scale / 2) / scale);
      }
      pass++;
    }
    if (active && pc === 0x833)
      require(pass === 256 && exponent === 1 && digits === 1276 && ram[33] === 6);
    if (active && pc === 0x835) {
      require(pass === 256 && ram[7] === pair(Math.floor((digits + 50) / 100)) &&
        ram.subarray(0, 7).every(x => !x) && ram[34] === 1 && ram[24] === 255);
      rounded = true;
      active = false;
    }
    if (rounded && pc === 0x94f) {
      require(ram[255] === 0x10 && ram[24] === 0xf7 && ram[7] === 0x13 &&
        ram.subarray(0, 7).every(x => !x) && ram[34] === 1);
      resumed = true;
    }
    if (i === steps.length - 1) require(resumed);
  };
}

export function checkAlgorithms(image, steps, counts, ramKiB = 4, rom) {
  const p7 = image === "p7";
  return (i, ram) => {
    const row = steps[i],
      pc = row[0],
      acc = row[3] & 255;
    function check(ok) {
      if (!ok)
        throw Error(
          image + " algorithm mismatch at " + hex(pc) + " step " + (i + 1),
        );
      counts[pc] = (counts[pc] || 0) + 1;
    }
    const at = (n) => steps[i + n];
    const dest = (n) => at(n)[1];
    if (pc === (p7 ? 0x1c1f : 0xd0))
      check(at(2).at(-1) === ((acc + 8) & 255) && at(2).at(-4) === 24);
    if (pc === (p7 ? 0x169c : 0x640)) {
      const pair = ram[((row[3] >> 11) << 8) + ram[24]];
      check(
        acc === 0 &&
          dest(1) === (pair ? (p7 ? 0x169f : 0x643) : p7 ? 0x16a9 : 0x64d),
      );
      if (pair)
        check(
          dest(4) ===
            (pair >= 16 ? (p7 ? 0x16b1 : 0x655) : p7 ? 0x16a3 : 0x647),
        );
    }
    if (pc === (p7 ? 0x167b : 0x3ce))
      check(
        dest(1) ===
          (row[4] & 512 ? (p7 ? 0x1680 : 0x3d3) : p7 ? 0x167e : 0x3d1),
      );
    if ((p7 ? p7Capacity : trainerCapacity)[pc]) checkCapacity(p7, steps, i, ram, check, ramKiB * 1024);
    if (!p7 && callAlgorithms[pc]) checkCall(steps, i, ram, check, ramKiB * 1024);
    if (!p7 && debugAlgorithms[pc]) checkDebug(steps, i, ram, check);
    if ((p7 ? standardPrinter : trainerPrinter)[pc]) checkDevice(p7, steps, i, ram, check);
    if ((p7 ? standardKeys : trainerKeys)[pc]) checkKeys(p7, steps, i, ram, check);
    if (!p7 && linkAlgorithms[pc]) checkLink(steps, i, ram, check);
    if (!p7 && positionAlgorithms[pc]) checkPosition(steps, i, ram, check);
    if (!p7 && blockAlgorithms[pc]) checkBlock(steps, i, ram, check);
    if (!p7 && waitAlgorithms[pc]) checkWait(steps, i, ram, check, ramKiB * 1024);
    if (!p7 && formatAlgorithms[pc]) checkFormat(steps, i, ram, check);
    if ((p7 ? standardQuotient : trainerQuotient)[pc]) checkQuotient(p7, steps, i, ram, check);
    if (!p7 && fractionAlgorithms[pc]) checkFraction(steps, i, ram, check);
    if (!p7 && operandAlgorithms[pc]) checkOperand(steps, i, ram, check);
    if ((p7 ? standardPower : trainerPower)[pc]) checkPower(p7, steps, i, ram, check);
    if (!p7 && selectionAlgorithms[pc]) checkSelection(steps, i, ram, check, ramKiB * 1024);
    if (!p7 && grammarAlgorithms[pc]) checkGrammar(steps, i, ram, check, rom);
    if (!p7 && conflictAlgorithms[pc]) checkConflict(steps, i, ram, check, ramKiB * 1024);
    if (!p7 && parameterAlgorithms[pc]) checkParameter(steps, i, ram, check, ramKiB * 1024);
    if (!p7 && listAlgorithms[pc]) checkList(steps, i, ram, check, ramKiB * 1024);
    if (!p7 && skipAlgorithms[pc]) checkSkip(steps, i, ram, check);
    if (!p7 && boundAlgorithms[pc]) checkBounds(steps, i, ram, check, rom);
    if ((p7 ? standardScience : trainerScience)[pc]) checkScience(p7, steps, i, ram, check, rom);
    if ((p7 ? standardOrder : trainerOrder)[pc]) checkOrder(p7, steps, i, ram, check);
    if (!p7 && returnAlgorithms[pc]) checkReturn(steps, i, ram, check, ramKiB * 1024);
    if (!p7 && declarationAlgorithms[pc]) checkDeclaration(steps, i, ram, check);
    if (!p7 && editorAlgorithms[pc]) checkEditor(steps, i, ram, check);
    if (!p7 && transferAlgorithms[pc]) checkTransfer(steps, i, ram, check, ramKiB * 1024);
    if ((p7 ? p7DigitAlgorithms : trainerAlgorithms)[pc])
      checkArgumentOrDigits(image, steps, i, ram, check);
    if (p7) {
      if (pc === 0x1f75) {
        check(
          acc === 0 &&
            at(2)[9] === 15 &&
            at(5)[7] === 8 &&
            (at(5)[3] & 255) === 11,
        );
        check(at(6).at(-1) === 2 && dest(7) === 0x1f80 && dest(13) === 0x1f8a);
      }
      if (pc === 0x3288) {
        const reply = ram[24] & 15;
        check(row[7] === 0x328a + reply && dest(0) === [0x32e4, 0x32a6, 0x3292][reply]);
        if (!reply)
          check(at(4)[0] === 0x33e7 && (at(4)[3] & 255) === 1 &&
            dest(6) === 0x13c5 && (at(7)[3] & 255) === (at(4)[4] & 255));
      }
      if (pc === 0x3649) {
        const first = steps.findIndex((s, j) => j > i && s[0] === 0x364d);
        check(
          first > i &&
            steps[first].at(-1) === 0x54 &&
            steps[first + 2][1] === 0x3661,
        );
      }
      if (pc === 0x366a || pc === 0x36c6) {
        const input = pc === 0x366a;
        check(
          dest(0) === (input ? 0x3f2 : 0x3e1) &&
            ram[37] === 8 &&
            ram[46] === 8 &&
            ram[input ? 34 : 35] === 1,
        );
        const stores = [];
        for (let j = i + 1; j < steps.length && steps[j][0] !== pc + 2; ++j)
          if (steps[j][0] === 0x3e8) stores.push(steps[j].at(-1));
        const source = Array.from({ length: ram[37] }, (_, j) =>
          ram[256 * ram[34] + ((ram[24] - j) & 255)]);
        check(stores.length === source.length && stores.every((v, j) => v === source[j]));
      }
      if (pc === 0x3670)
        check(row.at(-1) === ((acc - 1) & 255) && dest(1) === (acc ? 0x364b : 0x3673));
      if (pc === 0x364d)
        check(!acc && dest(2) === (ram[256 + ram[25]] === 0x17 ? 0x3652 : 0x3661));
      if (pc === 0x36e6)
        check(!acc && at(1).at(-4) === 0x78 && at(1).at(-1) === 0xfe);
      if (pc === 0x375)
        check(
          acc === 0 &&
            at(1)[7] === 0x300 + ram[36] &&
            at(2).at(-4) === 29 &&
            at(2).at(-1) === at(1)[8],
        );
      if (pc === 0x13d8)
        check(at(26)[0] === 0x715 && at(26).at(-1) === ((acc + 25) & 255));
      if (pc === 0x223f) {
        const mode = ram[28] >> 4;
        check(
          acc === 0 &&
            at(1).at(-1) === ram[45] &&
            dest(4) === (mode & 4 ? 0x22fa : 0x2246),
        );
        if (!(mode & 4)) check(dest(7) === (mode & 8 ? 0x2263 : 0x224b));
      }
      if (pc === 0x178c) {
        const target = ram[26] * 256 + ram[25];
        const value = (acc + ram[(row[3] >> 11) * 256 + ram[24]]) & 255;
        check(
          at(5)[0] === 0x1791 &&
            at(5).at(-4) === target &&
            at(5).at(-1) === value,
        );
        check(dest(9) === (ram[25] === 255 ? 0x17a1 : 0x1797));
      }
      if (pc === 0x2b1d)
        check(at(2)[7] === 0x2b00 + ((0x21 + ram[46] - 2) & 255));
      if (pc === 0x2a20)
        check(at(3)[7] === 0x2a00 + ((0x27 + ram[0x37] - 14) & 255));
      if (pc === 0x1590)
        check(row[7] === 0x1500 + ((0x92 + (ram[28] >> 4) - 4) & 255));
      if (pc === 0x15cc)
        check(dest(3) === (ram[38] === ram[39] ? 0x15d1 : 0x15d3));
    } else {
      if (pc === 0x3f91) {
        const skip = ram[0x44] & 16, pending = ram[0x3d], language = ram[0x38];
        check(!acc && dest(4) === (skip ? 0x3fa9 : 0x3f95));
        if (!skip) {
          check(dest(7) === (pending ? 0x3f9b : 0x3fa9));
          if (pending) {
            check(at(8).at(-4) === 0x3d && !at(8).at(-1));
            check(dest(13) === (language ? 0x879 : 0x878));
            const store = at(language ? 15 : 16);
            check(store[0] === 0x87a && (store.at(-1) & 15) === (language ? 1 : 2));
          }
        }
      }
      if (pc === 0x8f3) {
        const scaled = ((ram[34] + 1) * 8) & 255;
        check(!acc && at(11).at(-1) === scaled && at(19).at(-1) === ((7 - (scaled >> 4)) & 255));
      }
      if (pc === 0x909) {
        const split = ram[26] & 8;
        check(!acc && dest(2) === (split ? 0x90e : 0x911));
        if (split) check(at(4).at(-4) === ram[24] && at(4).at(-1) === (ram[ram[24]] & 240));
      }
      if (pc === 0x1146) {
        const token = ram[47];
        check(!acc && dest(2) === (token === 0xea ? 0x114b : 0x1150));
        if (token !== 0xea) check(dest(5) === (token === 0xe8 ? 0x1155 : 0x1158));
        if (token === 0xea || token === 0xe8) {
          const store = at(token === 0xea ? 3 : 8);
          check(store[0] === 0x114b && store.at(-4) === 0x42 && store.at(-1) === +(token === 0xe8));
        } else check(dest(7) === 0xd82 && (at(7)[3] & 255) === 0x5f);
      }
      if (pc === 0x1328) {
        const value = ram[0x42], call = at(value ? 4 : 5);
        check(!acc && dest(2) === (value ? 0x132e : 0x132d));
        check(call[1] === 0xcae && (call[3] & 255) === (value ? 0xe8 : 0xea));
      }
      if (pc === 0x3f80) {
        const target = ram[0x74] * 256 + ram[0x75];
        const store = at(16);
        check(!acc && store[0] === 0x223f && store.at(-4) === target && store.at(-1) === ram[0x42] && !(at(18)[3] >> 11));
      }
      if (pc === 0x3d66) {
        const left = ram[0x7e] * 256 + ram[0x7f];
        const branch = ram[0x7e] ? 7 : 11;
        check(!acc && at(branch)[0] === 0x3d6a && dest(branch) === (left ? 0x3d6c : 0x3d72));
        if (left) check(at(branch+4)[0] === 0xdf6 && dest(branch+6) === (ram[0x5c] ? 0xdff : 0xdfb));
      }
      if (pc === 0x3e00 || pc === 0x3e1d || pc === 0x3e2e) {
        const n = ram[0x7e] * 256 + ram[0x7f];
        const base = pc === 0x3e00 ? 0 : ram[0x74] * 256 + ram[0x75];
        const value = (base + n * (pc === 0x3e2e ? 4 : 7)) & 65535;
        const end = pc === 0x3e00 ? 0x3e1c : pc === 0x3e1d ? 0x3e2d : 0x3e4e;
        // Carries change the number of instructions, so inspect the last
        // writes to the pair before its own return.
        const pair = pc === 0x3e00 ? 27 : 0x74;
        let high, low, j = i;
        for (; j < steps.length && steps[j][0] !== end; ++j) {
          const s = steps[j];
          if (s.length < 12 || s.at(-5) !== 1) continue;
          if (s.at(-4) === pair) high = s.at(-1);
          if (s.at(-4) === pair+1) low = s.at(-1);
        }
        check(!acc && j < steps.length && high === value >> 8 && low === (value & 255));
      }
      if (pc === 0x878)
        check(!acc && (at(2).at(-1) & 15) === 2 && dest(7) === (ram[34] & 64 ? 0x8be : 0x8e0));
      if (pc === 0x8d0)
        check(!acc && (ram[27] & 15) !== 0 && dest(2) === 0x8c7);
      if (pc === 0x8e0) {
        const fits = ((ram[0x5b] - 1) & 15) >= (ram[34] & 15);
        check(!acc && dest(3) === (fits ? 0x8d4 : 0x8e6));
        if (!fits) {
          const mode = ram[27] & 15;
          check(dest(5) === (mode ? 0x8e9 : 0x8ef) &&
            (at(6)[4] & 255) === (mode ? 0x44 : 0x58));
        }
      }
      if (pc === 0x900)
        check(!acc && dest(2) === ((ram[27] & 15) >= 2 ? 0x950 : 0x904));
      if (pc === 0x950) {
        const count = 0x57 + ram[0x5b] - ram[34];
        check(!acc && dest(1) === 0x922 && (at(4)[4] & 255) === ((count - 1) & 255) &&
          dest(5) === (count & 15 ? 0x92b : 0x928));
      }
      if (pc === 0x822) {
        const remaining = (ram[46] - 1) & 255;
        check(!acc && at(1).at(-1) === remaining &&
          dest(4) === (remaining ? 0x836 : 0x828));
      }
      if (pc === 0x1fbf)
        check(!acc && dest(4) === (ram[24] & 15 ? 0x1fb9 : 0x1fc5));
      if (pc === 0x940)
        check(dest(1) === (acc ? 0x94b : 0x944));
      if (pc === 0x946)
        check(dest(0) === (row[3] & 256 ? 0x948 : 0x949));
      if (pc === 0x949)
        check(!(row[3] & 1024) && dest(0) === 0x808 && dest(1) === 0x809 &&
          (at(2)[4] & 255) === ((4 - ram[34]) & 255));
      if (pc === 0x854) check(row[7] === 0x856 + (ram[24] >> 4));
      if (pc === 0x2564) {
        const v = ram[24];
        check(acc === 0 && dest(2) === (v < 32 ? 0x2587 : 0x2569));
        if (v >= 32) check(dest(6) === ((v & 192) === 128 ? 0x2570 : 0x2597));
        if ((v & 192) === 128) check(dest(9) === (v & 16 ? 0x2575 : 0x2577));
      }
      if (pc === 0x295f)
        check(at(2).at(-1) === acc && (at(4)[4] & 1023) === acc);
      if (pc === 0x3e4f && ram[36] && !(ram[36] & 1)) {
        const target = ram[25] * 256 + ram[26];
        check(
          acc === 0 &&
            at(6)[0] === 0x3e55 &&
            at(6).at(-4) === target &&
            at(6).at(-1) === ram[ram[24]],
        );
      }
      if (pc === 0x3e67) {
        const pairs = ram[0x5b] / 2;
        check(pairs === 3 || pairs === 6);
        const start = ram[acc] * 256 + ram[(acc + 1) & 255];
        let n = 0;
        for (let j = i; j < steps.length && steps[j][0] !== 0x3e84; ++j) {
          const s = steps[j];
          if (s[0] !== 0x3e55 && s[0] !== 0x3e83) continue;
          check(
            s.at(-4) === ((start + n) & 65535) &&
              s.at(-1) === (n === pairs ? ram[34] : ram[7 - n]),
          );
          ++n;
        }
        check(n === pairs + 1);
      }
    }
  };
}
