"""Count coding costs without materializing a compressed stream."""

from collections import Counter
import heapq


class Outer:
    def __init__(self):
        self.freq = Counter()
        self.pending = bytearray()
        self.history = bytearray()
        self.rle = self.run = self.tokens = self.lz = 0
        self.last = None

    def push(self, packet):
        self.freq.update(packet)
        for value in packet:
            if value != self.last or self.run == 255:
                self.flush()
                self.run = 0
                self.last = value
            self.run += 1
        self.pending.extend(packet)
        while len(self.pending) >= 18:
            self.token()

    def flush(self):
        # Escape zero, count and repeated byte, otherwise literal.
        self.rle += 3 if self.run >= 3 or self.last == 0 else self.run

    def token(self):
        # One flag bit per token. No overlapping references.
        n = 1
        while n < min(18, len(self.pending)) and self.pending[: n + 1] in self.history:
            n += 1
        if n < 3:
            n = 1
        self.tokens += 1
        self.lz += 1 + (n > 1)
        self.history += self.pending[:n]
        del self.history[:-256]
        del self.pending[:n]

    def finish(self, fixed):
        self.flush()
        while self.pending:
            self.token()
        heap = list(self.freq.values())
        heapq.heapify(heap)
        bits = heap[0] if len(heap) == 1 else 0
        while len(heap) > 1:
            pair = heapq.heappop(heap) + heapq.heappop(heap)
            bits += pair
            heapq.heappush(heap, pair)
        return dict(
            raw=fixed + sum(self.freq.values()),
            rle=fixed + self.rle,
            huffman=fixed + 256 + (bits + 7) // 8,
            lz256=fixed + self.lz + (self.tokens + 7) // 8,
        )
