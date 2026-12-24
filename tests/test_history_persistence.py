"""Tests for rolling-window history + accumulator persistence (issue #16).

Verifies that _dump_history_state / _restore_history_state round-trip the 24h
deques and daily accumulators, that 24h windows are pruned on restore, and that
daily accumulators only continue when the saved date is still today.
"""

from __future__ import annotations

import os
import sys
from collections import deque
from datetime import timedelta
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from homeassistant.util import dt as dt_util


def _coord():
    """Minimal coordinator instance with the fields the history methods touch."""
    from custom_components.ws_core.coordinator import WSStationCoordinator, WSStationRuntime

    with patch.object(WSStationCoordinator, "__init__", lambda self, *a, **kw: None):
        c = WSStationCoordinator.__new__(WSStationCoordinator)
    c.runtime = WSStationRuntime()
    # accumulator fields
    c._rain_today_mm = 0.0
    c._rain_today_date = ""
    c._rain_today_last_total = None
    c._rain_prev_day_mm = 0.0
    c._rain_prev_day_date = ""
    c._wind_run_km = 0.0
    c._wind_run_date = ""
    c._chill_hours_today = 0.0
    c._chill_hours_today_date = ""
    c._chill_hours_season = 0.0
    c._chill_hours_season_date = ""
    # v2.0 accumulators persisted by _dump_history_state
    c._wind_run_month_km = 0.0
    c._wind_run_month_key = ""
    c._rain_this_week_mm = 0.0
    c._rain_this_week_isoweek = ""
    c._rain_this_week_last_total = None
    c._rain_this_month_mm = 0.0
    c._rain_this_month_key = ""
    c._rain_this_month_last_total = None
    c._rain_this_year_mm = 0.0
    c._rain_this_year_key = ""
    c._rain_this_year_last_total = None
    c._temp_high_year = None
    c._temp_low_year = None
    c._temp_year_key = ""
    c._temp_high_all_time = None
    c._temp_low_all_time = None
    c._temp_high_week = None
    c._temp_low_week = None
    c._temp_week_isoweek = ""
    c._temp_high_month = None
    c._temp_low_month = None
    c._temp_month_key = ""
    c._gust_max_month = None
    c._gust_month_key = ""
    c._gust_max_year = None
    c._gust_year_key = ""
    c._gust_max_all_time = None
    c._hdd_today = 0.0
    c._hdd_today_date = ""
    c._hdd_today_samples = 0
    c._cdd_today = 0.0
    c._cdd_today_date = ""
    c._cdd_today_samples = 0
    c._gdd_today = 0.0
    c._gdd_today_date = ""
    c._hdd_season = 0.0
    c._hdd_season_key = ""
    c._cdd_season = 0.0
    c._cdd_season_key = ""
    c._gdd_season = 0.0
    c._gdd_season_key = ""
    c._solar_energy_today_whm2 = 0.0
    c._solar_energy_date = ""
    c._solar_energy_previous_whm2 = 0.0
    c._solar_energy_previous_date = ""
    # v2.0 max rain rate over rolling 24h window (issue #139)
    c._rain_rate_history_24h = deque()
    # v2.7 snow accumulation (opt-in)
    c._snow_today_cm = 0.0
    c._snow_today_date = ""
    c._snow_gauge_today_cm = 0.0
    c._snow_model_today_cm = 0.0
    c._snow_model_last_ts = 0.0
    c._snow_model_buckets = []
    c._snow_this_month_cm = 0.0
    c._snow_this_month_key = ""
    c._snow_this_year_cm = 0.0
    c._snow_this_year_key = ""
    c._snowiest_day_cm = 0.0
    c._snowiest_day_date = ""
    return c


class TestHistoryRoundTrip:
    def test_deques_and_accumulators_roundtrip(self):
        src = _coord()
        now = dt_util.utcnow()
        today = dt_util.now().strftime("%Y-%m-%d")
        for i in range(3):
            ts = now - timedelta(minutes=10 * i)
            src.runtime.temp_history_24h.append((ts, 20.0 + i))
            src.runtime.gust_history_24h.append((ts, 5.0 + i))
            src.runtime.rain_total_history_24h.append((ts, 100.0 + i))
            src._rain_rate_history_24h.append((ts, 2.0 + i))
        src.runtime.pressure_history.extend(
            (now - timedelta(minutes=minutes), value) for minutes, value in [(40, 1010.0), (15, 1011.0), (0, 1012.0)]
        )
        src._rain_today_mm = 12.5
        src._rain_today_date = today
        src._rain_today_last_total = 137.0
        src._wind_run_km = 42.0
        src._wind_run_date = today
        src._chill_hours_today = 3.5
        src._chill_hours_today_date = today
        src._chill_hours_season = 120.0
        src._chill_hours_season_date = today

        blob = src._dump_history_state()

        dst = _coord()
        dst._restore_history_state(blob)

        assert len(dst.runtime.temp_history_24h) == 3
        assert [round(v, 1) for _, v in dst.runtime.temp_history_24h] == [20.0, 21.0, 22.0]
        assert [round(v, 1) for _, v in dst._rain_rate_history_24h] == [2.0, 3.0, 4.0]
        assert dst.runtime.pressure_history == src.runtime.pressure_history
        assert dst._rain_today_mm == 12.5
        assert dst._rain_today_last_total == 137.0
        assert dst._wind_run_km == 42.0
        assert dst._chill_hours_today == 3.5
        assert dst._chill_hours_season == 120.0

    def test_old_24h_entries_pruned_on_restore(self):
        src = _coord()
        now = dt_util.utcnow()
        # one fresh, one 30h old (outside the 24h window)
        src.runtime.temp_history_24h.append((now - timedelta(hours=30), 10.0))
        src.runtime.temp_history_24h.append((now - timedelta(hours=1), 21.0))
        blob = src._dump_history_state()

        dst = _coord()
        dst._restore_history_state(blob)
        temps = [v for _, v in dst.runtime.temp_history_24h]
        assert temps == [21.0]  # the 30h-old sample was pruned

    def test_accumulator_not_restored_on_new_day(self):
        src = _coord()
        # saved under yesterday's date
        yesterday = (dt_util.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        src._rain_today_mm = 9.9
        src._rain_today_date = yesterday
        src._wind_run_km = 50.0
        src._wind_run_date = yesterday
        # Solar is special: yesterday's completed irradiation must be promoted
        # into the previous-day slot for daily Penman-Monteith.
        src._solar_energy_today_whm2 = 4800.0
        src._solar_energy_date = yesterday
        blob = src._dump_history_state()

        dst = _coord()
        dst._restore_history_state(blob)
        # New day -> ordinary daily accumulators do not carry over.
        assert dst._rain_today_mm == 0.0
        assert dst._rain_today_date == ""
        assert dst._wind_run_km == 0.0
        # But completed solar irradiation is retained explicitly as yesterday.
        assert dst._solar_energy_today_whm2 == 0.0
        assert dst._solar_energy_previous_whm2 == 4800.0
        assert dst._solar_energy_previous_date == yesterday

    def test_empty_blob_is_safe(self):
        dst = _coord()
        dst._restore_history_state({})
        dst._restore_history_state(None)
        assert dst._rain_today_mm == 0.0
        assert len(dst.runtime.temp_history_24h) == 0
        assert len(dst._rain_rate_history_24h) == 0

    def test_rain_rate_max_24h_survives_restart(self):
        """Regression test for issue #139: rain rate max 24h reset to zero on
        every HA restart because its rolling-window deque lived only in memory
        and was never included in the history store's dump/restore pair."""
        src = _coord()
        now = dt_util.utcnow()
        # A rain burst peaked at 45 mm/h an hour ago; current rate has since
        # dropped back to near zero.
        src._rain_rate_history_24h.append((now - timedelta(hours=1), 45.0))
        src._rain_rate_history_24h.append((now - timedelta(minutes=1), 0.2))
        blob = src._dump_history_state()

        dst = _coord()
        dst._restore_history_state(blob)
        rates = [v for _, v in dst._rain_rate_history_24h]
        assert max(rates) == 45.0

    def test_rain_rate_history_pruned_on_restore(self):
        src = _coord()
        now = dt_util.utcnow()
        src._rain_rate_history_24h.append((now - timedelta(hours=30), 60.0))  # stale peak
        src._rain_rate_history_24h.append((now - timedelta(hours=1), 5.0))
        blob = src._dump_history_state()

        dst = _coord()
        dst._restore_history_state(blob)
        rates = [v for _, v in dst._rain_rate_history_24h]
        assert rates == [5.0]  # the 30h-old peak is outside the window

    def test_corrupt_entries_skipped(self):
        dst = _coord()
        blob = {
            "temp_history_24h": [["not-a-date", 1.0], [dt_util.utcnow().isoformat(), 22.0], ["x"]],
            "pressure_history": ["bad", 1009.0],
            "pressure_history_ts": dt_util.utcnow().isoformat(),
        }
        dst._restore_history_state(blob)
        assert [v for _, v in dst.runtime.temp_history_24h] == [22.0]
        assert [v for _, v in dst.runtime.pressure_history] == [1009.0]

    def test_season_chill_persists_across_days(self):
        src = _coord()
        yesterday = (dt_util.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        src._chill_hours_season = 200.0
        src._chill_hours_season_date = yesterday
        blob = src._dump_history_state()

        dst = _coord()
        dst._restore_history_state(blob)
        # Season total carries across days (its own reset logic handles rollover).
        assert dst._chill_hours_season == 200.0
        assert dst._chill_hours_season_date == yesterday

    def test_temp_year_all_time_roundtrip(self):
        """Yearly/all-time temperature extremes (issue #124) survive a restart."""
        src = _coord()
        this_year = dt_util.now().strftime("%Y")
        src._temp_high_year = 32.5
        src._temp_low_year = -8.0
        src._temp_year_key = this_year
        src._temp_high_all_time = 41.0
        src._temp_low_all_time = -19.5
        blob = src._dump_history_state()

        dst = _coord()
        dst._restore_history_state(blob)
        assert dst._temp_high_year == 32.5
        assert dst._temp_low_year == -8.0
        assert dst._temp_year_key == this_year
        assert dst._temp_high_all_time == 41.0
        assert dst._temp_low_all_time == -19.5

    def test_temp_year_restored_even_when_stale_still_carries_value(self):
        """A year_key from before Jan 1st is still restored as-is; the coordinator's

        own rollover check (in _update_temp_year_all_time) is what resets it on the
        first reading of the new year, not the restore step itself.
        """
        src = _coord()
        src._temp_high_year = 30.0
        src._temp_low_year = -10.0
        src._temp_year_key = "2020"
        src._temp_high_all_time = 35.0
        src._temp_low_all_time = -15.0
        blob = src._dump_history_state()

        dst = _coord()
        dst._restore_history_state(blob)
        assert dst._temp_year_key == "2020"
        assert dst._temp_high_year == 30.0
        assert dst._temp_high_all_time == 35.0

    def test_temp_all_time_empty_blob_is_none(self):
        dst = _coord()
        dst._restore_history_state({})
        assert dst._temp_high_year is None
        assert dst._temp_low_year is None
        assert dst._temp_year_key == ""
        assert dst._temp_high_all_time is None
        assert dst._temp_low_all_time is None

    def test_temp_week_month_roundtrip(self):
        """Weekly/monthly temperature extremes (issue #127) survive a restart when
        the saved period key still matches the current period."""
        src = _coord()
        this_week = dt_util.now().strftime("%G-W%V")
        this_month = dt_util.now().strftime("%Y-%m")
        src._temp_high_week = 22.0
        src._temp_low_week = 5.0
        src._temp_week_isoweek = this_week
        src._temp_high_month = 28.0
        src._temp_low_month = -2.0
        src._temp_month_key = this_month
        blob = src._dump_history_state()

        dst = _coord()
        dst._restore_history_state(blob)
        assert dst._temp_high_week == 22.0
        assert dst._temp_low_week == 5.0
        assert dst._temp_week_isoweek == this_week
        assert dst._temp_high_month == 28.0
        assert dst._temp_low_month == -2.0
        assert dst._temp_month_key == this_month

    def test_temp_week_month_not_restored_when_period_stale(self):
        src = _coord()
        src._temp_high_week = 22.0
        src._temp_week_isoweek = "2020-W01"
        src._temp_high_month = 28.0
        src._temp_month_key = "2020-01"
        blob = src._dump_history_state()

        dst = _coord()
        dst._restore_history_state(blob)
        assert dst._temp_high_week is None
        assert dst._temp_week_isoweek == ""
        assert dst._temp_high_month is None
        assert dst._temp_month_key == ""

    def test_gust_month_year_all_time_roundtrip(self):
        """Monthly/yearly/all-time gust max (issue #127) survive a restart."""
        src = _coord()
        this_month = dt_util.now().strftime("%Y-%m")
        this_year = dt_util.now().strftime("%Y")
        src._gust_max_month = 18.0
        src._gust_month_key = this_month
        src._gust_max_year = 24.0
        src._gust_year_key = this_year
        src._gust_max_all_time = 30.0
        blob = src._dump_history_state()

        dst = _coord()
        dst._restore_history_state(blob)
        assert dst._gust_max_month == 18.0
        assert dst._gust_month_key == this_month
        assert dst._gust_max_year == 24.0
        assert dst._gust_year_key == this_year
        assert dst._gust_max_all_time == 30.0

    def test_gust_month_year_not_restored_when_period_stale_but_all_time_is(self):
        src = _coord()
        src._gust_max_month = 18.0
        src._gust_month_key = "2020-01"
        src._gust_max_year = 24.0
        src._gust_year_key = "2020"
        src._gust_max_all_time = 30.0
        blob = src._dump_history_state()

        dst = _coord()
        dst._restore_history_state(blob)
        assert dst._gust_max_month is None
        assert dst._gust_month_key == ""
        assert dst._gust_max_year is None
        assert dst._gust_year_key == ""
        assert dst._gust_max_all_time == 30.0

    def test_snowiest_day_record_roundtrip(self):
        """All-time snowiest-day record (issue #144) survives a restart, with
        its date, and is restored unconditionally like the other all-time
        extremes."""
        src = _coord()
        src._snowiest_day_cm = 42.5
        src._snowiest_day_date = "2020-12-24"
        blob = src._dump_history_state()

        dst = _coord()
        dst._restore_history_state(blob)
        assert dst._snowiest_day_cm == 42.5
        assert dst._snowiest_day_date == "2020-12-24"
