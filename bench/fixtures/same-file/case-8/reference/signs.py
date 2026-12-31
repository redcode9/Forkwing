"""Public timetables and driver sheets."""
import route
import service
import trips


def line_title(stops):
    first, last = route.endpoints(stops)
    return f"{first} - {last}"


def timetable(first, stops, minutes):
    yield line_title(stops)
    for name, when in trips.schedule(first, stops, minutes):
        yield f"{when:%H:%M}  {name}"


def driver_sheet(stops):
    return [f"{i:02d} {name}" for i, name in route.numbered(stops)]


def next_bus(times, now):
    departure = service.next_departure(times, now)
    if departure is None:
        return "Service finished"
    return departure.strftime("%H:%M")


def ticket_lines(ticket):
    yield f"{ticket['from']} to {ticket['to']}"
    yield ticket["direction"].upper()
    yield f"{ticket['price']} cents"


def headsign(stops, inbound):
    return "TO " + route.destination(stops, inbound).upper()
