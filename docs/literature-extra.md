# Additional Искра-1256 sources

The [literature guide](literature.md) covers the wider collection.
The table below gives page numbers for the six public scans used in
the [applied studies](applied.md). Pages refer to the downloaded files
unless marked as printed.

For the full local archive, see [applied.json](applied.json). It also
includes the [metallurgy textbook](applied.md#ingot) and the
[engineering sources](engineering.md#reproduce). Place the originals
under `build/literature/extra/` with the indexed filenames and the
image directories for both HTML documents. Run `make literature-extra-verify`
to check the full archive.

| Local original | Where to look |
|---|---|
| [tallinn.pdf](https://digikogu.taltech.ee/et/Download/79ab5947-6989-4251-b90f-7ebce66a732c#page=51) | Труды Таллинского политехнического института № 582 (1984), PDF 51–56. Хейнрихсен and Рооси describe a 32K installation. Figures 1 and 2 cover frequency counter setup and measurement cycles. |
| [r50.html](https://meganorm.ru/mega_doc/norm/prikaz/13/r_50-54-98-88_nadezhnost_v_tekhnike_programmnye_ispytaniya.html#Par1043) | Р 50-54-98-88, appendices 6–7, figures 25–27. Figure 27 shows the two-machine installation. The local offline copy embeds all 115 images, including formulas. |
| [grubov.djvu](https://djvu.online/file/EAvRULA3zSxPW) | Грубов, Кирдан and Козубовский, Справочник по ЭВМ (1989), DjVu spreads 130–131 of 271, printed pp. 262–265. Table 21 lists seven configurations. Table 22 covers power, dimensions and mass. The [short Wang archive extract](https://www.wang2200.org/docs/iskra/Computer_Reference_1989.pdf) omits this section. |
| [vnimi.pdf](https://files.stroyinf.ru/Data2/1/4293826/4293826028.pdf#page=113) | PDF 37 and 113. See §5.18, Искра-1Ш, Искра-2Ш and references 12 and 15. The program names are leads for further searches. |
| [wood.pdf](https://www.booksite.ru/derevo/1988/1988_12.pdf#page=21) | Деревообрабатывающая промышленность № 12 (1988), PDF 21. See Гнатышин, Сташкив and Любов, Свойства древесной пыли и особенности ее горения, printed p. 20, tables 1–2. |
| [lpi29.pdf](https://elib.spbstu.ru/dl/2/ed-1719_130012_0000704181pn_29.pdf/download/ed-1719_130012_0000704181pn_29.pdf#page=2) | Политехник № 29, 5 November 1986, PDF 2. Classroom use at ЛПИ. |

The local reading copies are `tallinn-article.pdf`, `grubov-1256.pdf`
and `r50-offline.html`. The [hash list](literature-extra.sha256) covers
the six original documents. Verify them from the repository root with

```sh
(cd build/literature/extra && sha256sum -c ../../../docs/literature-extra.sha256)
```
