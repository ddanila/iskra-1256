# When does each control signal fire?

Tables 2 and 3 of [3.030.002 ТО](logic-unit.md), printed pp. 14–17
(scans 8–9), give the condition for every strobe of the two control
boards. They settle several points that the circuit trials had to assume.
They state the design. No signal here was measured on a board.

## What the tables settle

| Point | Answer | Rows |
|---|---|---|
| Accumulator at Reset | Cleared. НУ, ОС and R write РгСМ while the ALU is in its initial state. §§5.7–5.9 say the same | 2.21, table 5 row 1 |
| Carries at Reset | No condition writes ω1 or ω2, so the manual gives them no initial value | 2.22–2.26 |
| RAM page register РгСО | Only УСМ writes it. Reset leaves it alone and its value after power is undefined | 2.13 |
| Consumer of a RAM read | РгИО drives the bus and РгСМ takes it at t1 while ТгЧт is set. The carries are written with it | 3.1, 3.5, 2.22 |
| Accumulator after a store | Written with the idle ALU function whenever РгСМ drives the bus, which clears it. The carries keep their values | 2.21, 2.22 |
| ±К | Writes both РгСМ and the carries at I.t1. The code holds К − 1 and the operation uses К, by appendix 1 §1.5 | 3.1, 2.22 |
| ±К↑ | The store starts at I.t3. No condition reloads СчАО, so it uses the retained cell on page zero | 3.8, 3.29 |
| Indirect access | The pointer enters СчАО at II.t1 and the access starts at II.t3 | 3.29, 3.8 |
| Width of a store | A whole byte unless МА or СА clears one half selector. $F0–$F7 are ↑А and write a byte | 3.26–3.28 |
| $C0 | ↑В0, a store of the accumulator at $20 | Table 12 |
| Short RAM addresses | A cells are octal 30–37 ($18–$1F), В cells 40–57 ($20–$2F), so the fixed upper bits are known | Table 6, appendix 1 §1.1 |
| УСП | Changes only the page trigger. It is set from the complement of bit 6 of РгСП, not from its own state | 2.30, §6.6.5 |
| ПК and ТАБ | СчАП drives the bus at I.t1. The accumulator passes through РгИО on its way back to СчАП | 3.16, 2.7, 3.5, 2.16 |
| Decimal correction | Enters РгСМ and the carries at IV.t2. The input of ω2 is the high carry or the correction condition of the high digit | 3.1, 2.22, §6.5.6 |
| Decimal loops and СчАО | ЦСЛ and ЦВЧ load СчАО at I.t2 and then decrement both of its halves | 3.29, 3.4 |

## Where a store lands after a decimal loop

A ±К↑ straight after ЦСЛ or ЦВЧ does not reach the cell used before the
loop. The loop itself runs on СчАО, so it leaves its own address there:

    address = ((c & 8) | 7) << 4 | (7 − (c & 7))

Here c is the accumulator before the loop. The result is $70–$77 with РгО2
and $F0–$F7 with РгО1. For example, 24 43 35 5C with $0F in cell $43 writes
$F0 and leaves $43 alone.

| Step | Evidence |
|---|---|
| The low half of РгСМ is loaded into bits 5–8 of СчАО | Table 3 rows 20 and 29. П3 D34 and D35 input 4 |
| Bits 1–4 start at zero | П3 D32 and D33 have no wire on input 4 and an open К155 input reads high on this inverted bus. Appendix 1 §1.10 requires it too, since the result always starts at byte 0 of РгС |
| Bits 5–8 select the operand byte, bits 1–4 the РгС byte | П2 D5–D8 |
| Both halves step once between bytes | Table 3 row 4. П5 D20.4, an AND of ТгЦ and inverted ТгР in both revisions, goes out on 130. The same named signal enters П2 on 130 and drives pin 4 of D21 and D22 |
| There is no step after the last byte | ТгЦ clears at IV.t2 while ТгР stays set until the next instruction |
| Nothing else restores the counter | The reset pins 14 of D21 and D22 are tied to common |

П2 is drawn in one revision only. This is a reading of the drawings and the
manual, not a measurement. The models followed the older cell until
December 2026. `make decimal-address` compares the circuit model with
the fast core for every offset, rounding bit and К store.

The stock firmware never depends on this. Every path from the decimal
instructions of П7 and the trainer addresses another cell before its next
±К↑. A custom program should do the same.

## Table 2, control board 1

The symbol ¬ stands for a printed overbar in a condition. Overbars on signal
names, which mark an active-low output, are omitted.
Roman numerals number the cycle and t1–t3 the phase.

| # | Signal | Condition |
|---|---|---|
| 1 | ЦИКЛ I | УСП ∨ УСМ ∨ ВВ ∨ Опрос ∨ Вызов ∨ Обмен ∨ грА ∨ грК ∨ гр±А ∨ грВ |
| 2 | РгСМ→М | (грА↑ ∨ В↑ ∨ гр±К↑)∧I.t2 ∨ (гр(А)↑ ∨ Я↑)∧II.t2 ∨ IV.t2 ∨ (Обмен ∨ Вызов ∨ УСМ)∧I.t1 ∨ ПК∧II.t1 ∨ ТАБ∧I.t2 |
| 3 | Запись в РгСП | ВВ∧I.t3 ∨ ПВ∧II.t2 ∨ ПК∧III.t2 ∨ запись со стенда |
| 4 | −1 в СчАСтек | ВВ∧I.t3 |
| 5 | МС ВВ→М | Вызов∧I.t2 |
| 6 | Уст Тг ПЗУ | t3∧¬ВВ∧¬ТАБ |
| 7 | М→РгИО | [ТАБ∧I.t2 ∨ ПК∧II.t1 ∨ (2р АКМ БлО ∧ Уст Тг Обр)]∧f0 |
| 8 | Уст Тг доступа | Запрос доступа∧I.t2∧¬Вызов |
| 9 | Сброс Тг доступа | ¬Запрос доступа∧Вызов |
| 10 | Уст Тг гр(А) II | грА∧II.t1 |
| 11 | Сброс Тг гр(А) II | I.t2 |
| 12 | +1 в СчАСтек | ПВ∧I.t1∧fc |
| 13 | Запись в РгСО | УСМ∧I.t2∧f0 |
| 14 | Уст ТгР | III.t2 |
| 15 | Сброс ТгР | I.t2 ∨ II.t2 |
| 16 | Запись в СчАП | ВВ∧I.t2 ∨ ТАБ∧I.t3 ∨ (ПК ∨ ТАБ)∧II.t2 ∨ ПК∧III.t1 ∨ (ПВ ∨ БП ∨ УП выполняется)∧II.t1 |
| 17 | Коррекция→М | ЦВЧ∧II.t1 ∨ IV.t1 |
| 18 | Уст Тгω0 | ЦВЧ∧III.t1 ∨ IV.t3∧ТгЦ∧Тгω2 ∨ t3∧знак(−) ∨ [ПК ∨ грК?(−К ∨ −К↑) ∨ 8р РгСМ∧ЦВЧ ∨ 8р РгСМ∧ЦСЛ]∧I.t2 |
| 19 | Сброс Тгω0 | I.t1 ∨ III.t2 |
| 20 | РгСМ+М | (М→РгСМ)∧¬знак(−)∧¬(логич. опер.∧II.t1) |
| 21 | Запись в РгСМ | (НУ ∨ ОС ∨ R) ∨ УП∧II.t2 ∨ 2р АКМ БлО ∨ (М→РгСМ) |
| 22 | Запись в Тгω | М→РгСМ |
| 23 | Уст Тгω2 | ¬ТгЦ∧¬8р СчАО∧Тгω1∧IV.t3 ∨ запрос ВВ∧Опрос∧I.t3 |
| 24 | Сброс Тгω2 | Опрос∧I.t2 ∨ ¬Тгω1∧¬ТгЦ∧¬8р СчАО∧IV.t3 |
| 25 | Уст Тгω1 | Вызов∧Ответ ВВ∧I.t3 |
| 26 | Сброс Тгω1 | Вызов∧I.t2 |
| 27 | −Коррекция | ЦВЧ∧II.t2 |
| 28 | РгСМ−М | знак(−)∧(М→РгСМ) |
| 29 | +1 в СчАП | I.t1∧f0 ∨ I.t3∧ВВ ∨ [грЯ ∨ ТАБ ∨ +С ∨ УП не выполняется ∨ логич. опер.]∧II.t2 |
| 30 | +1 в ТгУСП | УСП∧I.t2 |

## Table 3, control board 2

Row 3 is blank in the original.

| # | Signal | Condition |
|---|---|---|
| 1 | М→РгСМ | ТгЧт∧t1∧II.t1? ∨ (ПК ∨ грК)∧I.t1 ∨ [(∧, ∨, ДС) ∨ +С ∨ ТАБ]∧II.t1 ∨ ЦВЧ∧II.t2 ∨ (Обмен, Вызов)∧I.t3 ∨ IV.t2 |
| 2 | Уст ТгЦ | (ЦСЛ ∨ ЦВЧ)∧III.t3 |
| 4 | −1 в 1, 5р СчАО | ТгЦ∧¬ТгР |
| 5 | РгИО→М | Уст Тг обр∧¬Тг Зап∧Тг Ст∧Тг Мл ∨ ТАБ∧II.t1 ∨ ПК∧III.t1 |
| 6 | РгИО мл→М | Уст Тг обр∧Тг Зап∧¬Тг Ст |
| 7 | РгИО ст→М | Уст Тг обр∧Тг Зап∧¬Тг Мл |
| 8 | Уст Тг обр | (грА ∨ грВ ∨ гр±К↑)∧I.t3 ∨ [гр±(А) ∨ гр(А)↑ ∨ грЯ ∨ ЦСЛ ∨ ЦВЧ]∧II.t3 ∨ IV.t3 ∨ (ЦСЛ ∨ ЦВЧ)∧III.t3 |
| 9 | Уст Тг обр f0 | Уст Тг обр∧f0 |
| 10 | Гр А↑ | А↑ ∨ МА↑ ∨ СА↑ |
| 11 | Гр ±К↑ | +К↑ ∨ −К↑ |
| 12 | Сброс Тг Зп | t2 ∨ (НУ ∨ R ∨ ОС) |
| 13 | Уст Тг Зп | (8р∧7р∧¬грК)∧t3, bits of РгМ, with an overbar on 8р |
| 14 | Знак(−) | Тг Зн ∨ (−К ∨ −К↑)∧I.t2 ∨ ЦВЧ∧(II.t2 ∨ III.t1) |
| 15 | Гр К | −К ∨ +К ∨ +К↑ ∨ −К↑ |
| 16 | СчАП→М | (ПК ∨ ТАБ)∧I.t1 |
| 17 | Уст Тг Чт | Уст Тг обр∧Тг Зап |
| 18 | Сброс Тг Чт | t2 ∨ (НУ ∨ ОС ∨ R) |
| 19 | РгИВВ→М | Обмен∧I.t2 |
| 20 | РгСМ мл→М ст | ↑СА∧I.t2 ∨ ↑С(А)∧II.t2 ∨ (ЦСЛ ∨ ЦВЧ)∧I.t1 |
| 21 | гр А | ±А ∨ ±СА ∨ ±МА ∨ А↑ ∨ СА↑ ∨ МА↑ ∨ гр±(А) ∨ гр(А)↑ |
| 22 | гр В | ±В ∨ В↑ |
| 23 | гр ±А | +А ∨ −А ∨ +СА ∨ −СА ∨ +МА ∨ −МА |
| 24 | Запись в стек | (I.t2 ∨ I.t3)∧fc∧ПВ |
| 25 | Сброс Тг ПЗУ | t2 ∨ (НУ ∨ R ∨ ОС) |
| 26 | Тг Ст в 0 | (±МА ∨ МА↑)∧I.t3 ∨ [+М(А) ∨ М(А)↑]∧II.t3 |
| 27 | Тг Мл в 0 | (±СА ∨ ↑СА)∧I.t3 ∨ [+С(А) ∨ С(А)↑]∧II.t3 |
| 28 | Тг Ст, Тг Мл в 1 | I.t2 ∨ (НУ ∨ R ∨ ОС) |
| 29 | Запись в СчАО | (ЦСЛ ∨ ЦВЧ ∨ грА ∨ грВ)∧I.t2∧f0 ∨ [гр±(А) ∨ гр(А)↑ ∨ грЯ]∧II.t1∧fc |

## Doubtful readings

Check these against the scan before relying on them alone.

- **2.17** prints ЦВ4. We read ЦВЧ.
- **2.18** has an unclear mark after грК.
- **3.1** has an overbar between two lines. It may belong to either II.t1.
- **3.5–3.7 and 3.17** seem to disagree on the polarity of Тг Зап. A read
  would be expected to have it clear in all four.
- **3.13** has an overbar over 8р. A store has both bits set in table 12.
- **3.25** starts with a dash and has an overbar on the Reset group.
- **3.29** prints ∧ between ЦВЧ and грА. That condition can never hold,
  so we read ∨.
