# ohtuvarasto
This is a repository for a web application for the University of Helsinki course - Software engineering (Ohjelmistotuotanto). The programmer is The Dat Vo, nicknamed Michael. 

![GHA workflow badge](https://github.com/MPHelsinkiUni/ohtuvarasto/actions/workflows/main.yml/badge.svg)
[![codecov](https://codecov.io/github/MPHelsinkiUni/ohtuvarasto/graph/badge.svg?token=GOVBWFUU9P)](https://codecov.io/github/MPHelsinkiUni/ohtuvarasto)

## Web application

The Flask UI lets you create named warehouses, view their stock and capacity,
and add or remove stock. Warehouse data is kept in memory and resets when the
server stops.

Run the application from the repository root:

```sh
uv sync
uv run flask --app src/app.py run --debug
```

Then open http://127.0.0.1:5000.
