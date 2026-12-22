from dataclasses import dataclass


@dataclass
class Order:
    id: int
    customer: str
    total_cents: int
    day: str
    status: str = 'paid'
