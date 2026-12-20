// The format reader and the value loader both write $3D. Predict the
// decision from the state before each operation, including repeated fields.
export const formatAlgorithms = {
  0x12d8:
    "if digit_half.low = 0\n  select page zero, set digit_half to 1\n  use the high half of RAM[digit_pair_index]\nelse use the low half, retreat one byte modulo 256 and clear digit_half\nadd $30 even for a nibble above nine",
  0x3400:
    "if runtime_mode.low < 2 return\nfield_repetitions ← byte(field_repetitions − 1)\nif nonzero return with the type loaded from the value\npointer_1 ← pointer_2, pointer_2 ← pointer_11\nread the next FORMAT code",
  0x3417:
    "BF holds the byte just consumed\nif BF < $80, check apostrophe and closing parenthesis\nelse if BF = $ED, skip the link\nelse enter the table with byte(BF + $40)",
  0x342a:
    "index ← byte(BF − $C0)\n$C0 and $C1 open and close a group\n$C2 resumes at $3415 without a field store or a line break\n$C3 emits CR LF, $C4 reads the places\n$C5…$C9 select E, F, X, H and I",
  0x34a2:
    "if BF is an apostrophe stream the quoted text\nelse if BF is a closing parenthesis test whether the list is done\nelse advance to the next FORMAT byte",
  0x3444:
    "group count at $49 ← byte(count − 1)\nif zero resume scanning past the group\nelse pointer_2 ← pointer_10 + 2 and scan again\nrepeating a group rereads the field type",
  0x3465:
    "E sets exponent_format to one\nF enters one byte later with zero\nboth set real_field to $10, replacing the loaded type\nconsume field count and width, then scan for the fractional places",
  0x3491:
    "I clears real_field, exponent_format and fraction_places\nconsume field count and width\nsave the FORMAT cursor and resume the list",
  0x1300:
    "if A0 has bit seven set return zero with W1 set\nelse return A0 with W1 set only for zero\nW1 means print 0. before the first digit",
  0x1313:
    "if digits_to_emit ≥ precision_digits\n  available_digits ← precision_digits and return\nelse save point_distance in A6 and round to digits_to_emit",
  0x1335:
    "save ACC as the type, B2 as the header, mode and width\nif mode or type is zero go to the value test\nif E and width ≤ 6 print width currency marks\nif F and width < 3 do the same\notherwise test the value for zero",
  0x1398:
    "if unformatted skip the column test\nif E and real skip it too\nelse check the required columns at $13A4\n2E9.1 on I,I retains E but the second load clears the real bit",
  0x13b1:
    "if real prepare a working copy at $13DA\nelse if precision_digits ≥ point_distance pad and print the integer\nelse print precision_digits currency marks",
  0x13da:
    "select page zero in the П9 copy helper\nsave pairs $00…07 at $10…17 in ascending order\nsaved_output_b2 ← B2\nuse slot $13E6 to enter $1406 without another CALL",
  0x13f6:
    "changed ← low bit of (saved_output_b2 + B2)\npoint_distance ← byte(A6 + changed)\navailable_digits ← A7\nthis tests parity even when rounding cleared the group",
  0x1406:
    "if mode = 0 choose unformatted precision\nelse if exponent_format.low ≠ 0 size an E field\nelse calculate the columns for an F field",
  0x140e:
    "required ← byte(6 + needs_minus + fraction_places)\nif field_columns ≥ required\n  print the excess as spaces and keep fraction_places\nelse digits_to_emit ← byte(field_columns − needs_minus − 6)\nprint sign if needed, then 0.",
  0x142f:
    "start at the high half of pair 7\nread min(nonzeroCount(BA), nonzeroCount(A2)) digits\nnonzeroCount(0) = 256 because the tests follow the decrements\nF219.192 can reach this entry with both counts zero\nafter pair 0 the next read uses $FF on the same page",
  0x1441:
    "spend one requested digit and one available digit\nif request exhausted check exponent\nif digits remain print another\nelse fill all remaining positions with zeros",
  0x1451:
    "after zero padding, if point_written = 0\n  point_distance ← byte(point_distance − digits_to_emit)\ncheck whether to print E even for an F field",
  0x1457:
    "if formatted and exponent_format.low ≠ 0 print E\nelse if point_distance ≠ 0 print E\nelse restore the original digit pairs and header",
  0x1466:
    "if high(point_distance) + 4 carries\n  negate the byte and print a minus\nelse print a plus\npack the low seven bits and add $30 to each nibble\ntens above nine become punctuation",
  0x1482:
    "copy pairs $10…17 back to $00…07\nB2 ← saved_output_b2\nreturn with ACC and PAGE zero",
  0x14aa:
    "ACC holds the integer positions, at least one\nneeded ← byte(ACC + fraction_places + needs_minus + 1)\nif field_columns ≥ needed print the excess as spaces\nelse cap the total at field_columns",
};

export function checkFormat(steps, i, ram, check) {
  const at = (n) => steps[i + n],
    to = (n) => at(n)[1],
    acc = at(0)[3] & 255;
  const store = (n, address, value) =>
    at(n).at(-5) === 1 && at(n).at(-4) === address && at(n).at(-1) === value;
  const point = ram[24],
    mode = ram[25],
    width = ram[26],
    sign = ram[27],
    real = ram[29],
    count = ram[42];
  const exponent = !!(ram[0x3f] & 15),
    places = ram[0x4c],
    precision = ram[0x5b];
  switch (at(0)[0]) {
    case 0x12d8: {
      const high = !(ram[45] & 15);
      const offset = ram[28];
      check(!acc && to(1) === (high ? 0x12b7 : 0x12db));
      const pair = ram[(high ? 0 : (at(0)[3] >> 11) * 256) + offset];
      if (high) check(store(5, 45, 1));
      else
        check(
          store(5, 28, (offset - 1) & 255) &&
            store(6, 45, 0) &&
            store(7, 45, 0),
        );
      const out = at(high ? 8 : 11);
      check(
        out[0] === 0x12fb &&
          (out[3] & 255) === 48 + (high ? pair >> 4 : pair & 15),
      );
      break;
    }
    case 0x3400: {
      const active = (ram[0x5c] & 15) >= 2,
        left = (ram[0x48] - 1) & 255;
      check(!acc && to(2) === (active ? 0x3405 : 0x34a1));
      if (active)
        check(store(4, 0x48, left) && to(7) === (left ? 0x34a1 : 0x340d));
      break;
    }
    case 0x3417: {
      const field = ram[47];
      check(!acc && to(2) === (field < 128 ? 0x34a2 : 0x341c));
      if (field >= 128)
        check(to(5) === (field === 0xed ? 0x3421 : 0x3427));
      break;
    }
    case 0x342a: {
      const target = [0x3436, 0x3444, 0x3415, 0x3455, 0x345f, 0x3465,
                      0x3466, 0x3470, 0x3480, 0x3491];
      check(acc === ((ram[47] + 64) & 255) && at(0)[7] === 0x342c + acc &&
            to(0) === target[acc]);
      break;
    }
    case 0x34a2: {
      const field = ram[47];
      check(!acc && field < 128 && to(2) === (field === 39 ? 0x34a7 : 0x34ab));
      if (field !== 39) check(to(5) === (field === 41 ? 0x34b0 : 0x3415));
      break;
    }
    case 0x3444: {
      const left = (ram[0x49] - 1) & 255;
      check(!acc && store(1, 0x49, left) && to(4) === (left ? 0x344d : 0x3415));
      if (left) check((at(6)[3] & 255) === 0xa2 && to(6) === 0x20a2);
      break;
    }
    case 0x3465:
      check(
        !acc && store(1, 0x3f, 1) && store(3, 0x3d, 16) && to(4) === 0x34d8,
      );
      break;
    case 0x3491:
      check(
        !acc &&
          store(0, 0x3d, 0) &&
          store(1, 0x3f, 0) &&
          store(2, 0x4c, 0) &&
          to(3) === 0x34d8,
      );
      break;
    case 0x1300: {
      const before = point === 0 || point >= 128;
      const ret = at(point >= 128 ? 4 : 6);
      check(!acc && ret[2] === 2 && (ret[3] & 511) === (before ? 256 : point));
      break;
    }
    case 0x1313: {
      const round = ((precision - 1) & 255) >= count;
      check(!acc && to(3) === (round ? 0x131d : 0x1319));
      if (round)
        check(
          store(5, 30, point) && to(7) === 0x13f2 && (at(7)[3] & 255) === count,
        );
      else check(store(5, 26, precision) && at(6)[2] === 2);
      break;
    }
    case 0x1335: {
      const w = ram[0x4b],
        formatted = ram[0x5c] !== 0;
      check(
        store(0, 29, acc) &&
          store(2, 24, ram[34]) &&
          store(4, 25, ram[0x5c]) &&
          store(6, 26, w) &&
          to(8) === (formatted ? 0x1341 : 0x135b),
      );
      if (!formatted) break;
      check(to(10) === (acc ? 0x1344 : 0x135b));
      if (!acc) break;
      check(to(13) === (exponent ? 0x1349 : 0x134e));
      if (exponent) check(to(16) === (w <= 6 ? 0x1357 : 0x134e));
      else check(to(19) === (w >= 3 ? 0x135b : 0x1357));
      break;
    }
    case 0x1398:
      check(!acc && to(1) === (mode ? 0x139b : 0x13b1));
      if (mode) check(to(4) === (exponent ? 0x13a0 : 0x13a4));
      if (mode && exponent) check(to(7) === (real ? 0x13b1 : 0x13a4));
      break;
    case 0x13b1:
      check(!acc && to(2) === (real ? 0x13da : 0x13b5));
      if (!real) check(to(5) === (precision >= point ? 0x13be : 0x13ba));
      break;
    case 0x13da:
    case 0x1482: {
      const save = at(0)[0] === 0x13da;
      check(!acc && to(4) === 0x296e);
      for (let k = 0; k < 8; k++)
        check(store(9 + 9 * k, (save ? 16 : 0) + k, ram[(save ? 0 : 16) + k]));
      check(store(82, save ? 0x65 : 34, ram[save ? 34 : 0x65]));
      if (save) check(to(83) === 0x1406 && at(83)[7] === 0x13e6);
      else check(at(83)[2] === 2 && !(at(83)[3] & 0xf8ff));
      break;
    }
    case 0x13f6: {
      const changed = (ram[0x65] + ram[34]) & 1;
      check(
        !acc &&
          store(4, 24, (ram[30] + changed) & 255) &&
          store(6, 26, ram[31]) &&
          at(7)[2] === 2,
      );
      break;
    }
    case 0x1406:
      check(!acc && to(1) === (mode ? 0x1409 : 0x148d));
      if (mode) check(to(4) === (exponent ? 0x140e : 0x14a2));
      break;
    case 0x140e: {
      const needed = (6 + sign + places) & 255;
      check(
        !acc &&
          store(3, 32, needed) &&
          store(6, 32, (width - needed) & 255) &&
          to(7) === (width >= needed ? 0x1420 : 0x1419),
      );
      if (width < needed)
        check(store(12, 42, (width - sign - 6) & 255) && to(13) === 0x1426);
      else check(to(9) === 0x12e4 && (at(9)[3] & 255) === width - needed);
      break;
    }
    case 0x142f: {
      // Check every pair against the state before the loop. Do not copy
      // the expected character from the TABLE, access or CRT trace.
      const requested = Math.min(count || 256, width || 256);
      let n = 0,
        j = 0;
      check(!acc && store(1, 28, 7) && store(2, 45, 0));
      while (at(j) && at(j)[0] !== 0x1457) {
        const row = at(j++);
        if (row[0] !== 0x12db && row[0] !== 0x12f8) continue;
        const addr = (7 - (n >> 1)) & 255,
          high = !(n & 1);
        const expected = high ? ram[addr] >> 4 : ram[addr] & 15;
        check(
          row[0] === (high ? 0x12f8 : 0x12db) &&
            row.at(-4) === addr &&
            row.at(-3) === (high ? 240 : 15) &&
            (row[4] & 255) === expected,
        );
        n++;
      }
      check(n === requested && at(j)?.[0] === 0x1457);
      break;
    }
    case 0x1441: {
      const left = (count - 1) & 255,
        available = (width - 1) & 255;
      check(
        !acc &&
          store(1, 42, left) &&
          store(3, 26, available) &&
          to(6) === (left ? 0x144a : 0x1457),
      );
      if (left) check(to(9) === (available ? 0x1433 : 0x144e));
      break;
    }
    case 0x1451:
      check(!acc && to(1) === (sign & 15 ? 0x1457 : 0x1454));
      if (!(sign & 15)) check(store(4, 24, (point - count) & 255));
      break;
    case 0x1457: {
      check(!acc && to(1) === (mode ? 0x145a : 0x145f));
      if (mode) check(to(4) === (exponent ? 0x1462 : 0x145f));
      if (!mode || !exponent)
        check(to(mode ? 6 : 3) === (point ? 0x1462 : 0x1482));
      break;
    }
    case 0x1466: {
      const minus = point >= 192;
      check(!acc && to(2) === (minus ? 0x146a : 0x1470));
      if (minus) check(store(4, 24, 256 - point));
      check((at(minus ? 7 : 4)[3] & 255) === (minus ? 45 : 43));
      break;
    }
    case 0x14aa: {
      const needed = (acc + places + sign + 1) & 255;
      check(
        store(3, 42, needed) && to(6) === (width >= needed ? 0x14b7 : 0x14b3),
      );
      if (width < needed) check(store(8, 42, width));
      else check((at(9)[3] & 255) === width - needed && to(9) === 0x12e4);
      break;
    }
  }
}
