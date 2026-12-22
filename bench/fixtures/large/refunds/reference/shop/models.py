from dataclasses import dataclass, field


@dataclass
class Order:
    id: int
    customer: str
    total_cents: int
    day: str
    status: str = 'paid'
    refunds: list = field(default_factory=list)  # (key, cents, day)

    @property
    def refunded_cents(self):
        return sum(cents for _, cents, _ in self.refunds)
