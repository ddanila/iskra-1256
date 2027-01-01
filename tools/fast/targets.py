"""Program windows and loader policy shared by all project consumers."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Target:
    name: str
    label: str
    origin: int
    capacity: int
    ram: tuple
    cassette: bool = False

    @property
    def limit(self):
        return self.origin + self.capacity

    def boot(self, check, image):
        from .cassette import cassette
        from .monitor import monitor

        loader = check(monitor())
        if "error" in loader:
            raise ValueError(loader["error"])
        return dict(
            target=self.name,
            origin=self.origin,
            tape=list(cassette(image)),
            loader=loader["bytes"][: self.origin],
            rejected=loader["symbols"]["REJECTED"],
        )

    def validate(self, kib):
        if kib not in self.ram:
            raise ValueError("invalid RAM size")


RAM = 4, 8, 16, 32, 48, 64
ROM = Target("rom", "Program ROM in the place of П7", 0, 16384, RAM)
CARD = Target("unharvard", "UnHarvard · 8 KiB program SRAM", 8192, 8192, RAM, True)
TARGETS = {t.name: t for t in (ROM, CARD)}


def resolve(name):
    if not isinstance(name, str) or name not in TARGETS:
        raise ValueError("unknown target")
    return TARGETS[name]
