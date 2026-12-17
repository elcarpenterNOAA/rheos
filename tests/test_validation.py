from datetime import datetime
from pathlib import Path

from pydantic import ValidationError
from pytest import fixture, mark, raises

from rheos import validation
from rheos.api import config as config_api


@fixture
def config():
    return {
        "app": {
            "bindir": "/path/to/bin",
            "cycle_frequency": 6,
            "first_cycle": "2026-12-10T00:00:00",
            "last_cycle": "2026-12-10T06:00:00",
            "rundir": "/path/to/run",
        }
    }


def test_validate_base(utc):
    cycle = utc(2026, 12, 10, 6)
    composed = config_api.compose(["base.yaml"], cycle=cycle, realize=True)
    result = validation.validate(composed.data)
    assert result.app.first_cycle == datetime.fromisoformat("2026-12-10T06:00:00")
    assert result.app.last_cycle == datetime.fromisoformat("2026-12-10T06:00:00")


@mark.parametrize("cycle_frequency", [-1, 0])
def test_validate_cycle_frequency_bad(config, cycle_frequency):
    config["app"]["cycle_frequency"] = cycle_frequency
    with raises(ValidationError) as exc_info:
        validation.validate(config)
    assert exc_info.value.errors()[0]["loc"] == ("app", "cycle_frequency")


@mark.parametrize("cycle_frequency", [1, 6, 24])
def test_validate_cycle_frequency_ok(config, cycle_frequency):
    config["app"]["cycle_frequency"] = cycle_frequency
    assert validation.validate(config).app.cycle_frequency == cycle_frequency


@mark.parametrize(
    ("first_cycle", "last_cycle"),
    [
        ("2026-12-10T00:00:00", "2026-12-10T00:00:00"),
        ("2026-12-10T00:00:00", "2026-12-10T06:00:00"),
    ],
)
def test_validate_cycle_range_ok(config, first_cycle, last_cycle):
    config["app"].update(first_cycle=first_cycle, last_cycle=last_cycle)
    assert validation.validate(config).app.last_cycle >= validation.validate(config).app.first_cycle


def test_validate_cycle_range_reversed(config):
    config["app"].update(first_cycle="2026-12-10T06:00:00", last_cycle="2026-12-10T00:00:00")
    with raises(ValidationError, match="last_cycle cannot precede first_cycle") as exc_info:
        validation.validate(config)
    assert exc_info.value.errors()[0]["loc"] == ("app",)


@mark.parametrize("value", ["2026-12-10T00:00:00", datetime.fromisoformat("2026-12-10T00:00:00")])
def test_validate_datetime(config, value):
    config["app"].update(first_cycle=value, last_cycle=value)
    result = validation.validate(config)
    assert result.app.first_cycle == datetime.fromisoformat("2026-12-10T00:00:00")
    assert result.app.last_cycle == datetime.fromisoformat("2026-12-10T00:00:00")


def test_validate_driver_blocks_are_opaque(config):
    config.update(data=[], platform="invalid", ungrib=None)
    result = validation.validate(config)
    assert result.model_extra == {"data": [], "platform": "invalid", "ungrib": None}


def test_validate_paths(config):
    result = validation.validate(config)
    assert result.app.bindir == Path("/path/to/bin")
    assert result.app.rundir == Path("/path/to/run")


@mark.parametrize("field", ["bindir", "cycle_frequency", "first_cycle", "last_cycle", "rundir"])
def test_validate_required_app_fields(config, field):
    del config["app"][field]
    with raises(ValidationError) as exc_info:
        validation.validate(config)
    assert exc_info.value.errors()[0]["loc"] == ("app", field)


def test_validate_unknown_app_key(config):
    config["app"]["cycle_frequncy"] = 6
    with raises(ValidationError) as exc_info:
        validation.validate(config)
    assert exc_info.value.errors()[0]["loc"] == ("app", "cycle_frequncy")
