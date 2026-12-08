"""Демонстрационная модель нагрузки и рекомендаций масштабирования."""
from dataclasses import dataclass
import math
import random


@dataclass(frozen=True)
class Sample:
    minute: int
    requests: int
    cpu: float
    latency: float
    replicas: int


class Monitor:
    def __init__(self, threshold=70, replicas=2, seed=42):
        self.threshold = threshold
        self.replicas = replicas
        self.random = random.Random(seed)
        self.samples = []

    def step(self, requests=None):
        t = len(self.samples)
        if requests is None:
            requests = max(10, round(170 + 65 * math.sin(t / 5) + self.random.uniform(-12, 12)))
        cpu = min(100.0, requests / (self.replicas * 1.8))
        latency = 40 + cpu * 1.2 + max(0, cpu - 80) * 4
        sample = Sample(t, requests, round(cpu, 1), round(latency, 1), self.replicas)
        self.samples.append(sample)
        return sample

    def forecast(self):
        """Линейный тренд по последним пяти точкам на три шага вперёд."""
        points = self.samples[-5:]
        if not points:
            return None
        if len(points) == 1:
            predicted = points[0].requests
        else:
            n = len(points)
            mean_x = (n - 1) / 2
            mean_y = sum(p.requests for p in points) / n
            slope = sum((i - mean_x) * (p.requests - mean_y) for i, p in enumerate(points)) / sum((i - mean_x) ** 2 for i in range(n))
            predicted = max(0, round(mean_y + slope * (n - 1 + 3 - mean_x)))
        desired = max(1, min(10, math.ceil(predicted / (1.8 * self.threshold))))
        return predicted, desired

    def apply_recommendation(self):
        result = self.forecast()
        if result:
            self.replicas = result[1]
        return self.replicas
