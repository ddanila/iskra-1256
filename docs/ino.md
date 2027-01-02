# Искра in Информатика и образование and МПСС

[Open the school lab](https://ddanila.github.io/dac/iskra-school.html) to follow the worked examples. The magazine gives rare evidence of what pupils actually did with the machines. Its authors use different terms for the built-in language, including ЯМБ and a Russian version of BASIC. The replays use П7.

The [magazine workshop](workshop.md) adds editable languages, full group polling, more answer operators, arbitrary record schemas, orbital exercises and populated drawings. The examples below describe the original school lab.

## Which code is historical?

The original РАЯ text of ТЕСТ and ЗВЕЗДА is transcribed from p. 69. The trace player is modern. The [П7 listings](../examples/ino) follow the [attribution policy](attribution.md#magazine-lessons).

| П7 program | Origin |
|---|---|
| Лунолет-1, КАСМОН, ИНПО-86 | Modern implementations based on descriptions. The authors of those articles supplied the context. |
| ГРУША, ЯМБ, Лотерея | Adaptations of published algorithms. The П7 register choices, test inputs and measurement code are modern. |

## Reading the evidence

References below give issue and printed page, or a one-based scan when covers or inserts interrupt pagination. Search covered the available 1986–95 issues, БК supplements, incomplete 2008 № 3 and extracted text from 2010–24 PDFs. The search used Russian and English OCR, inflected names, split words, model numbers and common substitutions such as 125б and 22б. Duplicate editions, indexes and contents entries count once. OCR can miss names, especially in tables and split columns. The archive has gaps.

[П7 exercises](../tools/ino.py) use keyboard input on the 4 KiB model. Run
`make circuit-library-tools && python3 -m tools.ino` to compare functional and edge traces and save the inputs and results in `build/literature/ino.json`. [The browser models](../tools/ino.mjs) implement the worked examples separately. Run `node --test tools/ino.test.mjs tools/mpss.test.mjs` to check the published results. No interpreter tape, classroom database, patient record or firmware image comes from these articles.

## Ukhta

1986 № 3, pp. 85–87 (scans 44–45). О. Туманова, Л. Лихачева, «Иначе бы мы к вам не пришли…». Over twenty 1256s served three classrooms. Pupils inspected cassette games before writing their own. The account names hockey, tennis, football, minefield, sea battle and reversi, a careers questionnaire, school tests, Лунолет-1 and -2, Орбитальная станция, Ход ферзей and Счастливые билеты. Only the vertical manoeuvre theme comes from А. Забалуев’s Лунолет-1. Our discrete model starts ten units up at rest. Thrust 0, 2, 4 against a constant 2 ends six units up at rest.

## KASMON

1987 № 1, p. 104. В. Левадный, «Компьютеры в медицине». Latvia’s КАСМОН used the 1256 and 226, with subsequent processing on ДВК-2М. The description includes tokens, two buttons per participant and a shared display. Eight groups of twenty answering 67 questions give 10,720 answer slots per shift. The exercise only counts capacity. The division of work between the two Искра models is unspecified.

## Miass

1988 № 2, pp. 67–69 (scans 69–71). М. Алексеев, Т. Алексеева, «Реализация Е-практикума на „Искре-1256“». Seven machines went to schools 10 and 18 in 1986. ГРУША means «графика учебная школьная». The School 18 menu dated 23.09.86 describes a classroom environment with tape records, editing, trace and printing. The authors report about 1,100 host statements, 16K minimum and about two minutes to load. РАЯ permitted 200 statements, ten parameters, local Latin letters, nested calls and no recursion.

The BASIC graphics fragments above the title belong to the preceding article. Page 69 supplies a РАЯ program and the **end** of its trace. The lab follows that fixed program, including the caller’s B and the callee’s D. The initial heading is up and turns are degrees. The pen approaches the centre with ink off. Nine pairs of 30 mm strokes turn by a net −40° each. D becomes 999 when the guard fails. Only the final 19 trace entries can be checked against print. Line 19 (КЦ) appears even after line 13 returns false. Earlier trace events, the initial pen state and the off-page park representation are interpretations.

The independent П7 translation starts at the centre, converts degrees to radians and prints heading and displacement. Its final Y of 0.0000010 mm measures arithmetic rounding. It says nothing about mechanical precision.

1989 № 4, pp. 76–77. The same authors in «Доработка КУВТ „Агат“» describe two Robotron 1154 (DARO-1154) printers taken from 1256 kits, with interface boards and BASIC, Школьница and graphics drivers. Н-306 and ПДП-4 plotter connections were planned. Keep those names as hardware leads. The report gives no pinout. Their 1991 № 3 notice on p. 42 concerns Агат.

## СИМВОЛ

1989 № 1, pp. 66–70. В. Манзюра, Д. Шмелев, «Система для учебного моделирования языковых явлений». The 1256 system processed up to 30 words together, 20 classes of up to 31 characters and 120 ordered formulas. The lab preserves classes on either side of a replacement and applies each rule once from left to right. The printed tables test suffixes, first-person forms and historical infinitives. In the last table the dash itself belongs to class J. Omitting it leaves стоI-еть instead of стоять. The model uses # for a boundary, I for the printed glide and a typographic apostrophe for the hard sign. Tape storage and overlapping matches remain unverified.

**Follow-ups in Информатика и образование.** В. Манзюра and Д. Шмелев, «Моделирование правил орфографии», 1990 № 3, pp. 11–15, explicitly return to СИМВОЛ. The [rule sets](../tools/ino.mjs) use lowercase for the tables on pp. 14–15. A star replaces the missing letter dot and A/B stand for the two class signs in М4. Compare М6 with М7. One supplies a missing soft sign in кухон?, the other derives кухонь directly from кухня. Tests compare all final rows. The intermediate steps are generated.

В. Манзюра, «Компьютер и ударение», 1990 № 5, pp. 102–106, demonstrates a mistake worth replaying. On p. 103 the exception регент receives another accent when the general rule fires. On p. 104 an asterisk protects the exception until the final deletion. Rule 6 on p. 105 deliberately shows both marks in килогра′ммоме′тр. The -лог model uses a modern encoding of the decision tree with a short list of inanimate words. Пролог means the introduction here. The -аж exercise gives examples only, so the lab uses exact word pairs. The follow-ups establish the software connection. Only the earlier article identifies the hardware.

## Answer checking

1990 № 4, pp. 45–49. В. Горбунов, «Сравнение текстов по моделям позиций слов». Trials at the Bashkir pedagogical institute used the 1256 and Yamaha in 1987–89. The three printed responses exercise a simplified stem checker. It consumes words, credits one match per alternatives group and subtracts forbidden matches down to zero. The article also describes relative positions, adjacency, masked text restoration, disjunctive models and excess length. Those operators are outside this scorer.

## INPO

1991 № 3, p. 41 (scan 42). Е. Большаков, Н. Перцовский, А. Трушников, «Учебная система управления базами данных». Ukhta’s ИНПО-86 used the 1256 language. ИНП-90 was the Atari BASIC counterpart. The authors describe 64K, external storage including tape, definition and editing of records, compound selection, alphabetic and numeric sorting, column statistics, calculated fields, projection and printing. The sample worksheet uses a fixed construction schema, editable records, one threshold and two sort orders. The П7 lesson calculates areas of 12, 16 and 20 and prints their sum, mean and RMS.

## Minimum

1994 № 1, pp. 86–89. А. А. Самбиев, «Минимизация программ». Figure 3 uses illustrative variable names that ЯМБ cannot accept. Assign a through i to А00 through А08 and supply the true target М01 from the diagram. Moving the shared sum before the branch and quotient after it saves two statements. Both replays use the same eight-statement body. Equality takes the division path.

### Minimum-equal

[Repeat the boundary case](https://ddanila.github.io/dac/iskra-1256.html?program=history-minimum-equal) with a and b both 3. The diagram and the pseudocode on p. 86 agree. The later BASIC tips concern other dialects.

## Микропроцессорные средства и системы

Two printed П7 fragments already have emulator tests. Compare the [ship crane drive](compatibility.md#ship-crane-drive-1985) in 1985 № 4, pp. 83–85 (scan 90, figure 2) with [two-channel acquisition](compatibility.md#two-channel-acquisition-1988) in 1988 № 1, pp. 62–63 (scans 68–69). The first omits setup for the output cells. The second has a modern caller around the printed subroutine. Neither exercise includes the physical converters.

An apparent ЯМБ lead belongs to a different branch. М. Б. Ярошевская, «Персональная ЭВМ “Искра 1030.11”», 1986 № 4, p. 24 (scan 26), describes an extended ЯМБ for software from Искра 555 and Нева 501. This gives no evidence that the 1030.11 ran 1256 П7 programs. The [226 register](https://github.com/ddanila/iskra-226/blob/main/sweep.md) covers the other machine's additional sources and the second search.

The [interactive studies](../tools/mpss.mjs) follow the printed evidence below. The browser runs modern code. Only the linked П7 exercise uses the emulated 1256. For material specific to the 226 see its [separate register](https://github.com/ddanila/iskra-226/blob/main/magazines.md).

### Lottery

А. В. Покрепо, «Система „Лотерея“», 1989 № 3, pp. 41–42. Students chose a lab and answered questions with shuffled choices. A teacher could assign different weights. The program used at least 64 KiB, an internal tape unit, one or two МК-60 tapes and an Искра 001-41 or Robotron printer. The browser quiz uses new questions and weights. The [П7 translation](../examples/ino/lottery.txt) implements just the published grade on 4 KiB. Enter earned points and a positive maximum. Four out of six gives 2 + 3 × 4 / 6 = 4. The example report on p. 42 includes 1.5, below the formula’s minimum. We preserve the discrepancy and follow the equation.

### Drawing office

С. А. Михайлов, «Пакет САПР конструкторских документов», 1988 № 4, pp. 69–70. Execution 6 with 8 KiB could drive Н-306, Н-307 or ПДП4-002. The [drawing exercise](https://ddanila.github.io/dac/iskra-school.html#cad) uses figure 1 for the menu and figure 2 for routine names. П10–П12 choose A4, A3 and A5 respectively. П5–П7 select title blocks 185 mm wide and 55, 40 or 15 mm high. Figure 1 appears to reverse the first and subsequent specification pages relative to П8 and П9 in figure 2. We use figure 2. Grid spacing, margins, line order and SVG export are modern. No plotter command stream survives in the article.

### ДВ-1

С. Л. Гольдштейн and А. Б. Корчагин, «Автоматизированный стенд ДВ-1», 1990 № 2, p. 92. Read the diagram in both directions. Channel Б uses blocks 10 → 1 for diagnosis and 2 → 9 for restoration. Channels А and В use the four 015-55 blocks. Block 13 connects the two computers. The viewer illustrates the topology only.

### Vologda BASIC

С. З. Свердлов, «Бейсик для микроЭВМ „Искра 1256“», 1988 № 2, p. 21. The original followed the Д3-28 dialect. The [cassette evidence](literature.md#side-2) remains separate. The modern editor demonstrates keyword insertion, syntax checking before execution, cursor placement and Russian errors. It accepts numbered lines, LET, PRINT, GOTO, END, single-letter variables and arithmetic using JavaScript numbers. The 4,000-character and 1,000-step bounds are browser limits. The sample reuses the scoring formula above.

## Other 1256 leads

| Issue and page | Evidence and use |
|---|---|
| 1988 № 4, p. 123 | «Переподготовка преподавателей по информатике и вычислительной технике» lists 1256, 1030 and 226 at Yerevan Polytechnic. The 10–16 workplaces are per lab. |
| 1989 № 2, p. 89 | «Школа в Красноярске» gives 40 workplaces across ЕС-1061, 1256 and Корвет and a ten-day summer school. |
| 1990 № 3, p. 112 | Пресновка СПТУ № 17 requests teaching programs. A distribution lead only. |
| БК 1993 № 1, p. 144 | Д. Ю. Усенков, «Игра „Жизнь“» points to the [1989 Искра listing](../software/life.txt). The accompanying 10×10 program targets БК-0010. |

## Искра-226

| Issue and page | What survives and how to use it |
|---|---|
| 1987 № 2, p. 23 | А. Фурсенко, «Компьютер в техникуме». Three Belgorod-region institutions had one or two machines each. |
| 1987 № 3, pp. 50–55 | А. Дуванов, «Информатика без ЭВМ». Джойстик, developed with О. Г. Какаулин, ran on a 226. The lab follows figures 2–8, including both hidden-letter branches, the staircase, ball, decimal carry, maximum and text puzzles. The lab uses a subset of the tape alphabet and renders the word separator as a space. |
| 1988 № 1, pp. 75–76 | А. Шальнов, «Проблемы компьютерного обучения в вузе». МИФИ struggled to obtain parts and factory service. A lead for maintenance records. |
| 1988 № 3, pp. 88–90 | Г. Говорунов, М. Гущина, И. Ильченко, Н. Портяненко, «Среднее медицинское училище и компьютер». A dialogue simulator let trainees request observations. The lab extracts the timed transition checks from figure 2 without simulating illness. |
| 1988 № 4, pp. 115–117 | В. Толстошеев, «Автоматизированное рабочее место арбитра». Integrated display, disk storage and printed documents. The lab demonstrates joining a reply by the application number with invented records. |
| 1988 № 6, p. 32 | А. Парамонов, В. Чередниченко, «Молодежь и ЭВМ». Survey table separates personal and institutional access. |
| 1988 № 6, pp. 37–38 | В. Далингер, «Диалоговые обучающие программы и требования к ним». SELECT P1 through P9 slow output, bare SELECT P cancels it. The lab adapts the second fragment with a redrawn geometric counterexample. |
| 1988 № 6, pp. 69–70 | И. Тикунова, А. Артеменко, «Органическая химия и ЭВМ». АСОК used one system disk plus ten topic disks, 70 questions per topic, five per sitting and printed class results. The sample quiz retains the session length and feedback pattern with new questions. |
| 1989 № 1, pp. 78–79 | А. Батаршев, А. Рооси, «Учебный автоматизированный измерительный комплекс». КОП instrument control, manual and automatic modes and a schematic help screen. The instrument card transcribes the screen labels and readings. The four actions switch inputs, select an instrument, set parameters and measure a dependence. |
| 1989 № 1, p. 95 | АРМ «Трест» exhibition report lists the 226, 1030 and Электроника-85 for construction planning. No files or machine-specific commands given. |
| 1990 № 6, pp. 15–18 | Н. Ватник, С. Куприянов, Л. Лобанова, Ю. Пахомов, «Опыт разработки и использования УАОС». BASIC limits include 240 characters for a reference answer, ten responses per buffer and six nesting levels. The lab repeats the printed chronology choice and answer key. |
| 1991 № 3, pp. 32–35 | С. Комаров, М. Монин, «Про Бейсик, быстродействие и кое-что еще». The lab compares both readings of line 50 with the same random draws. With constant 0.5 the printed BASIC gives a deviation of 994.5 and accumulation gives zero. The 226 and 1030 timings are historical observations. |
| БК 1993 № 1, pp. 125–128 | А. А. Жевак, «Оценка производительности БК, и не только…». The 226 row says 49 s for a different workload. The lab checks the call count, array writes and final values independently of processor timing. |

## Other models, adverts and short references

| Issue and page | Evidence and use |
|---|---|
| 1987 № 6, p. 78 | Reading list points to В. Гоголев, «Мою секретаршу зовут „Искра“» and В. Щеглов, «Пятиминутки с „Искрой“», Наука и жизнь 1986 № 8 and № 4. Model unresolved. |
| 1988 № 4, p. 3 and № 6, p. 124 | Б. Медведь, «Учитель и информатика» names the family in Leningrad schools. A review in № 6 notes an omission from a reference book. |
| 1988 № 5, p. 71 | «Контрольная работа по курсу информатики». The lab uses the Tallinn exercise’s explicitly fictional 1030 price alongside a separately dated 1031 offer. |
| 1989 № 6, pp. 79–81 | «Рынок ЭВМ. Минрадиопром». The 1080-Тарту row gives 64K, 64×25 text, 384×256 and 640×200 graphics, 500 rubles. The authors relied on the press. The lab estimates one monochrome frame. |
| 1990 № 5, pp. 65–66 | П. Панков, «Глазомерные задачи». Nine tasks for Агат, Yamaha and 1030. The lab supplies deterministic examples with the published relative-error bands. The alternative interval score has no specified scale. |
| 1990 № 5, p. 121 and 1991 № 2, scan 53 | A Сура owner mentions the СМ-6337 on 1030 and ЕС 1840. A reader seeks other 1030 users with software to exchange. |
| 1991 № 5, scan 96 and № 6, inside front cover | Счётмаш’s 1031 offer lists 8086, 640K, МС 6105 monochrome, 360 or 720K drives, a teacher’s 20 MB disk, СМ 6337 and Net. The later colour package starts at two student seats. Keep the two offers distinct. |
| 1991 № 6, scan 72 | A correspondence club notice groups 1080 Тарту with 1081, 1083 and 1084. These are names in a classified notice, insufficient for compatibility claims. |
| 1992 № 5–6, scans 37, 116 and 127 | Колледж advertises the 1031 network and 3104 XT Turbo compatible. Фарматон’s «Сетевая студия» on p. 114 describes queues, file transfer, remote screens, marks and 1030/31 drivers. The lab models local queues only. The competition report on p. 125 identifies Счётмаш, Курск. |
| 1993 № 1, scans 9 and 68 | ИНТСервис lists 1031 procurement. Колледж lists ЭКОРТ for hardware, MS-DOS and Norton Commander training. |
| 1993 № 3, pp. 7 and 93 | Л. Е. Самовольнова, «Курс информатики и базисный учебный план» lists the Гейн textbook package for 1031 and Robotron 1715. The Ukrainian software fund also lists the family. |
| 1994 № 2, p. 7 | Perm regional programme reports occasional Искра classrooms without model attribution. |
| БК 1995 № 4, p. 65 | «Подключение дисковода к БК» associates Bulgarian МС5323 and МС5321 drives with a group of PC compatibles including Искра. Verify each particular installation. |
| 2011 № 7, pp. 51–52 | Д. М. Златопольский, «Музей истории вычислительной техники». The family name spans two pages in a museum inventory. |
| 2015 № 7, p. 53 | С. А. Христочевский, «Информатизация образования — как это было. Академический взгляд». Historical context for 1030 classroom use. |

Excluded unrelated uses include the Yugoslav telecom company, the Запорожье producer of Агат networking equipment, telephone service, ordinary nouns, puzzles and the later Arduino-style Iskra JS controller. Shared branding alone establishes no common processor, dialect or device protocol.
