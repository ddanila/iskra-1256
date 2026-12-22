# Reproducing a measurement

Run `make doctor` to see which tools and generated inputs are available.
Initialize the pinned submodules with `make sources`. Use `make test-fast`
for edit cycles and `make test` before publishing a change. The latter
includes the longer startup and device comparisons.

Cached C programs record the headers used by each translation unit beside
the executable. `make test-incremental` simulates header edits with Make's
`-W` flag. Run it after adding a cached executable or changing the build rules.

## Reusing observations

Integrated RTL coverage and the combined discovery baseline have JSON
sidecars ending in `.evidence.json`. These record the producing revision,
tool versions, input hashes, command options and output digest. The source
hashes deliberately exclude Markdown and the parent commit identifier.
An edit to prose can therefore reuse measurements. The firmware audit,
П7 report and full compatibility report also emit sidecars.

Run `make evidence-check` to diagnose incompatible measurements.
An old report without provenance cannot establish what ran. Regenerate
program coverage with `make rtl-coverage-verify`, or use `make rtl-verify`
for integrated coverage. Refresh the extended baseline with
`make rtl-extended-verify`. Preserve the original options and catalog
when comparing a historical result. Keep separate builds for experiments
with different catalogs.

Run `make publication-check` before exporting. A clean checkout at the
committed revision with initialized submodules avoids including local
experiments in an exhibit. Local research targets remain usable while
editing the source.
