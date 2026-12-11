"""Small helpers for validating JSON input. They collect errors per field."""

import datetime
import re

from .errors import ValidationError

_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_CURRENCY_RE = re.compile(r"^[A-Z]{3}$")


class Validator:
    """Pulls fields out of a JSON object, recording problems instead of failing fast.

    With partial=True (used for updates) missing keys are skipped rather than required.
    """

    def __init__(self, data, partial=False):
        if not isinstance(data, dict):
            raise ValidationError("Request body must be a JSON object.")
        self.data = data
        self.partial = partial
        self.errors = {}
        self.clean = {}

    def _present(self, key, required):
        if key in self.data:
            return True
        if required and not self.partial:
            self.errors[key] = "This field is required."
        return False

    def text(self, key, required=False, max_len=200, allow_empty=False):
        if not self._present(key, required):
            return
        value = self.data[key]
        if value is None and not required:
            self.clean[key] = None
            return
        if not isinstance(value, str):
            self.errors[key] = "Must be a string."
            return
        value = value.strip()
        if not value and required:
            self.errors[key] = "This field is required."
            return
        if len(value) > max_len:
            self.errors[key] = "Must be at most %d characters." % max_len
            return
        self.clean[key] = value if (value or allow_empty) else None

    def email(self, key):
        self.text(key, max_len=200)
        value = self.clean.get(key)
        if value and not _EMAIL_RE.match(value):
            self.errors[key] = "Not a valid email address."
            self.clean.pop(key, None)

    def integer(self, key, required=False, minimum=None, maximum=None, nullable=True):
        if not self._present(key, required):
            return
        value = self.data[key]
        if value is None:
            if required or not nullable:
                self.errors[key] = "This field is required."
            else:
                self.clean[key] = None
            return
        # bool is a subclass of int; reject it explicitly.
        if isinstance(value, bool) or not isinstance(value, int):
            self.errors[key] = "Must be a whole number."
            return
        if minimum is not None and value < minimum:
            self.errors[key] = "Must be at least %d." % minimum
            return
        if maximum is not None and value > maximum:
            self.errors[key] = "Must be at most %d." % maximum
            return
        self.clean[key] = value

    def cents(self, key, required=False, nullable=True):
        self.integer(key, required=required, minimum=0, nullable=nullable)

    def boolean(self, key):
        if not self._present(key, False):
            return
        value = self.data[key]
        if not isinstance(value, bool):
            self.errors[key] = "Must be true or false."
            return
        self.clean[key] = value

    def choice(self, key, options, required=False):
        if not self._present(key, required):
            return
        value = self.data[key]
        if value not in options:
            self.errors[key] = "Must be one of: %s." % ", ".join(options)
            return
        self.clean[key] = value

    def date(self, key, required=False):
        if not self._present(key, required):
            return
        value = self.data[key]
        if value in (None, "") and not required:
            self.clean[key] = None
            return
        try:
            if not isinstance(value, str) or len(value) != 10:
                raise ValueError
            datetime.date.fromisoformat(value)
        except ValueError:
            self.errors[key] = "Must be a date in YYYY-MM-DD format."
            return
        self.clean[key] = value

    def color(self, key):
        if not self._present(key, False):
            return
        value = self.data[key]
        if not isinstance(value, str) or not _COLOR_RE.match(value):
            self.errors[key] = "Must be a hex color like #4f7cff."
            return
        self.clean[key] = value.lower()

    def currency(self, key):
        if not self._present(key, False):
            return
        value = self.data[key]
        if not isinstance(value, str) or not _CURRENCY_RE.match(value.upper()):
            self.errors[key] = "Must be a 3-letter currency code like BRL."
            return
        self.clean[key] = value.upper()

    def add_error(self, key, message):
        self.errors[key] = message

    def result(self):
        if self.errors:
            raise ValidationError("Some fields are invalid.", fields=self.errors)
        return self.clean
