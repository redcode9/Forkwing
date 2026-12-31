from dataclasses import dataclass

from catalog import register, search
from holds import Holds
from policy import balance, due_date, fine


@dataclass(frozen=True)
class Loan:
    code: str
    member: str
    kind: str
    due: str


class Desk:
    def __init__(self, copies):
        self.copies = register(copies)
        self.active = {}
        self.holds = Holds()

    def borrow(self, code, member, start):
        copy = self.copies[code]
        if code in self.active or not self.holds.permits(code, member):
            raise ValueError("unavailable")
        due = due_date(start, copy.kind)
        loan = Loan(code, member, copy.kind, due)
        self.active[code] = loan
        self.holds.cancel(code, member)
        return loan

    def checkin(self, code, today):
        loan = self.active[code]
        cents = fine(loan.kind, loan.due, today)
        del self.active[code]
        return cents

    def for_member(self, member):
        return [
            loan for loan in self.active.values()
            if loan.member == member
        ]

    def amount_due(self, member, today):
        return balance(self.for_member(member), today)

    def available(self, query):
        matches = search(self.copies.values(), query)
        return [copy for copy in matches if copy.code not in self.active]
