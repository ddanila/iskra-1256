"""Reconstructed workflows. All time, samples and load codes are synthetic."""

from dataclasses import dataclass, field


@dataclass
class Sweep:
    state: str = "setup"
    events: list = field(default_factory=list)
    readings: list = field(default_factory=list)

    def configure(self, source, meter, low, high, step, delay):
        if (
            self.state not in ("setup", "edit", "complete")
            or source != "Г3-110"
            or meter != "counter"
        ):
            raise ValueError("configuration")
        if step <= 0 or high < low or delay < 0 or high - low > 100 * step:
            raise ValueError("range")
        self.settings = (low, high, step, delay)
        self.events.append(["configure", source, meter, *self.settings])
        self.state = "ready"

    def run(self, *, interrupt=None, cancel=False):
        if self.state != "ready":
            raise ValueError(self.state)
        self.state = "measuring"
        low, high, step, delay = self.settings
        self.readings = []
        for i, x in enumerate(range(low, high + 1, step)):
            if interrupt == i:
                self.state = "cancelled" if cancel else "edit"
                self.events.append([self.state, i])
                return
            self.events.extend([["set", x], ["delay", delay], ["read", 2 * x + 2]])
            self.readings.append(2 * x + 2)
        self.state = "complete"
        self.events.append(["output", self.readings])


def controllers(schedule, samples, *, available=True, delay=0, cancel=None):
    """Two logical roles on a shared simulation clock. No hardware writes."""
    if not 1 <= len(schedule) <= 150 or delay < 0:
        raise ValueError("schedule")
    if any(
        len(row) != 3
        or any(type(v) != int or not 0 <= v <= 255 for v in row[:2])
        or not 1 <= row[2] <= 100
        for row in schedule
    ):
        raise ValueError("invalid level or duration")
    if not available or delay >= 4:
        raise TimeoutError("no trigger")
    events = [[i, "ADC", "poll", 0] for i in range(delay)] + [
        [delay, "ADC", "trigger", 1]
    ]
    data = iter(samples)
    time = delay
    for a, b, dwell in schedule:
        for i in range(dwell):
            if time == cancel:
                return events + [[time, "both", "cancel", None]]
            if i == 0:
                events.append([time, "DAC", "set", [a, b]])
            hi, lo = next(data, None), next(data, None)
            if lo is None:
                raise EOFError(time)
            events.append([time, "ADC", "sample", 256 * hi + lo])
            time += 1
    return events + [[time, "both", "stop", None]]


def trials():
    meter = Sweep()
    meter.configure("Г3-110", "counter", 0, 6, 2, 1)
    meter.run(interrupt=1)
    meter.configure("Г3-110", "counter", 1, 4, 1, 2)
    meter.run()
    if meter.readings != [4, 6, 8, 10] or meter.state != "complete":
        raise ValueError(meter)
    samples = bytes(range(8))
    events = controllers([(3, 7, 2), (4, 6, 2)], samples, delay=2)
    if [v for _, _, op, v in events if op == "sample"] != [
        1,
        515,
        1029,
        1543,
    ] or events[-1][0] != 6:
        raise ValueError(events)
    return {"sweep": meter.events, "industrial": events}
