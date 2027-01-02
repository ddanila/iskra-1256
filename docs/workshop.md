# Искра 1256 magazine workshop

[Open the workshop](https://ddanila.github.io/dac/iskra-workshop.html#raya). Pick an exercise, run its sample, then change one field and compare the trace. The [source register](ino.md) identifies the original authors and the smaller examples in the school lab. The [attribution rules](attribution.md) also apply to these experiments.

## What survives

The text of ТЕСТ and ЗВЕЗДА in [printedTest](../tools/ino.mjs) is transcribed from М. Алексеев and Т. Алексеева, Информатика и образование 1988 № 2, p. 69. The editor starts with this text. Save edits separately as variants. The [interpreter](../tools/magazine/languages.mjs) reconstructs behavior from pp. 67–69. No ГРУША interpreter source or cassette layout was recovered. Numeric copy-in and copy-out through variable arguments, floating-point arithmetic and the trace display are modern choices.

Start a РАЯ procedure with АЛГ and a name, enclose statements in НАЧ and КОН, and use one statement per line. Try changing the call from nine rays to one. The example then returns 999 in B. The editor accepts local Latin letters, up to ten arguments, nested calls without recursion, ЕСЛИ … ТО, ИНАЧЕ, ВСЕ and ПОКА … НЦ through КЦ. The trace stops after 3,000 steps. The unedited example draws 18 strokes.

С. З. Свердлов, МПСС 1988 № 2, p. 21, describes a Д3-28 style BASIC. The numeric BASIC exercise is new code. Try entering the following with input 3 to print 3, 2 and 1. Its GOSUB stack, FOR loops, numeric functions and 10,000-step limit describe this browser implementation. Dialect compatibility remains unverified.

```basic
10 INPUT X
20 FOR I=X TO 1 STEP -1
30 PRINT I
40 NEXT I
50 END
```

## New classroom programs

All [classroom code](../tools/magazine/classroom.mjs), input formats, datasets and equations below are modern. The reports supply the activities and constraints. References are to Информатика и образование unless marked МПСС.

| Exercise | Source | Experiment |
|---|---|---|
| Лунолет-2 and Орбитальная станция | О. Туманова and Л. Лихачева, 1986 № 3, pp. 85–87, on work by А. Забалуев and Г. Лукьянчиков | Apply two-axis impulses to change an orbit or rendezvous. Units and integration rules are invented. |
| Ход ферзей and Счастливые билеты | Same report, titles only | Try eight safe squares or find the next balanced six-digit number. The rules are our interpretation. |
| КАСМОН | В. Левадный, 1987 № 1, p. 104 | Enter one anonymous token per line followed by up to 67 responses. Use 0 and 1 for the buttons and a dash for a blank. One group holds 20 tokens. The division of work between the 1256 and 226 is unknown. |
| Answer checking | В. Горбунов, 1990 № 4, pp. 45–49 | Compare a response of up to 255 characters with alternative word models. Inspect the mask, omissions and length warning. |
| ИНПО-86 | Е. Большаков, Н. Перцовский and А. Трушников, 1991 № 3, p. 41 | Use semicolon-separated records. Mark numeric headings with #. Try AREA=W*H, filter W>=2&H>4, sort by -AREA and project name,AREA. The vertical bar joins alternative filters. |
| Drawing office | С. А. Михайлов, МПСС 1988 № 4, pp. 69–70 | Fill an A3, A4 or A5 sheet and compare first and later title blocks. The generic pen commands and SVG use modern coordinates. See the [П8 and П9 discrepancy](ino.md#drawing-office). |

The checker greedily consumes the first matching unused word. Separate operators with spaces. A space or `>` imposes order, `+` requires the next word, `=` allows either immediate neighbour and `&` drops ordering. Try `син* + м?р !нет || море`. A single bar retains consumed words between alternatives and a double bar restores them. The threshold, length factor and compact notation are workshop controls.

## Repeat the checks

From the repository root run `node --test tools/ino.test.mjs tools/mpss.test.mjs tools/magazine/*.test.mjs`. These checks exercise the host models separately from the native П7 tests.
