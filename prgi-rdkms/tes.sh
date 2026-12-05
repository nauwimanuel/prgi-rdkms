#!/usr/bin/env bash
cd "$(dirname "$0")"; source .venv/bin/activate; python manage.py test -v 2
