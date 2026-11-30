"""Flask web interface for managing warehouses."""

from dataclasses import dataclass
from math import isfinite
import secrets

from flask import (
    Flask,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from varasto import Varasto


@dataclass
class Warehouse:
    """A named warehouse backed by the existing stock model."""

    identifier: int
    name: str
    storage: Varasto


class WarehouseRegistry:
    """Keep the current process's warehouses and assign their identifiers."""

    def __init__(self):
        self.warehouses = {}
        self.next_identifier = 1

    def all(self):
        return self.warehouses.values()

    def name_exists(self, name, exclude_identifier=None):
        return any(
            item.identifier != exclude_identifier
            and item.name.casefold() == name.casefold()
            for item in self.warehouses.values()
        )

    def create(self, name, capacity):
        identifier = self.next_identifier
        self.warehouses[identifier] = Warehouse(
            identifier,
            name,
            Varasto(capacity),
        )
        self.next_identifier += 1

    def remove(self, identifier):
        del self.warehouses[identifier]


def get_registry():
    return current_app.extensions["warehouse_registry"]


def get_warehouse(identifier):
    warehouse = get_registry().warehouses.get(identifier)
    if warehouse is None:
        abort(404)
    return warehouse


def parse_positive_number(value, label):
    try:
        number = float(value)
    except (TypeError, ValueError):
        number = 0

    if not isfinite(number) or number <= 0:
        flash(f"{label} must be a positive number.", "error")
        return None
    return number


def report_stock_change(action, actual, requested, warehouse):
    if action == "add":
        message = f"Added {actual:g} units to {warehouse.name}."
        if actual < requested:
            message += " The warehouse is now full."
    elif actual < requested:
        message = f"Only {actual:g} units were available in {warehouse.name}."
    else:
        message = f"Took {actual:g} units from {warehouse.name}."
    flash(message, "success")


def parse_warehouse_name(value, registry, exclude_identifier=None):
    name = value.strip()
    if not name:
        flash("Enter a warehouse name.", "error")
        return None
    if len(name) > 80:
        flash("Warehouse names must be 80 characters or fewer.", "error")
        return None
    if registry.name_exists(name, exclude_identifier):
        flash("A warehouse with that name already exists.", "error")
        return None
    return name


def capacity_covers_stock(capacity, warehouse):
    if capacity < warehouse.storage.saldo:
        flash("Capacity cannot be lower than the current stock.", "error")
        return False
    return True


def index():
    return render_template("index.html", warehouses=get_registry().all())


def create_warehouse():
    registry = get_registry()
    name = parse_warehouse_name(request.form.get("name", ""), registry)
    if name is None:
        return redirect(url_for("index"))

    capacity = parse_positive_number(request.form.get("capacity"), "Capacity")
    if capacity is None:
        return redirect(url_for("index"))
    registry.create(name, capacity)
    flash(f"Created {name}.", "success")
    return redirect(url_for("index"))


def edit_warehouse(identifier):
    warehouse = get_warehouse(identifier)
    name = parse_warehouse_name(
        request.form.get("name", ""),
        get_registry(),
        exclude_identifier=identifier,
    )
    if name is None:
        return redirect(url_for("index"))

    capacity = parse_positive_number(request.form.get("capacity"), "Capacity")
    if capacity is None:
        return redirect(url_for("index"))
    if not capacity_covers_stock(capacity, warehouse):
        return redirect(url_for("index"))

    warehouse.name = name
    warehouse.storage.tilavuus = capacity
    flash(f"Updated {name}.", "success")
    return redirect(url_for("index"))


def remove_warehouse(identifier):
    warehouse = get_warehouse(identifier)
    get_registry().remove(identifier)
    flash(f"Removed {warehouse.name}.", "success")
    return redirect(url_for("index"))


def add_stock(identifier):
    warehouse = get_warehouse(identifier)
    amount = parse_positive_number(request.form.get("amount"), "Amount")
    if amount is not None:
        previous_balance = warehouse.storage.saldo
        warehouse.storage.lisaa_varastoon(amount)
        added = warehouse.storage.saldo - previous_balance
        report_stock_change("add", added, amount, warehouse)
    return redirect(url_for("index"))


def take_stock(identifier):
    warehouse = get_warehouse(identifier)
    amount = parse_positive_number(request.form.get("amount"), "Amount")
    if amount is not None:
        taken = warehouse.storage.ota_varastosta(amount)
        report_stock_change("take", taken, amount, warehouse)
    return redirect(url_for("index"))


def create_app():
    """Create the Flask app with a fresh in-memory warehouse collection."""
    flask_app = Flask(__name__)
    flask_app.secret_key = secrets.token_hex(32)
    flask_app.extensions["warehouse_registry"] = WarehouseRegistry()
    flask_app.add_url_rule("/", view_func=index, methods=["GET"])
    flask_app.add_url_rule(
        "/warehouses",
        view_func=create_warehouse,
        methods=["POST"],
    )
    flask_app.add_url_rule(
        "/warehouses/<int:identifier>/edit",
        view_func=edit_warehouse,
        methods=["POST"],
    )
    flask_app.add_url_rule(
        "/warehouses/<int:identifier>/remove",
        view_func=remove_warehouse,
        methods=["POST"],
    )
    flask_app.add_url_rule(
        "/warehouses/<int:identifier>/add",
        view_func=add_stock,
        methods=["POST"],
    )
    flask_app.add_url_rule(
        "/warehouses/<int:identifier>/take",
        view_func=take_stock,
        methods=["POST"],
    )
    return flask_app


app = create_app()
