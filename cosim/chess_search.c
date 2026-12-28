/* The search of examples/fast/chess/search.fast in C, for trying ideas quickly.
 *
 * With the default settings both choose the same move after the same number of
 * positions, which tests/test_chess_fast.py checks. A search ends when it has
 * visited its share of positions, because the Iskra has no clock to read.
 *
 *   chess_search tables         print the tables for values.fast
 *   chess_search count          read positions, print the number of moves
 *   chess_search list           read "FEN | moves", print the moves in order
 *   chess_search play NAME=N..  read "FEN | moves", print the reply, its value,
 *                               the depth, the work and the use of the table
 *   chess_search match N SEED A.. vs B..   play N pairs of games
 *   chess_search sample N SEED A..         play N games, print quiet positions
 */
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "chess_values.h"

typedef uint8_t byte;
enum { PAWN = 1, KNIGHT, KING, BISHOP, ROOK, QUEEN };
enum { MATE = 8000, LIST = 256, FULL = 152, PLIES = 16 };

/* The defaults are the winners. Zero turns an idea off. table must be a power
 * of two, tempo and pair count in units of four hundredths of a pawn. */
#define SETTINGS(X) \
  X(null, 0) X(reduce, 0) X(killer, 1) X(table, 128) X(futile, 0) X(delta, 0) \
  X(losing, 0) X(evade, 0) X(extend, 1) X(pair, 0) X(tempo, 3) X(nodes, 1190) \
  X(half, 60) X(limit, 14) X(deepnull, 2) X(late, 4) X(values, 1) \
  X(near, 25) X(far, 75) X(margin, 40) X(sink, 1) X(time, 0)
typedef struct {
#define X(name, value) int name;
  SETTINGS(X)
#undef X
} settings;
static const settings standard = {
#define X(name, value) value,
    SETTINGS(X)
#undef X
};
static settings s;

static void set(settings *to, const char *text) {
#define X(name, value) \
  if (sscanf(text, #name "=%d", &to->name) == 1) return;
  SETTINGS(X)
#undef X
  fprintf(stderr, "unknown setting %s\n", text);
  exit(2);
}

/* The state that the FAST program holds in RAM. */
static byte board[256], pieces[256], line[256], list_man[LIST], list_to[LIST];
static uint8_t list_score[LIST];
static byte mine, bias, ahead, home, far_row, passed, checked;
static unsigned top;
static int balance; /* material and squares for the side to play */
static byte key[2];
static struct undo {
  byte man, from, taken, spot, old, special, checked, quiet;
  int balance;
  byte key[2];
} undo[PLIES + 8];
static unsigned ply;
static byte killer_man[PLIES + 8][2], killer_to[PLIES + 8][2];
static uint16_t past[512];
static unsigned history, quiet; /* positions since the last capture or pawn move */
typedef struct {
  uint16_t key;
  int16_t score;
  byte man, to;
  int8_t depth;
  byte bound;
  byte sum; /* the low byte of the balance, since other positions share the key */
  uint32_t truth; /* the whole position in 32 bits, for the test alone */
} entry;
static entry table[65536];
static byte worth[2][7][256]; /* what a man of each side is worth on a square, for this search */
static byte noise[224];
/* Where each kind starts in the noise, for each half of the key. */
static const byte low_noise[7] = {0, 3, 19, 37, 58, 77, 101}, high_noise[7] = {0, 96, 43, 88, 11, 64, 26};
/* The values of all men on all squares, early and late in the game, as the
 * FAST program keeps them. a8 comes first. */
static byte early[7][64], late[7][64]; /* PeSTO in bytes */

static const byte ways[16] = {14, 18, 31, 33, 223, 225, 238, 242, 15, 17, 239, 241, 1, 16, 240, 255};
static const byte first_way[7] = {0, 0, 0, 8, 8, 12, 8}, last_way[7] = {0, 0, 7, 15, 11, 15, 15};

/* PeSTO's tables by Ronald Friederich, a8 first. */
static const short middle_value[7] = {0, 82, 337, 0, 365, 477, 1025};
static const short end_value[7] = {0, 94, 281, 0, 297, 512, 936};
static const short middle[7][64] = {
  {0},
  {0,0,0,0,0,0,0,0,98,134,61,95,68,126,34,-11,-6,7,26,31,65,56,25,-20,-14,13,6,21,23,12,17,-23,-27,-2,-5,12,17,6,10,-25,-26,-4,-4,-10,3,3,33,-12,-35,-1,-20,-23,-15,24,38,-22,0,0,0,0,0,0,0,0},
  {-167,-89,-34,-49,61,-97,-15,-107,-73,-41,72,36,23,62,7,-17,-47,60,37,65,84,129,73,44,-9,17,19,53,37,69,18,22,-13,4,16,13,28,19,21,-8,-23,-9,12,10,19,17,25,-16,-29,-53,-12,-3,-1,18,-14,-19,-105,-21,-58,-33,-17,-28,-19,-23},
  {-65,23,16,-15,-56,-34,2,13,29,-1,-20,-7,-8,-4,-38,-29,-9,24,2,-16,-20,6,22,-22,-17,-20,-12,-27,-30,-25,-14,-36,-49,-1,-27,-39,-46,-44,-33,-51,-14,-14,-22,-46,-44,-30,-15,-27,1,7,-8,-64,-43,-16,9,8,-15,36,12,-54,8,-28,24,14},
  {-29,4,-82,-37,-25,-42,7,-8,-26,16,-18,-13,30,59,18,-47,-16,37,43,40,35,50,37,-2,-4,5,19,50,37,37,7,-2,-6,13,13,26,34,12,10,4,0,15,15,15,14,27,18,10,4,15,16,0,7,21,33,1,-33,-3,-14,-21,-13,-12,-39,-21},
  {32,42,32,51,63,9,31,43,27,32,58,62,80,67,26,44,-5,19,26,36,17,45,61,16,-24,-11,7,26,24,35,-8,-20,-36,-26,-12,-1,9,-7,6,-23,-45,-25,-16,-17,3,0,-5,-33,-44,-16,-20,-9,-1,11,-6,-71,-19,-13,1,17,16,7,-37,-26},
  {-28,0,29,12,59,44,43,45,-24,-39,-5,1,-16,57,28,54,-13,-17,7,8,29,56,47,57,-27,-27,-16,-16,-1,17,-2,1,-9,-26,-9,-10,-2,-4,3,-3,-14,2,-11,-2,-5,2,14,5,-35,-8,11,2,8,15,-3,1,-1,-18,-9,10,-15,-25,-31,-50}};
static const short ending[7][64] = {
  {0},
  {0,0,0,0,0,0,0,0,178,173,158,134,147,132,165,187,94,100,85,67,56,53,82,84,32,24,13,5,-2,4,17,17,13,9,-3,-7,-7,-8,3,-1,4,7,-6,1,0,-5,-1,-8,13,8,8,10,13,0,2,-7,0,0,0,0,0,0,0,0},
  {-58,-38,-13,-28,-31,-27,-63,-99,-25,-8,-25,-2,-9,-25,-24,-52,-24,-20,10,9,-1,-9,-19,-41,-17,3,22,22,22,11,8,-18,-18,-6,16,25,16,17,4,-18,-23,-3,-1,15,10,-3,-20,-22,-42,-20,-10,-5,-2,-20,-23,-44,-29,-51,-23,-15,-22,-18,-50,-64},
  {-74,-35,-18,-18,-11,15,4,-17,-12,17,14,17,17,38,23,11,10,17,23,15,20,45,44,13,-8,22,24,27,26,33,26,3,-18,-4,21,24,27,23,9,-11,-19,-3,11,21,23,16,7,-9,-27,-11,4,13,14,4,-5,-17,-53,-34,-21,-11,-28,-14,-24,-43},
  {-14,-21,-11,-8,-7,-9,-17,-24,-8,-4,7,-12,-3,-13,-4,-14,2,-8,0,-1,-2,6,0,4,-3,9,12,9,14,10,3,2,-6,3,13,19,7,10,-3,-9,-12,-3,8,10,13,3,-7,-15,-14,-18,-7,-1,4,-9,-15,-27,-23,-9,-23,-5,-9,-16,-5,-17},
  {13,10,18,15,12,12,8,5,11,13,13,11,-3,3,8,3,7,7,7,5,4,-3,-5,-3,4,3,13,1,2,1,-1,2,3,5,8,4,-5,-6,-8,-11,-4,0,-5,-1,-7,-12,-8,-16,-6,-6,0,2,-9,-9,-11,-3,-9,2,3,-1,-5,-13,4,-20},
  {-9,22,22,27,27,19,10,20,-17,20,32,41,58,25,30,0,-20,6,9,49,47,35,19,9,3,22,24,45,57,40,57,36,-18,28,19,47,31,34,39,23,-16,-27,15,6,9,17,10,5,-22,-23,-30,-16,-16,-23,-36,-32,-33,-28,-22,-43,-5,-32,-20,-41}};

enum { VISIT, MAKE, WIDE, NARROW, MOVE, SCAN, DEFEND, WORK };
static uint64_t work[WORK]; /* what the search did, to estimate its time */

static uint16_t whole_key(void) { return (uint16_t)(key[0] | key[1] << 8); }
static byte square(int file, int rank) { return (byte)(0x24 + 16 * rank + file); }
/* Black reads the table of White from the other end of the board. */
static byte view(byte man, byte at) { return man & 0x80 ? (byte)(0xb0 - (at & 0xf0) + (at & 15)) : at; }
static bool enemy(byte man) { return (byte)(man + bias) & 128; }

static void flip(void) {
  mine += 128;
  bias = (byte)(64 - bias);
  ahead = (byte)-ahead;
  home = (byte)(0xb0 - home);
  far_row = (byte)(0xb0 - far_row);
  balance = -balance;
  key[1] ^= 128;
}

/* The early and late values, by the sixteenths of the game that are early. */
static int mix(int a, int b, int phase) {
  return (a * phase + b * (16 - phase) + 8) >> 4;
}

/* Prepare the values of every square before the search. A man gains or loses by
 * its distance from each pawn and king on the board, and a passed pawn also by the
 * distance of the kings from its way. The search itself only reads the result.
 *
 * Each block of relative holds 26 weights for one kind of man near one kind of
 * pawn or king: 7 by rows apart, 4 by files apart, both cut at 3, in quarters of
 * a unit, then 15 for the squares within two rows and two files, in halves. A byte
 * holds the early weight and, times 16, the late one, both increased by 8. The
 * bits of anchors tell which kinds matter to each kind of man: the pawns and king
 * of its own side, then those of the other side. */
static int blend(byte two, int phase) {
  return ((two % 16 * phase + two / 16 * (16 - phase) + 8) >> 4) - 8;
}

static void prepare(void) {
  static const int weight[7] = {0, 0, 1, 0, 1, 2, 4};
  int phase = 0, men[2] = {0, 0};
  for (int side = 0; side < 2; side++)
    for (int i = 0; i < 16; i++) {
      byte man = (byte)(0x40 + 128 * side + i);
      if (!pieces[man]) continue;
      phase += weight[pieces[man + 16]];
      men[side]++;
    }
  if (phase > 24) phase = 24;
  phase -= phase / 3;
  bool bare = men[0] == 1 || men[1] == 1;
  const byte *from = relative;
  for (int kind = 1; kind < 7; kind++) {
    int sum[2][64], row[2][8], file[2][8];
    memset(sum, 0, sizeof sum), memset(row, 0, sizeof row), memset(file, 0, sizeof file);
    for (int anchor = 0; anchor < 4 && s.values; anchor++) {
      if (!(anchors[kind - 1] >> anchor & 1)) continue;
      signed char w[26];
      for (int i = 0; i < 26; i++) w[i] = (signed char)blend(*from++, phase);
      if (bare) continue;
      for (int side = 0; side < 2; side++)
        for (int i = 0; i < 16; i++) {
          byte man = (byte)(0x40 + 128 * (side ^ anchor >> 1) + i), at = pieces[man];
          if (!at || pieces[man + 16] != (anchor & 1 ? KING : PAWN)) continue;
          at = view((byte)(side << 7), at);
          int r = (at >> 4) - 2, f = (at & 15) - 4;
          for (int j = 0; j < 8; j++) {
            int up = r - j, across = abs(f - j);
            row[side][j] += w[3 + (up > 3 ? 3 : up < -3 ? -3 : up)];
            file[side][j] += w[7 + (across > 3 ? 3 : across)];
          }
          for (int up = -2; up <= 2; up++)
            for (int x = -2; x <= 2; x++)
              if (r - up >= 0 && r - up < 8 && f + x >= 0 && f + x < 8) sum[side][(r - up) * 8 + f + x] += w[11 + (up + 2) * 3 + abs(x)];
        }
    }
    for (int side = 0; side < 2; side++)
      for (int i = 0; i < 64; i++) {
        int r = i >> 3, f = i & 7, from = (7 - r) * 4 + (f < 4 ? f : 7 - f);
        int n = s.values ? mix(squares[(kind - 1) * 32 + from], squares[192 + (kind - 1) * 32 + from], phase)
                         : mix(early[kind][i ^ 56], late[kind][i ^ 56], phase);
        int all = 2 * sum[side][i] + row[side][r] + file[side][f] + 130;
        if (all != (byte)all) fprintf(stderr, "the values overflow a byte\n"), exit(3);
        n += (all >> 2) - 32;
        if (kind == KING && bare) {
          /* Drive the last king to the edge and follow it. */
          int a = f < 4 ? 3 - f : f - 4, b = r < 4 ? 3 - r : r - 4;
          n = 60 - 5 * (a + b);
        }
        worth[side][kind][square(f, r)] = (byte)n;
      }
  }
  if (!s.values) return;
  /* last is the row of the last pawn of the other side on each file, from has the
   * row where this side's passed pawns begin. */
  for (int side = 0; side < 2; side++) {
    byte last[10] = {0}, from[10];
    memset(from, 8, sizeof from);
    for (int round = 0; round < 2; round++)
      for (int i = 1; i < 16; i++) {
        byte man = (byte)(0x40 + 128 * (side ^ !round) + i), at = pieces[man];
        if (!at || pieces[man + 16] != PAWN) continue;
        at = view((byte)(side << 7), at);
        int f = (at & 15) - 3, r = (at >> 4) - 2;
        if (!round) {
          if (r > last[f]) last[f] = (byte)r;
        } else if (last[f - 1] <= r && last[f] <= r && last[f + 1] <= r && r < from[f]) {
          from[f] = (byte)r;
        }
      }
    for (int f = 1; f < 9; f++)
      for (int r = from[f]; r < 7; r++) {
        int sum = 0;
        for (int k = 0; k < 2 && r > 2; k++) {
          byte at = view((byte)(side << 7), pieces[0x40 + 128 * (side ^ !k)]);
          int a = abs((at >> 4) - 3 - r), b = abs((at & 15) - 3 - f);
          sum += (a > b ? a : b) * blend(passed_king[k], phase);
        }
        int n = worth[side][PAWN][square(f - 1, r)] + 2 * blend(passed_row[r - 1], phase) + ((sum * (r - 2)) >> 1);
        worth[side][PAWN][square(f - 1, r)] = (byte)n;
      }
  }
}

static int balance_now(void) {
  int sum = 0;
  for (int side = 0; side < 2; side++)
    for (int i = 0; i < 16; i++) {
      byte man = (byte)(0x40 + 128 * side + i), at = pieces[man];
      if (at) sum += (side ? -1 : 1) * worth[man >> 7][pieces[man + 16]][view(man, at)];
    }
  return mine == 0x40 ? sum : -sum;
}

static bool attacked(byte target) {
  for (int slot = 15; slot >= 0; slot--) {
    byte man = (byte)(mine + 128 + slot), at = pieces[man];
    if (!at) continue;
    byte gap = (byte)(target - at), way = line[gap];
    if (!way) continue;
    byte kind = pieces[man + 16];
    if (kind >= 4) {
      if (way < first_way[kind] || way > last_way[kind]) continue;
      do {
        at += ways[way];
        if (at == target) return true;
      } while (!board[at]);
    } else if (kind == KNIGHT) {
      if (way == 1) return true;
    } else if (kind == KING) {
      if (way > 1 && gap == ways[way]) return true;
    } else {
      gap += ahead;
      if (gap == 1 || gap == 255) return true;
    }
  }
  return false;
}

static void add(byte man, byte to) {
  if (top == LIST - 1) return; /* no room, so the move is not considered */
  list_man[top] = man;
  list_to[top++] = to;
}
static void add_pawn(byte man, byte to, bool captures) {
  add(man, to);
  if ((to & 0xf0) == far_row && !captures)
    for (byte i = 16; i < 64; i += 16) add(man + i, to);
}

static void generate(bool captures) {
  work[captures ? NARROW : WIDE]++;
  for (int slot = 15; slot >= 0; slot--) {
    byte man = (byte)(mine + slot), at = pieces[man];
    if (!at) continue;
    byte kind = pieces[man + 16];
    if (kind == PAWN) {
      byte to = at + ahead;
      if (!board[to] && (!captures || (to & 0xf0) == far_row)) {
        add_pawn(man, to, captures);
        if ((at & 0xf0) == home && !board[(byte)(to + ahead)]) add(man, to + ahead);
      }
      for (to--;; to += 2) {
        if (to == passed || enemy(board[to])) add_pawn(man, to, captures);
        if (to == (byte)(at + ahead + 1)) break;
      }
      continue;
    }
    for (int way = first_way[kind]; way <= last_way[kind]; way++) {
      byte to = at, there;
      do {
        to += ways[way];
        there = board[to];
        if (there ? !enemy(there) : captures) {
          if (there) break;
          continue;
        }
        add(man, to);
      } while (!there && kind >= 4);
    }
  }
  if (captures || checked || pieces[mine + 32]) return;
  byte at = pieces[mine];
  if (!pieces[mine + 35] && pieces[mine + 3] && !board[at + 1] && !board[at + 2] && !attacked(at + 1)) add(mine, at + 2);
  if (!pieces[mine + 34] && pieces[mine + 2] && !board[at - 1] && !board[at - 2] && !board[at - 3] && !attacked(at - 1))
    add(mine, at - 2);
}

static void place(byte man, byte kind, byte at, int sign) {
  balance += sign * (man == 0 ? 0 : worth[man >> 7][kind][view(man, at)]) * ((man & 0x80) == (mine & 0x80) ? 1 : -1);
  bool black = man & 0x80;
  at -= 0x24;
  key[0] = (byte)(key[0] + sign * noise[at + (black ? high_noise : low_noise)[kind]]);
  key[1] = (byte)(key[1] + sign * noise[at + (black ? low_noise : high_noise)[kind]]);
}

static void make(byte man, byte to) {
  work[MAKE]++;
  struct undo *u = &undo[ply];
  byte choice = man & 0x30, special = 0, spot = to, kind;
  man -= choice;
  kind = pieces[man + 16];
  byte from = pieces[man], taken = board[to];
  *u = (struct undo){man, from, 0, 0, passed, 0, checked, (byte)quiet, balance, {key[0], key[1]}};
  byte old = passed;
  passed = 0;
  quiet++;
  place(man, kind, from, -1);
  if (kind == PAWN) {
    quiet = 0;
    if (to == old) {
      spot = to - ahead;
      taken = board[spot];
      board[spot] = 0;
    } else if ((byte)(to - from) == (byte)(2 * ahead)) {
      passed = from + ahead;
    } else if ((to & 0xf0) == far_row) {
      static const byte kinds[4] = {QUEEN, ROOK, BISHOP, KNIGHT};
      special = 1;
      kind = pieces[man + 16] = kinds[choice >> 4];
    }
  } else if (kind == KING && (byte)(to - from + 2) % 4 == 0 && (to == (byte)(from + 2) || to == (byte)(from - 2))) {
    bool shorter = to == (byte)(from + 2);
    byte rook = man + (shorter ? 3 : 2), a = shorter ? to + 1 : to - 2, b = shorter ? to - 1 : to + 1;
    special = shorter ? 2 : 3;
    place(rook, ROOK, a, -1);
    place(rook, ROOK, b, 1);
    board[a] = 0;
    board[b] = rook;
    pieces[rook] = b;
  }
  if (taken) {
    quiet = 0;
    place(taken, pieces[taken + 16], spot, -1);
    pieces[taken] = 0;
  }
  place(man, kind, to, 1);
  board[from] = 0;
  board[to] = man;
  pieces[man] = to;
  pieces[man + 32]++;
  u->taken = taken;
  u->spot = spot;
  u->special = special;
}

static void unmake(void) {
  struct undo *u = &undo[ply];
  byte man = u->man, to = pieces[man];
  passed = u->old;
  checked = u->checked;
  quiet = u->quiet;
  balance = u->balance;
  memcpy(key, u->key, 2);
  board[to] = 0;
  board[u->from] = man;
  pieces[man] = u->from;
  pieces[man + 32]--;
  if (u->taken) {
    board[u->spot] = u->taken;
    pieces[u->taken] = u->spot;
  }
  if (u->special == 1) pieces[man + 16] = PAWN;
  if (u->special > 1) {
    bool shorter = u->special == 2;
    byte rook = man + (shorter ? 3 : 2), a = shorter ? to + 1 : to - 2, b = shorter ? to - 1 : to + 1;
    board[b] = 0;
    board[a] = rook;
    pieces[rook] = a;
  }
}

static bool exposed(void) {
  struct undo *u = &undo[ply];
  byte king = pieces[mine];
  if (checked || u->man == mine || u->spot != pieces[u->man]) return attacked(king);
  byte way = line[(byte)(u->from - king)], there;
  if (way < 8) return false;
  do {
    king += ways[way];
    there = board[king];
  } while (!there);
  if (!enemy(there)) return false;
  byte kind = pieces[there + 16];
  return kind >= 4 && way >= first_way[kind] && way <= last_way[kind];
}

static void enter(void) {
  flip();
  past[history++] = whole_key();
  ply++;
  checked = attacked(pieces[mine]);
}
static void leave(void) {
  ply--;
  history--;
  flip();
  unmake();
}

/* Write the position as text. */
static void describe(char *at) {
  int n = 0;
  static const char names[] = " pnkbrq";
  for (int rank = 7; rank >= 0; rank--) {
    int gap = 0;
    for (int file = 0; file < 8; file++) {
      byte man = board[square(file, rank)];
      if (!man) { gap++; continue; }
      if (gap) at[n++] = (char)('0' + gap), gap = 0;
      char c = names[pieces[man + 16]];
      at[n++] = man & 0x80 ? c : (char)(c - 32);
    }
    if (gap) at[n++] = (char)('0' + gap);
    at[n++] = rank ? '/' : ' ';
  }
  at[n++] = mine == 0x40 ? 'w' : 'b', at[n++] = ' ';
  int before = n;
  for (int b = 0; b < 2; b++)
    for (int j = 0; j < 2; j++) {
      byte base = (byte)(0x40 + 128 * b);
      if (!pieces[base + 32] && !pieces[base + 35 - j] && pieces[base + 3 - j]) at[n++] = b ? "kq"[j] : "KQ"[j];
    }
  if (n == before) at[n++] = '-';
  strcpy(at + n, " - 0 1");
}
static char root[128]; /* where this search began, for the sample */

static bool stopped;
static uint64_t visited;
static unsigned sampled; /* print one quiet leaf in this many */
static unsigned roll(unsigned n);

/* How much of the limit is used, in hundredths. The estimate of the time comes
 * from a fit to the FAST program, in microseconds for each kind of work. */
static double spent(void) {
  static const double cost[WORK] = {1359, 2233, 11456, 4645, 328, 9.7, 1779};
  double sum = s.values ? 870000 : 0; /* to prepare the values */
  if (!s.time) return (double)visited * 100 / s.nodes;
  work[VISIT] = visited;
  for (int i = 0; i < WORK; i++) sum += cost[i] * (double)work[i];
  return sum / 10 / s.time;
}

static bool repeated(void) {
  if (quiet < 4) return false;
  for (unsigned i = 4; i <= quiet && i < history; i += 2) {
    if (past[history - 1 - i] == whole_key()) return true;
  }
  return false;
}

static const byte rough[7] = {0, 20, 80, 255, 85, 125, 240};

static void order(unsigned floor, byte best_man, byte best_to, bool captures) {
  work[MOVE] += top - floor;
  for (unsigned i = floor; i < top; i++) {
    byte man = list_man[i], to = list_to[i], there = board[to];
    int n = 0;
    if (man == best_man && to == best_to)
      n = 255;
    else if (there)
      n = 60 + rough[pieces[there + 16]] / 2 + (rough[QUEEN] - rough[pieces[(man & 0xcf) + 16]]) / 16;
    else if (man & 0x30)
      n = 1;
    else if ((to & 0xf0) == far_row && pieces[man + 16] == PAWN)
      n = 200;
    else if (!captures && s.killer && ((killer_man[ply][0] == man && killer_to[ply][0] == to) || (killer_man[ply][1] == man && killer_to[ply][1] == to)))
      n = 59;
    else if (!captures) {
      byte kind = pieces[man + 16];
      n = 30 + worth[man >> 7][kind][view(man, to)] - worth[man >> 7][kind][view(man, pieces[man])];
      if (n < 2) n = 2;
      if (n > 58) n = 58;
    }
    list_score[i] = (byte)n;
  }
}

static void pick(unsigned floor) {
  unsigned best = top - 1;
  work[SCAN] += top - floor;
  for (unsigned i = floor; i < top; i++)
    if (list_score[i] > list_score[best]) best = i;
  byte a = list_man[best], b = list_to[best], c = list_score[best];
  top--;
  list_man[best] = list_man[top], list_to[best] = list_to[top], list_score[best] = list_score[top];
  list_man[top] = a, list_to[top] = b, list_score[top] = c;
}

/* Does the move at the top probably lose material, because a knight or more takes
 * a lesser man that is defended? Asking only when its turn comes saves time. */
static bool losing(void) {
  byte man = list_man[top], there = board[list_to[top]];
  /* 200 and more are a new queen and the best move of an earlier search. */
  if (!s.sink || list_score[top] < 60 || list_score[top] >= 200 || !there) return false;
  byte kind = pieces[(man & 0xcf) + 16];
  if (kind == KING || kind <= pieces[there + 16]) return false;
  work[DEFEND]++;
  return attacked(list_to[top]);
}

static int evaluate(void) {
  int n = balance + s.tempo;
  if (s.pair) {
    int side[2] = {0, 0};
    for (int k = 0; k < 2; k++)
      for (int i = 1; i < 16; i++) {
        byte man = (byte)(mine + 128 * k + i);
        if (pieces[man] && pieces[man + 16] == BISHOP) side[k]++;
      }
    n += s.pair * ((side[0] > 1) - (side[1] > 1));
  }
  return n;
}

static int captures(int alpha, int beta, int depth) {
  visited++;
  if (spent() > 100) stopped = true;
  if (stopped || ply >= PLIES - 1 || top >= FULL) return evaluate();
  bool all = checked && s.evade && depth > -s.evade * 2;
  int best = -MATE + (int)ply, stand = evaluate();
  if (!all) {
    best = stand;
    if (best >= beta) return best;
    if (best > alpha) alpha = best;
    if (depth <= -s.limit) return best;
  }
  unsigned floor = top;
  generate(!all);
  order(floor, 0, 0, !all);
  while (top > floor) {
    pick(floor);
    byte man = list_man[top], to = list_to[top], there = board[to];
    int gain = there ? worth[there >> 7][pieces[there + 16]][view(there, to)] : 30;
    if (!all) {
      if (s.delta && stand + gain + s.margin <= alpha && (to & 0xf0) != far_row) continue;
      if (s.losing && there) {
        int cost = rough[pieces[(man & 0xcf) + 16]];
        if (pieces[(man & 0xcf) + 16] != KING && cost > rough[pieces[there + 16]] + 10 && attacked(to)) continue;
      }
    }
    make(man, to);
    if (exposed()) {
      unmake();
      continue;
    }
    enter();
    top++;
    int n = -captures(-beta, -alpha, depth - 1);
    top--;
    leave();
    if (stopped) break;
    if (n > best) {
      best = n;
      if (n > alpha) alpha = n;
      if (n >= beta) break;
    }
  }
  top = floor;
  if (sampled && !stopped && best == stand && !checked && !passed && !roll(sampled)) {
    char at[128];
    describe(at);
    printf("%s|%s\n", at, root);
  }
  return best;
}

static byte root_man, root_to, new_man, new_to;

/* How many values the table gave, and how many of them were of another position. */
static unsigned long given, mistaken;
/* The men and the side to play. The key also leaves out a pawn that could be
 * taken in passing, which seldom changes a value. */
static uint32_t whole_position(void) {
  uint32_t n = mine;
  for (int i = 0x24; i < 0x9c; i++)
    if (board[i] != 0x10) n = (n ^ (board[i] ? pieces[board[i] + 16] + (board[i] & 128u) : 0)) * 16777619u;
  return n;
}

static int search(int alpha, int beta, int depth, bool passing) {
  if (ply && (repeated() || quiet >= 100)) return 0;
  if (checked && s.extend && depth < 20) depth++;
  if (depth <= 0) return captures(alpha, beta, 0);
  visited++;
  if (spent() > 100) stopped = true;
  if (stopped || ply >= PLIES - 1 || top >= FULL) return evaluate();
  byte best_man = 0, best_to = 0;
  uint16_t now = whole_key();
  entry *t = &table[now & (s.table ? s.table - 1 : 0)];
  int first = alpha;
  if (s.table) {
    if (t->key == now && t->bound && t->sum == (byte)balance) {
      best_man = t->man, best_to = t->to;
      if (ply && t->depth >= depth && t->score > -MATE / 2 && t->score < MATE / 2) {
        if (t->bound == 1 || (t->bound == 2 && t->score >= beta) || (t->bound == 3 && t->score <= alpha)) {
          given++;
          mistaken += t->truth != whole_position();
          return t->score;
        }
      }
    }
  }
  if (!ply && root_man) best_man = root_man, best_to = root_to;
  int stand = evaluate();
  if (s.null && passing && !checked && depth >= s.deepnull && stand >= beta && beta < MATE / 2) {
    bool men = false;
    for (int i = 1; i < 16; i++)
      if (pieces[mine + i] && pieces[mine + 16 + i] != PAWN) men = true;
    if (men) {
      byte old = passed;
      unsigned was = quiet;
      passed = 0;
      quiet = 0;
      undo[ply].checked = checked;
      flip();
      past[history++] = whole_key();
      ply++;
      int n = -search(-beta, -beta + 1, depth - 1 - 2 - (depth > 5), false);
      ply--;
      history--;
      flip();
      passed = old;
      quiet = was;
      checked = false;
      if (stopped) return 0;
      if (n >= beta) return beta;
    }
  }
  unsigned floor = top, tried = 0;
  int best = -MATE + (int)ply;
  byte good_man = 0, good_to = 0;
  bool was_checked = checked;
  generate(false);
  order(floor, best_man, best_to, false);
  while (top > floor) {
    pick(floor);
    if (losing()) {
      /* Good quiet moves come first. */
      list_score[top++] = 20;
      continue;
    }
    byte man = list_man[top], to = list_to[top], n_score = list_score[top];
    bool calm = n_score < 60;
    if (s.futile && calm && tried && !was_checked && depth <= 2 && best > -MATE / 2 && stand + (depth == 1 ? s.near : s.far) <= alpha) {
      int guess = stand + (depth == 1 ? s.near : s.far);
      if (guess > best) best = guess;
      continue;
    }
    make(man, to);
    if (exposed()) {
      unmake();
      continue;
    }
    tried++;
    /* If the time runs out at once, any legal move is better than none. */
    if (!ply && !root_man) root_man = man, root_to = to;
    enter();
    top++; /* the move itself stays in the list */
    int n;
    int less = s.reduce && calm && n_score != 59 && depth >= 3 && tried > (unsigned)s.late && !was_checked && !checked ? 1 + (tried > 12 && s.reduce > 1) : 0;
    if (tried == 1) {
      n = -search(-beta, -alpha, depth - 1, true);
    } else {
      n = -search(-alpha - 1, -alpha, depth - 1 - less, true);
      if (n > alpha && less && !stopped) n = -search(-alpha - 1, -alpha, depth - 1, true);
      if (n > alpha && n < beta && !stopped) n = -search(-beta, -alpha, depth - 1, true);
    }
    leave();
    top--;
    if (stopped) break;
    if (n > best) {
      best = n, good_man = man, good_to = to;
      if (!ply) new_man = man, new_to = to;
      if (n > alpha) alpha = n;
      if (n >= beta) {
        if (calm && !(killer_man[ply][0] == man && killer_to[ply][0] == to)) {
          killer_man[ply][1] = killer_man[ply][0], killer_to[ply][1] = killer_to[ply][0];
          killer_man[ply][0] = man, killer_to[ply][0] = to;
        }
        break;
      }
    }
  }
  top = floor;
  if (stopped) return best;
  if (!tried) return was_checked ? -MATE + (int)ply : 0;
  if (s.table && (t->key != now || depth >= t->depth || t->bound != 1)) {
    *t = (entry){now, (int16_t)best, good_man, good_to, (int8_t)depth, best >= beta ? 2 : best > first ? 1 : 3, (byte)balance, whole_position()};
  }
  return best;
}

static int reached;
/* Deepen until the budget runs out. A finished better move counts at once. */
static int think(void) {
  int score = 0;
  stopped = false, visited = 0;
  memset(work, 0, sizeof work);
  memset(killer_man, 0, sizeof killer_man);
  memset(table, 0, sizeof table);
  prepare();
  if (sampled) describe(root);
  balance = balance_now();
  ply = top = 0, root_man = 0;
  for (reached = 1; reached < 30; reached++) {
    new_man = 0;
    int n = search(-MATE, MATE, reached, true);
    if (new_man) root_man = new_man, root_to = new_to, score = n;
    if (stopped || abs(n) > MATE - 40 || spent() > (unsigned)s.half) break;
  }
  return score;
}

/* Positions in and out. */
static void setup(void) {
  uint32_t r = 1256;
  for (int i = 0; i < 224; i++) r = r * 1664525u + 1013904223u, noise[i] = (byte)(r >> 23);
  for (int kind = 1; kind < 7; kind++)
    for (int i = 0; i < 64; i++) {
      /* A queen on her best square must still fit a byte. */
      int king = kind == KING ? 60 * 13 : 0;
      early[kind][i] = (byte)(((middle_value[kind] + middle[kind][i] + king) * 3 + 6) / 13);
      late[kind][i] = (byte)(((end_value[kind] + ending[kind][i] + king) * 3 + 6) / 13);
    }
  for (int way = 0; way < 16; way++) {
    byte gap = 0;
    if (way < 8)
      line[ways[way]] = 1;
    else
      for (int i = 0; i < 7; i++) gap += ways[way], line[gap] = (byte)way;
  }
}

static bool load(const char *fen) {
  static const char names[] = " pnkbrq";
  char field[96], side, castle[8], ep[8];
  int clock = 0;
  if (sscanf(fen, "%95s %c %7s %7s %d", field, &side, castle, ep, &clock) < 4) return false;
  memset(pieces, 0, sizeof pieces);
  for (int i = 0; i < 256; i++) board[i] = i >> 4 >= 2 && i >> 4 <= 9 && (i & 15) >= 4 && (i & 15) <= 11 ? 0 : 0x10;
  byte next[2] = {1, 1};
  for (int k = 0; k < 2; k++)
    for (int j = 0; j < 2; j++) pieces[0x40 + 128 * k + 34 + j] = !strchr(castle, k ? "qk"[j] : "QK"[j]);
  int file = 0, rank = 7;
  for (char *c = field; *c; c++) {
    if (*c == '/') { file = 0, rank--; continue; }
    if (*c >= '1' && *c <= '8') { file += *c - '0'; continue; }
    int black = *c >= 'a', kind = (int)(strchr(names, *c | 32) - names);
    byte slot, base = (byte)(0x40 + 128 * black), at = square(file, rank);
    if (kind == KING) slot = 0;
    else if (kind == ROOK && rank == (black ? 7 : 0) && file == 0 && !pieces[base + 34]) slot = 2;
    else if (kind == ROOK && rank == (black ? 7 : 0) && file == 7 && !pieces[base + 35]) slot = 3;
    else {
      /* Slots 2 and 3 are kept for rooks that may still castle. */
      while (next[black] < 4 && next[black] > 1 && !pieces[base + 32 + next[black]]) next[black]++;
      slot = next[black]++;
    }
    board[at] = base + slot;
    pieces[base + slot] = at;
    pieces[base + slot + 16] = (byte)kind;
    file++;
  }
  mine = 0x40, bias = 0, ahead = 16, home = 0x30, far_row = 0x90, key[0] = key[1] = 0;
  passed = ep[0] == '-' ? 0 : square(ep[0] - 'a', ep[1] - '1');
  for (int k = 0; k < 2; k++)
    for (int i = 0; i < 16; i++) {
      byte man = (byte)(0x40 + 128 * k + i);
      if (pieces[man]) place(man, pieces[man + 16], pieces[man], 1);
    }
  if (side == 'b') flip();
  quiet = clock < 0 ? 0 : clock > 200 ? 200 : (unsigned)clock;
  ply = top = history = 0;
  past[history++] = whole_key();
  if (quiet) quiet = 0; /* the earlier positions are unknown */
  checked = attacked(pieces[mine]);
  return true;
}

static void name(byte man, byte to, char *out) {
  byte from = pieces[man & 0xcf];
  int n = sprintf(out, "%c%c%c%c", 'a' + (from & 15) - 4, '1' + (from >> 4) - 2, 'a' + (to & 15) - 4, '1' + (to >> 4) - 2);
  if (pieces[(man & 0xcf) + 16] == PAWN && (to & 0xf0) == far_row) sprintf(out + n, "%c", "qrbn"[man >> 4 & 3]);
}

/* Play a move for good. */
static void commit(byte man, byte to) {
  ply = 0;
  make(man, to);
  flip();
  checked = attacked(pieces[mine]);
  if (!quiet) history = 0;
  if (history >= 500) history = 0;
  past[history++] = whole_key();
}

static bool legal(byte man, byte to) {
  make(man, to);
  bool good = !exposed();
  unmake();
  return good;
}

static bool follow(const char *text) {
  char found[8];
  top = 0;
  generate(false);
  for (unsigned i = 0; i < top; i++) {
    name(list_man[i], list_to[i], found);
    if (!strcmp(found, text)) {
      commit(list_man[i], list_to[i]);
      return true;
    }
  }
  return false;
}

static unsigned choices(void) {
  unsigned n = 0;
  top = 0, ply = 0;
  generate(false);
  for (unsigned i = 0, all = top; i < all; i++)
    if (legal(list_man[i], list_to[i])) list_man[n] = list_man[i], list_to[n++] = list_to[i];
  top = 0;
  return n;
}

static uint32_t dice = 1;
static unsigned roll(unsigned n) {
  dice = dice * 1664525u + 1013904223u;
  return (dice >> 8) % n;
}

/* Result for A: 2 won, 1 drawn, 0 lost. */
static int game(const settings *a, const settings *b, const char *fen, bool a_white, uint64_t *depths, uint64_t *moves) {
  load(fen);
  for (int n = 0; n < 400; n++) {
    bool a_plays = (mine == 0x40) == a_white;
    if (!choices()) return checked ? (a_plays ? 0 : 2) : 1;
    if (quiet >= 100) return 1;
    unsigned same = 0;
    for (unsigned i = 0; i < history; i++) same += past[i] == whole_key();
    if (same >= 3) return 1;
    s = a_plays ? *a : *b;
    int score = think();
    depths[!a_plays] += (unsigned)reached, moves[!a_plays]++;
    /* Settle games that are over, to save time. */
    if (abs(score) > 400 && n > 60 && abs(score) < MATE / 2) return (score > 0) == a_plays ? 2 : 0;
    byte man = root_man, to = root_to;
    commit(man, to);
  }
  return 1;
}

static void opening(char *fen) {
  static const char start[] = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
  strcpy(fen, start);
  char moves[8][8];
  for (;;) {
    int n = 0;
    load(start);
    s = standard;
    prepare();
    balance = balance_now();
    for (; n < 8; n++) {
      unsigned c = choices();
      if (!c) break;
      unsigned i = roll(c);
      name(list_man[i], list_to[i], moves[n]);
      commit(list_man[i], list_to[i]);
    }
    if (n == 8 && !checked && abs(think()) < 30) break;
  }
  strcat(fen, "|");
  for (int i = 0; i < 8; i++) strcat(fen, moves[i]), strcat(fen, " ");
}

int main(int argc, char **argv) {
  char text[8192];
  setup();
  s = standard;
  if (argc < 2) return 2;
  if (!strcmp(argv[1], "pesto")) {
    for (int i = 0; i < 768; i++) printf("%d\n", (i < 384 ? early : late)[1 + i / 64 % 6][i % 64]);
    return 0;
  }
  if (!strcmp(argv[1], "tables")) {
    if (argc > 2) set(&s, argv[2]);
    puts("// \xc2\xa9 LLM, Danila Sukharev, 2026. Modern program. https://github.com/ddanila/iskra-1256");
    puts("// Written by python3 -m tools.chess_search tables. Do not edit.");
    puts("// tools/chess_tune.py fitted them to judged positions of the program's own games,");
    puts("// beginning with PeSTO by Ronald Friederich. prepare_values explains each table.");
#define WRITE(name, from, count, add) \
  printf("table %s = ", name); \
  for (int i = 0; i < count; i++) printf("%d%s", from[i] + add, i == count - 1 ? "\n" : i % 16 == 15 ? ",\n    " : ", ");
    puts("// Pawn, knight, king, bishop, rook and queen on files a to d, a8 first.");
    WRITE("early", squares, 192, 0)
    WRITE("late", (squares + 192), 192, 0)
    puts("// Weights by the distance to pawns and kings, and which of these matter.");
    WRITE("anchors", anchors, 6, 0)
    WRITE("relative", relative, 312, 0)
    puts("// Passed pawns by row, and by the distance of the other king and their own.");
    WRITE("passed_row", passed_row, 6, 0)
    WRITE("passed_king", passed_king, 2, 0)
    printf("// Random bytes for the keys of positions.\ntable noise = ");
    for (int i = 0; i < 224; i++) printf("%d%s", noise[i], i == 223 ? "\n" : i % 16 == 15 ? ",\n    " : ", ");
    return 0;
  }
  if (!strcmp(argv[1], "count")) {
    while (fgets(text, sizeof text, stdin)) {
      load(text);
      checked = attacked(pieces[mine]);
      generate(false);
      unsigned good = 0;
      while (top) {
        top--;
        make(list_man[top], list_to[top]);
        good += !exposed();
        unmake();
      }
      printf("%u\n", good);
    }
    return 0;
  }
  if (!strcmp(argv[1], "play") || !strcmp(argv[1], "list")) {
    bool list = argv[1][0] == 'l';
    for (int i = 2; i < argc; i++) set(&s, argv[i]);
    while (fgets(text, sizeof text, stdin)) {
      char *fen = text, *moves = strchr(text, '|'), out[8];
      if (moves) *moves++ = 0;
      load(fen);
      for (char *m = moves ? strtok(moves, " \n") : NULL; m; m = strtok(NULL, " \n"))
        if (!follow(m)) { fprintf(stderr, "illegal %s\n", m); return 1; }
      if (list) {
        top = 0;
        checked = attacked(pieces[mine]);
        generate(false);
        for (unsigned i = 0; i < top; i++) name(list_man[i], list_to[i], out), printf("%s ", out);
        top = 0;
        puts("");
        fflush(stdout);
        continue;
      }
      int score = think();
      name(root_man, root_to, out);
      printf("%s %d %d %llu", root_man ? out : "none", score, reached, (unsigned long long)visited);
      for (int i = MAKE; i < WORK; i++) printf(" %llu", (unsigned long long)work[i]);
      printf(" %lu %lu\n", given, mistaken);
      fflush(stdout);
    }
    return 0;
  }
  if (!strcmp(argv[1], "sample") && argc > 3) {
    dice = (uint32_t)atoi(argv[3]) * 7919u + 1;
    settings own = standard;
    for (int i = 4; i < argc; i++) set(&own, argv[i]);
    for (int i = atoi(argv[2]); i > 0; i--) {
      uint64_t none[2] = {0, 0};
      char fen[256];
      sampled = 0;
      opening(fen);
      sampled = 500;
      *strchr(fen, '|') = 0;
      char *moves = fen + strlen(fen) + 1;
      load(fen);
      for (char *m = strtok(moves, " "); m; m = strtok(NULL, " ")) follow(m);
      describe(fen);
      game(&own, &own, fen, true, none, none);
    }
    return 0;
  }
  if (!strcmp(argv[1], "match") && argc > 3) {
    int pairs = atoi(argv[2]), result[3] = {0, 0, 0};
    uint64_t depths[2] = {0, 0}, moves[2] = {0, 0};
    dice = (uint32_t)atoi(argv[3]) * 7919u + 1;
    settings side[2] = {standard, standard};
    int k = 0;
    for (int i = 4; i < argc; i++) {
      if (!strcmp(argv[i], "vs")) k = 1;
      else set(&side[k], argv[i]);
    }
    for (int i = 0; i < pairs; i++) {
      char fen[256], copy[256];
      opening(fen);
      for (int white = 0; white < 2; white++) {
        strcpy(copy, fen);
        char *list = strchr(copy, '|');
        *list++ = 0;
        load(copy);
        for (char *m = strtok(list, " "); m; m = strtok(NULL, " ")) follow(m);
        /* Hand the position over as text so that both games start alike. */
        char at[128];
        describe(at);
        result[game(&side[0], &side[1], at, white, depths, moves)]++;
      }
    }
    printf("%d %d %d %.2f %.2f\n", result[2], result[1], result[0], (double)depths[0] / (double)moves[0], (double)depths[1] / (double)moves[1]);
    return 0;
  }
  return 2;
}
