"""Integration tests for Weather Station Core.

Tests config flow, coordinator API handling, sensor entity creation,
diagnostics, and alert accumulation -- all with mocked HA environment.
"""

import json
import os
import sys
from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from custom_components.ws_core.const import (
    CONF_CLIMATE_REGION,
    CONF_ELEVATION_M,
    CONF_ENABLE_ZAMBRETTI,
    CONF_FORECAST_ENABLED,
    CONF_HEMISPHERE,
    CONF_SOURCES,
    CONF_STALENESS_S,
    KEY_ALERT_MESSAGE,
    KEY_ALERT_STATE,
    KEY_CURRENT_CONDITION,
    KEY_DATA_QUALITY,
    KEY_LIGHTNING_CLEARANCE_MIN,
    KEY_LIGHTNING_COUNT_1H,
    KEY_LIGHTNING_PROXIMITY,
    KEY_NORM_TEMP_C,
    KEY_NORM_WIND_GUST_MS,
    KEY_RAIN_RATE_FILT,
    KEY_SENSOR_QUALITY_FLAGS,
    KEY_THUNDERSTORM_RISK,
    KEY_ZAMBRETTI_FORECAST,
    SRC_GUST,
    SRC_HUM,
    SRC_PRESS,
    SRC_RAIN_TOTAL,
    SRC_TEMP,
    SRC_WIND,
    SRC_WIND_DIR,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_state(state_val, unit="", last_updated=None):
    mock = MagicMock()
    mock.state = str(state_val)
    mock.attributes = {"unit_of_measurement": unit}
    mock.last_updated = last_updated or datetime.now(UTC)
    return mock


SOURCES = {
    SRC_TEMP: "sensor.temp",
    SRC_HUM: "sensor.hum",
    SRC_PRESS: "sensor.press",
    SRC_WIND: "sensor.wind",
    SRC_GUST: "sensor.gust",
    SRC_WIND_DIR: "sensor.wind_dir",
    SRC_RAIN_TOTAL: "sensor.rain",
}


def _make_coordinator(**overrides):
    from custom_components.ws_core.coordinator import WSStationCoordinator, WSStationRuntime

    entry_data = {
        CONF_SOURCES: SOURCES,
        CONF_ELEVATION_M: 50.0,
        CONF_HEMISPHERE: "northern",
        CONF_CLIMATE_REGION: "mediterranean",
        CONF_STALENESS_S: 900,
        CONF_FORECAST_ENABLED: False,
        CONF_ENABLE_ZAMBRETTI: True,
    }
    entry_data.update(overrides)

    hass = MagicMock()
    hass.config.latitude = 37.9
    hass.config.longitude = 23.7
    hass.config.elevation = 50
    hass.config.time_zone = "Europe/Athens"
    hass.data = {}

    now = datetime.now(UTC)
    states = {
        "sensor.temp": _make_state(22.0, "degC", now),
        "sensor.hum": _make_state(55.0, "%", now),
        "sensor.press": _make_state(1013.0, "hPa", now),
        "sensor.wind": _make_state(3.5, "m/s", now),
        "sensor.gust": _make_state(6.0, "m/s", now),
        "sensor.wind_dir": _make_state(180.0, "deg", now),
        "sensor.rain": _make_state(5.2, "mm", now),
        "sun.sun": MagicMock(state="above_horizon", attributes={"elevation": 45, "azimuth": 180}),
    }
    hass.states.get = lambda eid: states.get(eid)

    with patch.object(WSStationCoordinator, "__init__", lambda self, *a, **kw: None):
        coord = WSStationCoordinator.__new__(WSStationCoordinator)

    coord.hass = hass
    coord.entry_data = entry_data
    coord.entry_options = {}
    coord.sources = SOURCES
    coord.units_mode = "auto"
    coord._temp_unit_conf = "auto"
    coord._wind_unit_conf = "auto"
    coord._pressure_unit_conf = "auto"
    coord._rain_unit_conf = "auto"
    coord._distance_unit_conf = "auto"
    coord._altitude_unit_conf = "auto"
    coord.elevation_m = 50.0
    coord.hemisphere = "northern"
    coord.climate_region = "mediterranean"
    coord.staleness_s = 900
    coord.forecast_enabled = False
    coord.forecast_lat = None
    coord.forecast_lon = None
    coord.forecast_interval_min = 30
    coord.suppress_notifications = False  # v1.8.4
    coord.runtime = WSStationRuntime()
    coord._alert_debounce_raw: dict = {}
    coord._alert_debounce_clear: dict = {}
    coord._alert_active: dict = {}
    coord.solar_forecast_enabled = False
    coord.et0_illuminance_fallback = False
    coord._solar_radiation_source = None
    coord._solar_energy_previous_whm2 = 0.0
    coord.nowcast_enabled = False
    coord.nowcast_interval_min = 15
    coord._nowcast_cache = None
    return coord, hass, states


def test_stormy_outlook_keeps_weather_entity_sunny_until_rain_persists():
    from custom_components.ws_core.algorithms import CONDITION_DWELL_S
    from custom_components.ws_core.weather import WSStationWeather

    coord, _, _ = _make_coordinator()
    coord.data = {KEY_ZAMBRETTI_FORECAST: "fine_weather"}
    entity = WSStationWeather(coord, MagicMock(entry_id="test"), "ws")
    readings = dict(tc=22.0, rh=55.0, wind_ms=3.5, gust_ms=6.0, dew_c=12.0, lux=40000.0, uv=4.0)

    with (
        patch("custom_components.ws_core.coordinator.time.monotonic") as monotonic,
        patch(
            "custom_components.ws_core.coordinator.dt_util.utcnow", return_value=datetime(2026, 12, 12, 10, tzinfo=UTC)
        ),
    ):
        monotonic.return_value = 0
        coord._compute_condition(coord.data, **readings, rain_rate=0.0)
        assert coord.data[KEY_CURRENT_CONDITION] == entity.condition == "sunny"

        coord.data[KEY_ZAMBRETTI_FORECAST] = "stormy_much_rain"
        for stamp in (1, 1 + CONDITION_DWELL_S):
            monotonic.return_value = stamp
            coord._compute_condition(coord.data, **readings, rain_rate=0.0)
            assert coord.data[KEY_CURRENT_CONDITION] == entity.condition == "sunny"

        monotonic.return_value += 1
        coord._compute_condition(coord.data, **readings, rain_rate=3.0)
        assert coord.data[KEY_CURRENT_CONDITION] == entity.condition == "sunny"

        monotonic.return_value += CONDITION_DWELL_S
        coord._compute_condition(coord.data, **readings, rain_rate=3.0)
        assert coord.data[KEY_CURRENT_CONDITION] == entity.condition == "rainy"


# ===========================================================================
# Config Flow: Structure
# ===========================================================================


# Indoor rooms is a self-contained add/edit/remove mini-wizard (menu + CRUD
# sub-forms), mirroring the identical, unguarded room_* steps that have
# always existed in the Options flow's indoor_rooms_opt hub. Menu steps have
# no data schema to carry a back-button field, and the CRUD sub-forms loop
# back to their own hub rather than the outer linear step sequence, so the
# whole mini-wizard is exempt from the back-button convention.
ROOM_WIZARD_STEPS = {"indoor_rooms", "room_add", "room_edit", "room_form", "room_remove", "room_done"}


class TestConfigFlowStructure:
    """Verify config flow step definitions and translation coverage."""

    def test_all_steps_have_translations(self):
        with open("custom_components/ws_core/strings.json", encoding="utf-8") as f:
            strings = json.load(f)
        config_steps = set(strings.get("config", {}).get("step", {}).keys())
        # Every config step should have a title/description and data dict
        for step_id in config_steps:
            step = strings["config"]["step"][step_id]
            assert "title" in step or "data" in step, f"Step '{step_id}' has no title or data"

    def test_no_zambretti_toggle_in_features(self):
        """Zambretti should be non-disableable: no toggle in features step."""
        with open("custom_components/ws_core/strings.json", encoding="utf-8") as f:
            strings = json.load(f)
        features = strings["config"]["step"]["features"]["data"]
        assert "enable_zambretti" not in features, "Zambretti toggle should be removed"

    def test_go_back_in_all_non_user_steps(self):
        """Every config step except 'user' should have _go_back translation."""
        with open("custom_components/ws_core/strings.json", encoding="utf-8") as f:
            strings = json.load(f)
        for step_id, step_data in strings["config"]["step"].items():
            if step_id == "user":
                assert "_go_back" not in step_data.get("data", {}), "user step should NOT have _go_back"
            elif step_id in ROOM_WIZARD_STEPS:
                continue
            else:
                assert "_go_back" in step_data.get("data", {}), f"Step '{step_id}' missing _go_back"

    def test_exactly_one_last_step_true(self):
        """Only the alerts step should have last_step=True."""
        with open("custom_components/ws_core/config_flow.py") as f:
            content = f.read()
        assert content.count("last_step=True") == 1

    def test_options_error_section_exists(self):
        """v1.0.1 fix: options.error section for label translation."""
        with open("custom_components/ws_core/strings.json", encoding="utf-8") as f:
            strings = json.load(f)
        assert "error" in strings.get("options", {}), "options.error section missing"

    def test_strings_and_translations_in_sync(self):
        with open("custom_components/ws_core/strings.json", encoding="utf-8") as f:
            s = json.load(f)
        with open("custom_components/ws_core/translations/en.json", encoding="utf-8") as f:
            e = json.load(f)
        assert s == e


# ===========================================================================
# Config Flow: Back Button
# ===========================================================================


class TestConfigFlowBackButton:
    """Verify back button infrastructure."""

    def test_handle_back_exists(self):
        with open("custom_components/ws_core/config_flow.py") as f:
            content = f.read()
        assert "_handle_back" in content
        assert "_show_step" in content
        assert "_step_history" in content

    def test_back_check_in_all_non_user_steps(self):
        """Every non-user step handler should call _handle_back."""
        import re

        with open("custom_components/ws_core/config_flow.py") as f:
            content = f.read()
        # Only check within config flow class
        config_section = content[: content.find("class WSStationOptionsFlowHandler")]
        # Count steps with back check
        steps = re.findall(r"async def async_step_(\w+)", config_section)
        # See ROOM_WIZARD_STEPS module comment: exempt from the back-button
        # convention, same as the identical steps in the Options flow.
        non_user = [s for s in steps if s != "user" and s not in ROOM_WIZARD_STEPS]
        back_calls = config_section.count("_handle_back")
        assert back_calls >= len(non_user), f"Expected >= {len(non_user)} _handle_back calls, found {back_calls}"


# ===========================================================================
# Alert Accumulation
# ===========================================================================


class TestAlertAccumulation:
    """Verify alerts accumulate instead of overwriting."""

    def _run_alerts(self, coord, gust=5.0, rain=0.0, temp=20.0, gust_thr=17.0, rain_thr=20.0, freeze_thr=0.0):
        data = {
            KEY_NORM_WIND_GUST_MS: gust,
            KEY_RAIN_RATE_FILT: rain,
            KEY_NORM_TEMP_C: temp,
        }
        coord.entry_options = {
            "thresh_wind_gust_ms": gust_thr,
            "thresh_rain_rate_mmph": rain_thr,
            "thresh_freeze_c": freeze_thr,
        }
        # Call twice to satisfy ALERT_DEBOUNCE_ON_TICKS = 2
        coord._compute_health(data, datetime.now(UTC), [], [])
        coord._compute_health(data, datetime.now(UTC), [], [])
        coord._compute_health(data, datetime.now(UTC), [], [])
        return data

    def test_no_alerts(self):
        coord, _, _ = _make_coordinator()
        data = self._run_alerts(coord, gust=5.0, rain=0.0, temp=20.0)
        assert data[KEY_ALERT_STATE] == "clear"
        assert data["_active_alerts"] == []

    def test_nearby_lightning_raises_immediate_banner_warning(self):
        coord, _, _ = _make_coordinator()
        now = datetime.now(UTC)
        data = {
            KEY_LIGHTNING_PROXIMITY: "near",
            KEY_LIGHTNING_COUNT_1H: 1,
            KEY_LIGHTNING_CLEARANCE_MIN: 0,
        }
        coord._compute_health(data, now, [], [])
        assert data[KEY_ALERT_STATE] == "warning"
        assert data["_active_alerts"][0]["type"] == "lightning"
        assert "lightning" in data[KEY_ALERT_MESSAGE].lower()

    def test_nearby_lightning_warning_lingers_then_clears(self):
        coord, _, _ = _make_coordinator()
        now = datetime.now(UTC)
        coord._lightning_last_near_strike_ts = now - timedelta(minutes=29)
        data = {KEY_LIGHTNING_PROXIMITY: "clear", KEY_LIGHTNING_COUNT_1H: 1}
        coord._compute_health(data, now, [], [])
        assert data[KEY_ALERT_STATE] == "warning"

        coord._compute_health(data, now + timedelta(minutes=2), [], [])
        assert data[KEY_ALERT_STATE] == "clear"

    def test_heavy_rain_triggers_default_alert(self):
        coord, _, _ = _make_coordinator()
        data = {KEY_RAIN_RATE_FILT: 12.6}
        for _ in range(3):
            coord._compute_health(data, datetime.now(UTC), [], [])
        assert data[KEY_ALERT_STATE] == "warning"
        assert data["_active_alerts"][0]["type"] == "rain"

    def test_observed_lightning_overrides_cool_night_surface_score(self):
        coord, _, states = _make_coordinator()
        states["sun.sun"].state = "below_horizon"
        coord.fog_enabled = False
        coord.thunderstorm_enabled = True
        coord._lux_1h_ts = None
        coord._wind_ms_1h_ts = None
        coord._lux_1h_ago = None
        coord._wind_ms_1h_ago = None
        coord._lightning_last_near_strike_ts = datetime.now(UTC)
        data = {KEY_LIGHTNING_PROXIMITY: "near", KEY_LIGHTNING_COUNT_1H: 105}

        coord._compute_fog_and_thunderstorm(data, datetime.now(UTC), 17.8, 15.6, 0.9, 12.6)

        assert data[KEY_THUNDERSTORM_RISK] >= 90
        assert data["_thunderstorm_level"] == "high"
        assert "Nearby lightning observed" in data["_thunderstorm_factors"][0]

    def test_single_wind_alert(self):
        coord, _, _ = _make_coordinator()
        data = self._run_alerts(coord, gust=20.0)
        assert data[KEY_ALERT_STATE] == "warning"
        assert len(data["_active_alerts"]) == 1
        assert data["_active_alerts"][0]["type"] == "wind"

    def test_single_freeze_alert(self):
        coord, _, _ = _make_coordinator()
        data = self._run_alerts(coord, temp=-3.0)
        assert data[KEY_ALERT_STATE] == "advisory"
        assert len(data["_active_alerts"]) == 1
        assert "freeze" in data[KEY_ALERT_MESSAGE].lower()

    def test_wind_plus_rain(self):
        coord, _, _ = _make_coordinator()
        data = self._run_alerts(coord, gust=20.0, rain=25.0)
        assert data[KEY_ALERT_STATE] == "warning"
        assert len(data["_active_alerts"]) == 2
        assert "wind" in data[KEY_ALERT_MESSAGE].lower()
        assert "rain" in data[KEY_ALERT_MESSAGE].lower()

    def test_triple_alert(self):
        coord, _, _ = _make_coordinator()
        data = self._run_alerts(coord, gust=20.0, rain=25.0, temp=-2.0)
        assert data[KEY_ALERT_STATE] == "warning"
        assert len(data["_active_alerts"]) == 3
        # Pipe-separated
        assert "|" in data[KEY_ALERT_MESSAGE]

    def test_warning_beats_advisory(self):
        """With wind (warning) + freeze (advisory), state should be 'warning'."""
        coord, _, _ = _make_coordinator()
        data = self._run_alerts(coord, gust=20.0, temp=-2.0)
        assert data[KEY_ALERT_STATE] == "warning"
        assert data["_alert_icon"] == "mdi:weather-windy"

    def test_alert_attributes_populated(self):
        coord, _, _ = _make_coordinator()
        data = self._run_alerts(coord, gust=20.0)
        assert "_alert_icon" in data
        assert "_alert_color" in data
        assert "_active_alerts" in data

    def test_exact_thresholds_trigger(self):
        coord, _, _ = _make_coordinator()
        data = self._run_alerts(coord, gust=17.0, rain=20.0, temp=0.0)
        assert len(data["_active_alerts"]) == 3

    def test_just_below_thresholds_clear(self):
        coord, _, _ = _make_coordinator()
        data = self._run_alerts(coord, gust=16.9, rain=19.9, temp=0.1)
        assert data[KEY_ALERT_STATE] == "clear"
        assert len(data["_active_alerts"]) == 0


# ===========================================================================
# API Response Handling
# ===========================================================================


class TestAPIResponseHandling:
    """Verify coordinator handles bad/missing API responses gracefully."""

    def test_open_meteo_empty_response(self):
        """Coordinator should not crash on empty Open-Meteo response."""
        coord, _, _ = _make_coordinator()
        # Simulate an empty forecast response
        empty_response = {"daily": {}}
        # The coordinator's _fetch_forecast parses response; verify it handles missing keys
        data = {}
        # Call _compute_forecast if it exists
        if hasattr(coord, "_compute_forecast"):
            try:
                coord._compute_forecast(data, datetime.now(UTC), empty_response)
            except (KeyError, TypeError):
                pytest.fail("_compute_forecast crashed on empty response")

    def test_coordinator_handles_none_rain_rate(self):
        """Rain rate can be None (no rain sensor or filtered value)."""
        coord, _, _ = _make_coordinator()
        data = {
            KEY_NORM_WIND_GUST_MS: 5.0,
            KEY_RAIN_RATE_FILT: None,
            KEY_NORM_TEMP_C: 20.0,
        }
        coord.entry_options = {}
        # Should not crash with None rain_rate
        try:
            coord._compute_health(data, datetime.now(UTC), [], [])
        except (TypeError, ValueError):
            pytest.fail("_compute_health crashed on None rain_rate")

    def test_coordinator_handles_string_values(self):
        """Some HA sensors report string values that need float conversion."""
        coord, _, states = _make_coordinator()
        states["sensor.temp"] = _make_state("unavailable", "degC")
        data = {}
        now = datetime.now(UTC)
        tc, *_ = coord._compute_raw_readings(data, now)
        assert tc is None  # Should gracefully return None, not crash


# ===========================================================================
# Sensor Entity Creation
# ===========================================================================


class TestSensorEntities:
    """Verify sensor descriptors and entity registration."""

    def test_feature_toggle_map_zambretti_gating(self):
        """The Zambretti forecast text and current condition are always enabled
        (not gated). The Zambretti number is opt-in via Advanced Sensors (v1.6.2)."""
        try:
            from custom_components.ws_core.const import (
                CONF_ENABLE_ADVANCED_SENSORS,
                KEY_CURRENT_CONDITION,
                KEY_ZAMBRETTI_FORECAST,
                KEY_ZAMBRETTI_NUMBER,
            )
            from custom_components.ws_core.sensor import _FEATURE_TOGGLE_MAP

            # Forecast text + current condition stay always-on
            assert KEY_ZAMBRETTI_FORECAST not in _FEATURE_TOGGLE_MAP
            assert KEY_CURRENT_CONDITION not in _FEATURE_TOGGLE_MAP
            # Numeric Zambretti is now gated by the Advanced Sensors toggle
            assert _FEATURE_TOGGLE_MAP.get(KEY_ZAMBRETTI_NUMBER) == CONF_ENABLE_ADVANCED_SENSORS
        except (ImportError, AttributeError):
            # Fallback: check source code directly (sensor.py may not import
            # under the pinned HA test stub)
            with open("custom_components/ws_core/sensor.py", encoding="utf-8") as f:
                content = f.read()
            toggle_block = content[content.find("_FEATURE_TOGGLE_MAP") : content.find("toggle_key = ")]
            assert "KEY_ZAMBRETTI_FORECAST" not in toggle_block
            assert "KEY_CURRENT_CONDITION" not in toggle_block
            assert "KEY_ZAMBRETTI_NUMBER: CONF_ENABLE_ADVANCED_SENSORS" in toggle_block

    def test_all_sensor_keys_have_unique_slugs(self):
        """Every sensor slug override should be unique."""
        import re

        with open("custom_components/ws_core/sensor.py", encoding="utf-8") as f:
            content = f.read()
        block = content[content.find("overrides = {") : content.find("return overrides[key]")]
        slugs = re.findall(r':\s*"(\w+)"', block)
        assert len(slugs) == len(set(slugs)), f"Duplicate slugs found: {[s for s in slugs if slugs.count(s) > 1]}"

    def test_no_switch_for_zambretti(self):
        """Zambretti switch should be removed from FEATURE_SWITCHES."""
        try:
            from custom_components.ws_core.switch import FEATURE_SWITCHES

            conf_keys = [sw.conf_key for sw in FEATURE_SWITCHES]
            assert CONF_ENABLE_ZAMBRETTI not in conf_keys
        except (ImportError, AttributeError):
            with open("custom_components/ws_core/switch.py") as f:
                content = f.read()
            assert "CONF_ENABLE_ZAMBRETTI" not in content


# ===========================================================================
# Diagnostics
# ===========================================================================


class TestDiagnostics:
    """Verify diagnostics output."""

    def test_diagnostics_returns_valid_dict(self):
        import asyncio

        from custom_components.ws_core.coordinator import WSStationCoordinator, WSStationRuntime
        from custom_components.ws_core.diagnostics import async_get_config_entry_diagnostics

        hass = MagicMock()
        entry = MagicMock()
        entry.title = "My Weather Station"
        entry.data = {CONF_SOURCES: SOURCES}
        entry.options = {CONF_SOURCES: {"temperature": "sensor.outdoor_updated"}}
        entry.entry_id = "test_entry_123"

        # Create a mock coordinator
        coord = MagicMock(spec=WSStationCoordinator)
        coord.data = {KEY_DATA_QUALITY: "OK", KEY_SENSOR_QUALITY_FLAGS: []}
        coord.runtime = WSStationRuntime()

        entry.runtime_data = coord
        hass.states.get = lambda eid: _make_state("22.0", "degC")

        result = asyncio.run(async_get_config_entry_diagnostics(hass, entry))

        import json

        with open("custom_components/ws_core/manifest.json", encoding="utf-8") as f:
            expected_version = json.load(f)["version"]

        assert isinstance(result, dict)
        assert result["title"] == "My Weather Station"
        assert result["sources"] == entry.options[CONF_SOURCES]
        assert result["version"] == expected_version
        assert "entry_data" in result
        assert "sensor_stats" in result
        assert "runtime" in result
        assert result["data_quality"] == "OK"

    def test_diagnostics_redacts_coords(self):
        from custom_components.ws_core.diagnostics import REDACTED, _redact

        data = {"forecast_lat": 37.9, "forecast_lon": 23.7, "name": "Test"}
        redacted = _redact(dict(data))
        assert redacted["forecast_lat"] == REDACTED
        assert redacted["forecast_lon"] == REDACTED
        assert redacted["name"] == "Test"

    def test_diagnostics_redacts_all_credentials(self):
        """No credential-bearing key may survive in diagnostics output."""
        from custom_components.ws_core.diagnostics import REDACTED, _redact

        secrets = {
            "forecast_api_key": "abc123",
            "wu_api_key": "wu-secret",
            "wc_api_key": "wc-secret",
            "pws_api_key": "pws-secret",
            "wow_auth_key": "wow-secret",
            "awekas_password": "hunter2",
            "owm_stations_api_key": "owm-secret",
            "windy_api_key": "windy-secret",
            "cwop_passcode": "12345",
            "tomorrow_io_key": "tio-secret",
            # nested per-network block must be redacted too
            "nested": {"pws_api_key": "nested-secret", "prefix": "ws"},
            # non-secret fields must be preserved
            "prefix": "ws",
            "elevation": 120,
        }
        redacted = _redact(dict(secrets))
        for key in (
            "forecast_api_key",
            "wu_api_key",
            "wc_api_key",
            "pws_api_key",
            "wow_auth_key",
            "awekas_password",
            "owm_stations_api_key",
            "windy_api_key",
            "cwop_passcode",
            "tomorrow_io_key",
        ):
            assert redacted[key] == REDACTED, f"{key} leaked"
        assert redacted["nested"]["pws_api_key"] == REDACTED
        assert redacted["nested"]["prefix"] == "ws"
        assert redacted["prefix"] == "ws"
        assert redacted["elevation"] == 120

        # No original secret VALUE should appear anywhere in the serialized output.
        import json as _json

        blob = _json.dumps(redacted)
        for leaked in ("abc123", "wu-secret", "hunter2", "nested-secret", "windy-secret"):
            assert leaked not in blob

    def test_diagnostics_handles_no_coordinator(self):
        import asyncio

        from custom_components.ws_core.diagnostics import async_get_config_entry_diagnostics

        hass = MagicMock()
        entry = MagicMock()
        entry.title = "Test"
        entry.data = {CONF_SOURCES: {}}
        entry.options = {}
        entry.entry_id = "missing"
        entry.runtime_data = None
        hass.states.get = lambda eid: None

        result = asyncio.run(async_get_config_entry_diagnostics(hass, entry))
        assert result["data_quality"] is None
        assert result["runtime"] == {}


# ===========================================================================
# Version Consistency
# ===========================================================================


class TestVersionConsistency:
    def _manifest_version(self):
        with open("custom_components/ws_core/manifest.json", encoding="utf-8") as f:
            return json.load(f)["version"]

    def test_manifest_version(self):
        """Manifest version must be a valid semver string."""
        v = self._manifest_version()
        assert v and len(v.split(".")) == 3, f"Invalid manifest version: {v!r}"

    def test_diagnostics_version(self):
        """diagnostics must report the same version as manifest.json (read at runtime)."""
        v = self._manifest_version()
        from custom_components.ws_core.diagnostics import _VERSION, _integration_version

        assert v == _VERSION, f"diagnostics _VERSION {_VERSION!r} != manifest {v!r}"
        assert _integration_version() == v

    def test_pyproject_version(self):
        """pyproject.toml must match manifest.json version."""
        v = self._manifest_version()
        with open("pyproject.toml") as f:
            content = f.read()
        assert f'version = "{v}"' in content, f"pyproject.toml does not contain version {v!r}"

    def test_const_version(self):
        """const.py _INTEGRATION_VERSION must match manifest.json version."""
        v = self._manifest_version()
        from custom_components.ws_core.const import _INTEGRATION_VERSION

        assert v == _INTEGRATION_VERSION, f"const _INTEGRATION_VERSION {_INTEGRATION_VERSION!r} != manifest {v!r}"


class TestOptionsFlowSourceValidation:
    """Regression tests for the options flow (issues #70 and #71)."""

    @staticmethod
    def _make_flow(sources, states):
        from custom_components.ws_core import config_flow as cf

        class _State:
            def __init__(self, s):
                self.state = s
                self.attributes = {}

        hass = MagicMock()
        hass.config.latitude = 47.8358
        hass.config.longitude = 1.9507
        hass.config.elevation = 100
        hass.states.get = lambda eid: _State(states[eid]) if eid in states else None
        hass.states.async_all = lambda: [type("S", (), {"entity_id": e, "attributes": {}})() for e in states]

        entry = MagicMock()
        entry.data = {CONF_SOURCES: dict(sources)}
        entry.options = {}

        class _Flow(cf.WSStationOptionsFlowHandler):
            pass

        # config_entry is a read-only property on the real OptionsFlow base.
        _Flow.config_entry = property(lambda self: entry)
        flow = _Flow()
        flow.hass = hass
        flow._opt = {}
        return flow

    def test_required_sources_opt_validates_without_attribute_error(self):
        """Issue #70: submitting source sensors in the options flow must not raise.

        ``_validate_numeric_sensor`` used to live only on the config-flow class, so
        the options flow raised AttributeError -> HA's 'Unknown error occurred'.
        """
        from custom_components.ws_core.const import REQUIRED_SOURCES

        sources = {k: f"sensor.{k}" for k in REQUIRED_SOURCES}
        states = {f"sensor.{k}": "1.0" for k in REQUIRED_SOURCES}
        flow = self._make_flow(sources, states)

        import asyncio

        res = asyncio.run(flow.async_step_required_sources_opt(dict(sources)))
        # No exception, advances to the next step with no errors.
        assert res.get("errors") in (None, {})
        assert res.get("type") in ("form", None) or res.get("step_id")

        # A missing/non-numeric sensor returns a field error rather than crashing.
        bad = dict(sources)
        bad[REQUIRED_SOURCES[0]] = "sensor.does_not_exist"
        res2 = asyncio.run(flow.async_step_required_sources_opt(bad))
        assert res2["errors"][REQUIRED_SOURCES[0]] == "entity_not_found"

    def test_options_init_schema_accepts_empty_forecast_entity(self):
        """Issue #71: the options 'init' schema must validate when no weather entity is set.

        An empty weather EntitySelector default raised 'Entity is neither a valid
        entity ID nor a valid UUID', blocking the whole dialog.
        """
        import asyncio

        from voluptuous import UNDEFINED

        from custom_components.ws_core.const import (
            CONF_FORECAST_ENTITY,
            REQUIRED_SOURCES,
        )

        sources = {k: f"sensor.{k}" for k in REQUIRED_SOURCES}
        states = {f"sensor.{k}": "1.0" for k in REQUIRED_SOURCES}
        flow = self._make_flow(sources, states)

        res = asyncio.run(flow.async_step_forecast(None))
        schema = res["data_schema"]

        # Build the payload the frontend submits, omitting the (empty) weather entity.
        user_input = {}
        for marker in schema.schema:
            key = marker.schema
            if key == CONF_FORECAST_ENTITY:
                continue
            default = marker.default
            if callable(default):
                try:
                    default = default()
                except Exception:
                    default = None
            if default is UNDEFINED or default is None:
                continue
            user_input[key] = default

        # Must not raise vol.Invalid for the empty weather entity.
        schema(user_input)


class TestDeviceRegistrySetup:
    """Issue #163: Ensure device registry setup converts AwesomeVersion to str."""

    async def test_setup_entry_sw_version_with_unmigrated_device(self, hass):
        """Device registry update must not raise AwesomeVersionCompareException when sw_version is None."""
        from awesomeversion import AwesomeVersion, AwesomeVersionCompareException
        from homeassistant.helpers import device_registry as dr

        try:
            from pytest_homeassistant.common import MockConfigEntry
        except ImportError:
            from pytest_homeassistant_custom_component.common import MockConfigEntry

        from custom_components.ws_core import async_setup_entry
        from custom_components.ws_core.const import DOMAIN

        dev_reg = dr.async_get(hass)
        entry_id = "test_entry_issue_163"

        entry = MockConfigEntry(
            domain=DOMAIN,
            entry_id=entry_id,
            title="Weather Station",
            data={
                CONF_SOURCES: SOURCES,
                CONF_ELEVATION_M: 50.0,
                CONF_HEMISPHERE: "northern",
                CONF_CLIMATE_REGION: "mediterranean",
                CONF_STALENESS_S: 900,
                CONF_FORECAST_ENABLED: False,
                CONF_ENABLE_ZAMBRETTI: True,
            },
            options={},
        )
        entry.add_to_hass(hass)

        # Simulate existing device with sw_version=None in device registry
        existing_device = dev_reg.async_get_or_create(
            config_entry_id=entry_id,
            identifiers={(DOMAIN, entry_id)},
            name="Weather Station",
            manufacturer="Weather Station Core",
            model="Derived Weather Package",
            sw_version=None,
        )
        assert existing_device.sw_version is None

        # Verify that passing AwesomeVersion directly triggers the crash when old.sw_version is None
        with pytest.raises(AwesomeVersionCompareException):
            dev_reg.async_get_or_create(
                config_entry_id=entry_id,
                identifiers={(DOMAIN, entry_id)},
                sw_version=AwesomeVersion("2.10.1"),
            )

        # Now test that async_setup_entry successfully updates the device without crashing
        mock_integration = MagicMock()
        mock_integration.version = AwesomeVersion("2.10.1")

        with (
            patch("custom_components.ws_core.coordinator.WSStationCoordinator") as mock_coord_cls,
            patch("custom_components.ws_core.async_get_integration", return_value=mock_integration),
            patch.object(hass.config_entries, "async_forward_entry_setups", return_value=True),
        ):
            mock_coord = mock_coord_cls.return_value

            async def _start():
                pass

            mock_coord.async_start = _start

            result = await async_setup_entry(hass, entry)
            assert result is True

        updated_device = next(
            device
            for device in dr.async_entries_for_config_entry(dev_reg, entry_id)
            if (DOMAIN, entry_id) in device.identifiers
        )
        assert updated_device is not None
        assert updated_device.sw_version == "2.10.1"
        assert isinstance(updated_device.sw_version, str)

    async def test_setup_entry_sw_version_fallback_when_version_is_none(self, hass):
        """sw_version falls back to 'unknown' string if integration.version is None."""
        from homeassistant.helpers import device_registry as dr

        try:
            from pytest_homeassistant.common import MockConfigEntry
        except ImportError:
            from pytest_homeassistant_custom_component.common import MockConfigEntry

        from custom_components.ws_core import async_setup_entry
        from custom_components.ws_core.const import DOMAIN

        dev_reg = dr.async_get(hass)
        entry_id = "test_entry_version_none"

        entry = MockConfigEntry(
            domain=DOMAIN,
            entry_id=entry_id,
            title="Weather Station",
            data={
                CONF_SOURCES: SOURCES,
                CONF_ELEVATION_M: 50.0,
                CONF_HEMISPHERE: "northern",
                CONF_CLIMATE_REGION: "mediterranean",
                CONF_STALENESS_S: 900,
                CONF_FORECAST_ENABLED: False,
                CONF_ENABLE_ZAMBRETTI: True,
            },
            options={},
        )
        entry.add_to_hass(hass)

        mock_integration = MagicMock()
        mock_integration.version = None

        with (
            patch("custom_components.ws_core.coordinator.WSStationCoordinator") as mock_coord_cls,
            patch("custom_components.ws_core.async_get_integration", return_value=mock_integration),
            patch.object(hass.config_entries, "async_forward_entry_setups", return_value=True),
        ):
            mock_coord = mock_coord_cls.return_value

            async def _start():
                pass

            mock_coord.async_start = _start

            result = await async_setup_entry(hass, entry)
            assert result is True

        device = next(
            device
            for device in dr.async_entries_for_config_entry(dev_reg, entry_id)
            if (DOMAIN, entry_id) in device.identifiers
        )
        assert device is not None
        assert device.sw_version == "unknown"
