"""Small WSGI storefront. Authentication middleware sets REMOTE_USER."""
from html import escape

ORDERS = (("101", "Notebook"), ("102", "Pen, blue"))
ADMINS = {"ada"}


def app(env, start_response):
    if env["PATH_INFO"] != "/orders":
        start_response("404 Not Found", [])
        return [b"Not found"]
    items = "".join(f"<li>{number} {escape(item)}</li>" for number, item in ORDERS)
    start_response("200 OK", [("Content-Type", "text/html; charset=utf-8")])
    return [f"<h1>Ordres</h1><ul>{items}</ul>".encode()]
