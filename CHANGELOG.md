# Changelog

All notable changes to Weather Station Core are documented here.

## [3.1.3] - 2026-12-29

### Fixed

- **THW and THSW in hot, windy weather ([#235](https://github.com/kmich/ha_ws_core/issues/235)).** The old formula cooled the air by about 1 °F per mph of wind however hot it was, so 100 °F at 50% humidity in strong wind could read below 80 °F. Both sensors now follow Davis's method: wind cools in mild weather and warms once the air is hotter than skin, and THSW accounts for sun angle, cloudiness, latitude and elevation. [Formulas and differences from a Davis console](https://kmich.github.io/ha_ws_core/science/#davis-thw-and-thsw-indices). **Upgrade note:** THW and THSW are now calculated at every temperature instead of only from 27 °C and 40% humidity. Expect a step in recorded history, and values over MQTT and exports all year. `formula_applies` is always `true` for these two. THSW can read slightly below THW at night and under heavy overcast.

## [3.1.2] - 2026-12-24

### Fixed

- **Snow sensors with an unheated rain gauge ([#232](https://github.com/kmich/ha_ws_core/issues/232)).** Snow collects in an unheated gauge, which reads zero until it melts, so the snow sensors showed nothing. While the gauge is dry, they now use Open-Meteo's 15-minute snowfall for your coordinates, unless the station's wet-bulb temperature is too warm for snow. Snow Today is the larger of the gauge and Open-Meteo totals, never their sum. A `source` attribute on the Precipitation Phase and Snow Today sensors shows which one was used. This needs the sensor sanity check (on by default) or adaptive calibration; with both off, only the gauge is used. The snow depth is a model estimate, and the rain sensors are unchanged.

## [3.1.1] - 2026-12-12

### Fixed

- **Current condition sunrise and sunset ([#227](https://github.com/kmich/ha_ws_core/issues/227)).** The sensor uses Home Assistant's calculated event times. It can show Sunrise for 30 minutes after sunrise and Sunset for 30 minutes before sunset. Low winter sun no longer triggers either label around midday.

## [3.1.0] - 2026-12-05

### Weather calculations and forecasts

- The raw pressure trend now reports hPa per hour using the actual sample times. The three-hour tendency still feeds Zambretti, thunderstorm risk and Pattern Forecast. **Upgrade note:** recorded history retains the old scale. For a custom threshold tuned to 3.0.2 readings, divide the threshold by three to preserve its sensitivity. A threshold chosen in physical hPa/h can stay as configured. **Re-import the Storm Alert blueprint:** an old copy keeps a -1.6 threshold that is now three times less sensitive.
- The `change_3h_hpa` and `change_3h` attributes of the Pressure Trend sensor now report the fitted three-hour tendency. They previously reported the change across the configured trend window, which can be up to six hours. The Pressure Change Window sensor still reports that window change.
- Rolling temperature, gust, rain and wind-direction statistics expire during outages. Calm winds no longer contribute parked vane bearings to the 24-hour direction. Opposing winds with a zero resultant have no dominant bearing.
- Hourly evapotranspiration integrates the daylight fraction of the hour. Growing-degree days stay capped when the overnight minimum exceeds the crop cap. Wet-bulb temperature equals air temperature at saturation. Light snowfall accumulates before display rounding, including when a station updates several times per minute.
- MET Norway daily rain totals use the full precipitation interval and apportion intervals that cross local midnight. Pirate Weather reports liquid-water equivalent for mixed precipitation when the forecast supports it. Snow showers, heavy rain, mixed NWS phrases (including "Rain And Snow") and Météo Concept conditions have corrected mappings.
- Forecast skill scoring uses distinct hours within the six-hour window and the matching local date. An unobserved dry spell cannot train the rain model. An empty provider response preserves the last successful cache for its normal validity period.
- Legacy Home Assistant weather entities with subdaily forecasts feed hourly rows. Unsupported explicit units and non-finite measurements yield missing values. Sea-temperature coordinates can be set on the equator or prime meridian.

### Integration, automation and maintenance

- MQTT discovery retries incomplete publication and cleans up the configured station prefix on unload. Diagnostics use the effective source mapping and redact Windy and OpenWeatherMap station IDs. Upload failures omit server response bodies from logs.
- Missing wind or rain readings suspend the Canadian Fire Weather Index. Missing rain readings also suspend the daily irrigation deficit.
- The irrigation blueprint checks both inputs before opening a zone and converts inches to the selected millimetre threshold. Frost and freeze alerts compare Fahrenheit or kelvin observations against their Celsius thresholds. Re-import these blueprints to update installed copies.
- UTCI at 0 °C now shows slight cold stress. The heat and wind blueprints handle display units, the storm alert preserves its three-hour drop threshold, and the lightning notification reports the last detection. The fire guide documents the fixed drought factor used by McArthur FFDI.
- Pattern Forecast wind-history replay visits only the readings overlapping each five-minute bin. The test socket workaround now applies only on Windows. The manual release workflow tags the commit used to build the ZIP.

## [3.0.2] - 2026-12-04

### Fixed

- **Weather Underground uploads ([#224](https://github.com/kmich/ha_ws_core/issues/224)).** Uploads include the UV index and measured solar radiation in W/m² when available. If the measured reading is unavailable, stations with the existing illuminance fallback enabled can upload an estimate from their mapped lux sensor. Zero readings are sent and missing readings are omitted.

## [3.0.1] - 2026-11-23

### Fixed

- **Temperature anomaly comparisons ([#216](https://github.com/kmich/ha_ws_core/issues/216)).** The 30-day and historical-normal sensors compare the midpoint of today's observed high and low with their respective baselines. **Temperature Trend (30 vs 90 days)** describes the existing difference between overlapping rolling means. Its entity ID stays `sensor.ws_temp_anomaly_90d` with the default prefix.

## [3.0.0] - 2026-11-22

This major release builds directly on the v2.14.0–2.14.3 correctness fixes (all v2.14.x fixes are included). Minimum supported Home Assistant version is raised from **2024.6.0** to **2024.12.0**.

**Highlights**

- **Weather Windows:** when in the next 24 hours the weather suits drying laundry, garden work or your own activity, with start and end sensors, plain-language reasons, a notification blueprint, dashboard views and the `ws_core.get_weather_windows` action. [Guide](https://kmich.github.io/ha_ws_core/guides/weather_windows/)
- **Data Status and plain status text:** `sensor.ws_data_status` reports source and PV meter problems. Derived sensors it covers carry a short `status_text` when empty.
- **Local PV forecast** learned from your own PV meters and Open-Meteo irradiance for your panel angle.
- **Feels-like sensors show the air temperature** outside their formula's range, lightning proximity reads `clear` without a strike (unknown while the detector is unavailable), and the clearance timer survives restarts.
- **A menu-based Configure flow**, setup help in all eight languages, and Pattern Forecast that no longer pauses after frequent restarts.

**Before you upgrade:** read [Upgrading to 3.0](https://kmich.github.io/ha_ws_core/upgrading/) and the Breaking Changes right below. Home Assistant 2024.12 is required, and if you use the Lightning Safety blueprint, re-import it.

### Breaking Changes

- **Service validation errors:** `ws_core.get_weather_windows`, `ws_core.get_station_summary`, `ws_core.export_learning_state`, `ws_core.reset_rain_baseline`, `ws_core.reset_learning_state`, and `ws_core.apply_calibration` now raise `ServiceValidationError` when called with an unknown/unloaded `entry_id`, unknown `profile_id`, or invalid profile limit range instead of returning `{}` or an `{"error": ...}` payload.
- **Minimum Home Assistant 2024.12.0:** Installs running Home Assistant 2024.6 to 2024.11 must upgrade Home Assistant before updating to v3.0.0. Setup uses the coordinator and options-flow APIs of Home Assistant 2024.12, and the minimum-version CI job now sets up a real entry on 2024.12.0.
- **Stable alert messages & fixed clear-debounce ([#209](https://github.com/kmich/ha_ws_core/issues/209)):** `sensor.ws_alert_message` now keeps stable localized alert titles instead of embedding live readings that changed state on every tick (live values moved to `detail_message` and `active_alerts` attributes), the 3-tick clear-debounce now applies properly because active alerts are built from `_alert_active` instead of raw triggers, and hysteresis deadbands (`+0.5 °C` freeze, `-1.5 m/s` wind, `-1.0 mm/h` rain) prevent threshold flapping.
- **No Zambretti fallback on 60-minute `rain_expected_1h` ([#214](https://github.com/kmich/ha_ws_core/issues/214)):** `binary_sensor.ws_rain_expected_1h` no longer falls back to the 6–12 h Zambretti index when Open-Meteo nowcast is unavailable/stale; it reports `on` (`source: local_rain`) if the station gauge is currently detecting ≥ 0.1 mm/h rain, or `unknown` with diagnostic `status_text` while dry.
- **Auto-detected European EAQI vs US EPA AQI ([#214](https://github.com/kmich/ha_ws_core/issues/214)):** Air Quality Index now defaults to `aqi_scale: auto`, selecting European EAQI (0–100+ EEA scale incorporating PM2.5, PM10, NO₂, O₃ and SO₂) in Europe and US EPA AQI elsewhere, configurable under Air Quality settings (`auto` / `european` / `us`). The dashboard uses the selected scale's category and color, and labels fallback estimates.
- **Automatic cleanup of disabled Weather Window entities:** Disabling `enable_weather_windows` or unchecking a profile automatically removes its stale `window_<profile>_*` entity registry entries on reload.
- **Local PV Forecast entity cleanup:** Clearing the PV meter list removes the Today, Tomorrow and Remaining Today forecast entities on reload. Selecting a meter again recreates them.
- **Cleanup of leftover solar sensors:** Since 2.13.0 the solar-radiation sensors are only created when the station can provide them, but entries made by earlier versions stayed behind as unavailable entities. On stations without a solar radiation sensor (W/m²), the clearness index, cloud cover, THSW index, solar energy today, peak sun hours, net radiation and Penman-Monteith ET₀ entries are now removed on startup; with the illuminance fallback and a lux sensor, only clearness index, cloud cover and THSW index are removed. The THSW index is no longer created without a solar radiation sensor, since it can never have a value without one. Matching is by unique ID, so renamed entities are covered. Custom names or areas on those entries are lost; recorded history stays. Mapping a solar radiation sensor later creates them again. The bundled dashboards show these sensors only when they exist.
- **Feels-like sensors show the air temperature outside their range:** Heat index, THW, THSW, wind chill and humidex used to show `unknown` whenever their formula did not apply (for example heat index below 27 °C). They now show the air temperature, as Davis and NWS stations do, with a `formula_applies` attribute (`false` plus an `explanation` when it does not apply). Automations that checked for `unknown` should check `formula_applies` instead. MQTT and exports are unchanged and still send no value when the formula does not apply.
- **Lightning proximity and clearance have values without a recent strike:** With a lightning distance source (a detector or Blitzortung) and no strike reported, `sensor.ws_lightning_proximity` is now `clear` instead of unknown. While the distance source is unavailable or missing (a detector offline, Blitzortung disconnected) it stays unknown, with the status text "Lightning source unavailable", since it could not report a strike either. `sensor.ws_lightning_clearance` now resumes after a restart from the last strike the lightning event recorded instead of staying unknown until the next strike. The bundled lightning safety blueprint now ignores a jump from unknown or unavailable, so a restart cannot send a false "all clear"; re-import the blueprint if you use it.
- **Removing the integration deletes its stored data:** Deleting a Weather Station Core entry now also deletes its files in `.storage` (learning state, history, climate normals, Pattern Forecast state and the pre-v3 backup). Re-adding the station starts fresh. Back up first if you may want that data back.

### Added

- **Weather Windows Decision Engine:** Evaluates upcoming weather conditions across the next 24 hours to identify optimal outdoor activity windows:
  - `outdoor_drying`: Identifies periods suitable for drying clothes outdoors based on rain probability/amount, temperature, humidity, wind/gust speed, cloud cover, and daylight.
  - `garden_work`: Identifies suitable outdoor gardening intervals with temperature, wind/gust, daylight, and precipitation limits.
  - `custom`: Flexible user-defined window criteria with configurable limits, a minimum duration of 1 to 23 hours, and unit-aware UI inputs (°C/°F, mm/in, km/h/mph/m/s/kn). If the options form rejects a value, the other values you entered are kept.
  - **Sensors:** Turn on Weather Windows under **Configure → Decision Engine & Weather Windows**. Enabled profiles each have an enum `status` sensor and `next_start` and `next_end` timestamp sensors. Turning Weather Windows or a profile off removes its entities on reload.
  - **Provider missing-input transparency:** Automatically skips limits whose variables are never supplied by a forecast provider (for example `max_wind_gust_kmh` on Met.no, or `max_wind_gust_kmh` and `max_cloud_cover_pct` on NWS/NOAA) and surfaces them via `not_assessed_by_provider` (`reason_codes`, entity attributes, and `get_station_summary`), while using either precipitation probability or rainfall amount to satisfy rain checks and keeping partial mid-forecast gaps as `unknown`.
  - **Live station checks:** Gusts above the limit for three minutes block the window until five minutes of observed calm. An unavailable gust reading preserves an active hold for up to 30 minutes after the last valid reading. Live rain or a sustained gust interrupts an open window with `unsuitable` and `window_interrupted` while preserving its start and end times. The action `ws_core.get_weather_windows` reads the hold without changing it.
  - **Stable states and attributes:** `reasons` use local times and localized profile and limit names. The action returns `duration_h` for the full window and `remaining_h` for the unelapsed part. Timing attributes stay stable within the hour because the horizon ends on a full local hour and an open window keeps its original `next_start`.
  - **Truncation and short-horizon detection:** Marks windows reaching the end of available data or the 24-hour horizon as `is_truncated: True`, and reports `unknown` when data gaps or a short forecast leave insufficient coverage. A qualifying open window remains suitable even when its remaining time falls below the minimum full duration.
  - **Forecast availability and resolution:** Reports `unknown` with `forecast_unavailable` when there is no usable hourly forecast (forecast disabled, expired or not fetched yet), and with `forecast_too_coarse` for coarse forecast rows (for example 3-hourly data) and `forecast_too_fine` for sub-hourly forecasts. The Home Assistant weather entity provider drops elapsed hours and retains the rest of the source horizon. When an entity's hourly list starts at the next hour (for example Home Assistant's Open-Meteo integration), its first row also stands in for the hour in progress and the result says so (`data_quality.current_hour_estimated`); without this, a window could never be `suitable_now` and its next start moved forward every hour, re-triggering the notification blueprint. A naive local time listed twice when clocks go back is read as the second occurrence of that hour, so no hour goes missing.
  - **Dashboard Views & Blueprint:** Added a **Windows** view to the Vanilla (`weather_dashboard_vanilla.yaml`) and Full (`ws_core_dashboard.yaml`) dashboards (profile cards stay hidden until their sensors exist), plus `blueprints/automation/ws_core/weather_window_notification.yaml` (requires HA 2024.10.0+ for timestamp trigger offsets).
- **Data Status sensor (`sensor.ws_data_status`):** One place that says whether an empty sensor is a problem. The state is **OK** or **Needs attention**; it reports lasting station-source problems and problems finding usable PV meter history. The `summary` attribute explains in one sentence, `waiting` lists each sensor that is empty for a normal reason (no rain expected, no lightning strike yet, Pattern Forecast still collecting data), and `not_on_this_station` names features the station's sensors or settings cannot provide and what would make them work (for example a W/m² solar sensor, or the illuminance fallback). It is in the Diagnostics view of the full dashboard.
- **Local PV forecast:** Pick your PV energy meters (one or several, as in the Energy dashboard) under **Configure → Features & Diagnostics → Solar Forecast Settings** and ws_core learns a forecast for your own installation. It scales Open-Meteo's hourly irradiance forecast on your panels' plane (tilt and azimuth) by a site factor learned from the meters' long-term statistics, which absorbs shading, losses and a wrong kWp. On first start it reads up to 92 days of history, so a system with existing statistics is calibrated right away; without history it starts from your kWp. Changing the panel tilt, direction or the location makes it fetch its irradiance history again for the new panel plane and refit, keeping the measured energy, so the old and new angles are never mixed.
  - **Sensors:** `sensor.ws_solar_local_forecast_today`, `sensor.ws_solar_local_forecast_tomorrow` and `sensor.ws_solar_local_forecast_remaining_today` (kWh). The today sensor carries the model status, site factor, an hourly forecast for today and tomorrow (not recorded) and the day-ahead skill.
  - **Fair skill comparison:** `skill_local` and `skill_forecast_solar` compare the last forecast made before each day with the measured energy (MAE, bias, correlation over 30 days), for both forecasts on the same days.
  - Each meter must cover the modeled productive hours, so a meter can go offline at night. The fit favors a group of higher-yield days to reduce the effect of curtailment and snow. The sensor reports how many days the fit rejected. The existing forecast.solar sensors are unchanged. The learned data is in its own store, deleted with the integration.
- **Plain status instead of "Unknown":** Derived sensors covered by Data Status and empty event entities carry a short `status_text`, such as "No rain expected", "Learning (2 of 5 events)" or "No frost yet". The Enhanced and Bubble dashboards display it for Nowcast and Pattern Forecast.
- **Provider Capability Matrix (`capabilities.py`):** Defines hourly forecast coverage across all seven providers. The Weather Windows settings show a notice when the selected provider lacks fields used by the profiles.
- **New Read-Only Service Actions:**
  - `ws_core.get_weather_windows` (`SupportsResponse.ONLY`): Evaluates weather windows on demand with structured reasons, `not_assessed_by_provider`, evaluated limits, and horizon limits.
  - `ws_core.get_station_summary` (`SupportsResponse.ONLY`): Deterministic, compact JSON-serializable station snapshot designed for voice assistants (Home Assistant Assist) and scripts.
- **Modernized `ws_core.export_learning_state` Service:** Upgraded to `SupportsResponse.OPTIONAL`. Returns a compact JSON summary by default (safe for automation traces) with an optional `full: true` parameter for complete model weights and climatology history.
- **Menu-Driven Options Flow:** Replaced the rigid multi-step wizard in Post-Install Configuration with an `async_show_menu` navigation hub featuring dedicated sections:
  - **Sensor Sources:** Hardware entity mappings for required and optional sensors.
  - **Weather Forecast:** Provider selection, coordinates, refresh interval, and HA weather entity setup.
  - **Decision Engine & Weather Windows:** Feature toggle, profile selection, provider notices, and unit-aware Custom Profile limits.
  - **Indoor Rooms:** Room management hub (add, edit, remove rooms).
  - **Thresholds, Units & Calibration:** Station elevation, unit presets, alert thresholds, filtering, and calibration offsets.
  - **Weather Services & Uploads:** CWOP, Wunderground, Windy, Weathercloud, PWSweather, WOW, AWEKAS, and MQTT.
  - **Features & Diagnostics:** Modular feature toggles and diagnostic sensors.
- **Full 8-language localization & Beaufort enum sensor ([#210](https://github.com/kmich/ha_ws_core/issues/210)):** `localize.py` (`summary`, `alert`, `alert_title`, `beaufort`) now covers all 8 supported languages (`en`, `fr`, `de`, `es`, `it`, `nl`, `pl`, `pt`), added `sensor.ws_wind_beaufort_description` as a translated Home Assistant enum sensor, and translated remaining English entity names across `de`, `es`, `fr`, `it`, `nl`, `pl`, and `pt`.
- **Alert, threshold, wind smoothing & Zambretti docs ([#211](https://github.com/kmich/ha_ws_core/issues/211), [#214](https://github.com/kmich/ha_ws_core/issues/214)):** Documented `alert_state`/`alert_message`, threshold defaults, hysteresis/debounce timing, circular wind smoothing and 24 h circular statistics, `ha_weather_entity` field coverage, Zambretti maritime/elevation scope, and both EAQI/US AQI scales in `sensors.md` and `science.md`.

### Changed

- **Minimum Home Assistant Version Raised (`2024.12.0`):** `hacs.json` now requires Home Assistant `2024.12.0` or newer, the first release with both the `config_entry` argument of `DataUpdateCoordinator` and the automatic `OptionsFlow.config_entry` the integration uses. The Weather Window Notification blueprint itself needs 2024.10.0 (timestamp-offset time trigger).
- **Coalesced Sensor Burst Updates:** Implemented a 150 ms debounce delay (`COALESCE_BURST_DELAY_S`) in `WSStationCoordinator` for sensor bursts from multi-sensor weather stations (e.g. a Shelly WS90). Immediate state flushing is preserved for lightning hazard events, the 60 s sample tick cancels pending debounce refreshes, and coordinator teardown cancels pending debounce handles cleanly without post-unload writes.
- **Timestamp-Aware Lead-Time Blending:** Forecast lead-time blending in `weather.py` now uses aware datetime comparisons, ensuring robustness against repeated and skipped DST hours.

### Fixed

- **Feature sensor enablement ([#215](https://github.com/kmich/ha_ws_core/issues/215)):** Turning on a feature enables its selected sensors without a separate entity-registry step. Existing sensors disabled by the integration are enabled on reload. Home Assistant preserves entities disabled by the user.
- **Rainfall source help ([#211](https://github.com/kmich/ha_ws_core/issues/211#issuecomment-7086726767)):** Setup and Configure explain which counters to use for rainfall and year-to-date rainfall. The Rainfall Counter sensor displays the mapped source's current reading and keeps the entity ID `sensor.ws_rain_total` with the default prefix.
- **Setup help texts:** The feature toggles in the setup wizard and the options flow now show their help text in every language (several were only available in French), and a stale French string was removed.
- **Rain probability rounding:** OpenWeatherMap and Pirate Weather rain probabilities are rounded instead of truncated (a reported 0.29 is now 29%, not 28%).
- **`ws_core.get_weather_windows` validation:** `min_duration_h` above 23 is rejected with a validation error, since the 24-hour horizon can never fit a longer window.
- **"Clearing after rain" without rain ([#207](https://github.com/kmich/ha_ws_core/issues/207)):** The condition requires at least 0.1 mm of measured rain in the last 3 hours (from persisted rain history) and a real illuminance reading. A positive filtered rain rate alone cannot trigger this condition.
- **Frost risk flapping, ignored threshold and forecast low ([#209](https://github.com/kmich/ha_ws_core/issues/209), [#211](https://github.com/kmich/ha_ws_core/issues/211)):** `sensor.ws_frost_risk` read the forecast low from keys the providers never fill (`templow`/`temperature` instead of `tmin_c`), so it only ever used the current temperature. It now uses the lowest forecast temperature over the next 12 hours (or today's `tmin_c`), anchors its steps to `thresh_freeze_c` (+0 / +2 / +4 °C) instead of fixed 0 / 2 / 4 °C, and no longer flaps at a boundary: it steps down only 0.5 °C above the boundary and changes after 2 ticks up / 3 ticks down. It is now an enum sensor with `min_temp_c`, `forecast_min_c`, `threshold_c` and `frost_point_c` attributes, and the docs explain what it does and does not consider and how it differs from the freeze alert.
- **`ha_weather_entity` condition round-trip, full horizon & extra fields ([#212](https://github.com/kmich/ha_ws_core/issues/212), [#213](https://github.com/kmich/ha_ws_core/issues/213)):** Mapped WMO codes 68–69 to `snowy-rainy` and preserved raw Home Assistant condition strings directly (`pouring`, `snowy-rainy`, `exceptional`, `lightning`, `hail`, `windy`), removed the 7-day daily and 25-hour hourly truncation, forwarded extra source fields (`cloud_coverage`, `humidity`, `pressure`, `visibility`, `uv_index`, `wind_bearing`) and the source entity's attribution, derived missing hourly `apparent_temperature`, and reported `provider_missing_precip_prob` in `sensor.ws_forecast_agreement` / `sensor.ws_data_status` when precipitation probability is absent.
- **Forecast agreement horizon & Central Europe auto-detection ([#214](https://github.com/kmich/ha_ws_core/issues/214)):** `sensor.ws_forecast_agreement` now compares Zambretti against the peak hourly precipitation probability over the next 12 hours (`comparison_window: hourly_12h`) before falling back to daily, and setup climate-region detection now suggests `continental_europe` inland east of 9°E between 47°N and 55°N (such as southern/eastern Germany, Austria, and eastern Switzerland).
- **Pattern Forecast paused for up to a day after several restarts:** Every Pattern Forecast target needs the pressure change over 24 hours. Its pressure history was capped at 97 points (24 h of 15-minute points), but each restart or reload adds one extra point, so a few restarts in a day pushed the reading from 24 hours ago out early. All targets then showed `waiting_for:dp_24h` until the extra points aged out (also in 2.x). The history is now kept by time (the last 24.5 hours), so restarts no longer cause this, and the recorder refill at startup restores a missing 24-hour reference straight away.
- **Pattern Forecast Learning Migration & Replay Alignment:**
  - Masked solar features (`cloud_deficit`, `solar_ok`, `last_day_clearness`, `last_day_clearness_ok`) in replay vector generation to prevent historical replays from corrupting standardizer slots with zeros.
  - Aligned `dp_3h` replay units: removed `/ 3.0` factor in `replay()` so historical replays and live station updates both evaluate 3-hour pressure change in hPa consistently.
  - Implemented scoped reset (`scoped_reset_features`): when a stored pre-v3 model needs realignment, standardizer slots and model weights for corrupted features are reset cleanly while preserving all other weights, base rates, and learned history.

### Upgrade & Data Retention Notes

- **Automatic pre-migration backup:** Before executing the one-time v3.0 Pattern Forecast feature reset on an older model, `ws_core` writes a full pre-reset copy of your stored Pattern Forecast state to `.storage/ws_core_<entry_id>_pattern_forecast_pre_v3_backup`.
- **What is reset vs. kept:** Only the standardizer slots (`n`, `mean`, `var`) and per-feature model weights for `dp_3h` (used by rain, frost, gust, storm) and the four solar features (`cloud_deficit`, `solar_ok`, `last_day_clearness`, `last_day_clearness_ok`, used by rain, heat, storm, frost) are reset once. All unrelated model weights, intercepts, event counts (`ev_live`), `solar_lux_factor`, rain blend outcomes/weights, 90-day climatology history, streaks, daily extremes, manual calibration offsets, and applied auto-calibration offsets are preserved intact.
- **Relearning behavior and duration:** `dp_3h` replays up to 365 days of hourly pressure statistics from Home Assistant Recorder immediately after startup (when history exists). Because Home Assistant Recorder history does not contain cloud cover / clearness index series, the four solar feature weights start neutral and relearn gradually from live daylight updates over subsequent days/weeks while models continue operating safely (or briefly show `collecting` on targets below minimum sample count).
- **Provider capability notes:** Open-Meteo supplies all Weather Windows inputs. Met.no lacks precipitation probability and wind gusts (rain checks use `precip_mm`, and gust limits appear in `not_assessed_by_provider`). NWS/NOAA lacks precipitation amount, cloud cover, and wind gusts (`precip_prob` covers rain, while gusts and cloud cover appear in `not_assessed_by_provider`). `ha_weather_entity` depends on what attributes the wrapped entity supplies.
- **Downgrade tolerance:** Pattern Forecast storage remains on schema version `1` (`PATTERN_STORE_VERSION = 1`), so downgrading back to v2.14.x does not break storage parsing; however, once `features_method = 4` has reset the corrupted feature weights in `.storage/ws_core_<entry_id>_pattern_forecast`, restoring the pre-upgrade feature weights requires restoring from `.storage/ws_core_<entry_id>_pattern_forecast_pre_v3_backup`.

## [2.14.3] - 2026-11-18

### Fixed

- **Keep current conditions tied to station readings (#205).** A stormy Zambretti outlook no longer replaces dry current conditions with `pre-storm`. WS Current Condition and the weather entity can continue to show conditions such as clear skies, fog, or wind. The outlook remains available on WS Zambretti Forecast. If an automation matched `pre-storm`, update it to use the stormy outlook on the forecast sensor.

## [2.14.2] - 2026-11-17

### Fixed

- **Fix false "Lightning, rainy" state on weather entity during dry, approaching storm conditions (`pre-storm`) (#203):** When rapidly falling pressure triggers a Zambretti "stormy" outlook, the integration classifies the dry condition ahead of the storm as `pre-storm` (`sensor.ws_current_condition` showing "Storm approaching"). Previously, `_LOCAL_CONDITION_MAP` in `weather.py` mapped `pre-storm` to Home Assistant's `lightning-rainy` condition, causing the weather card to show lightning bolts and raindrops on a dry day with no lightning. `pre-storm` now maps to `cloudy` (matching `mdi:weather-cloudy-alert`).
- **Standardized severe weather condition mappings:** `severe-storm` and `hurricane` now map to `exceptional` on the weather entity instead of `lightning-rainy`.
- **Added missing local condition mappings:** Conditions previously missing from `_LOCAL_CONDITION_MAP` (`icy-conditions` &rarr; `snowy`, `sandstorm` &rarr; `exceptional`, `african-dust` &rarr; `exceptional`, `smoke` &rarr; `fog`, `hazy-sun` &rarr; `sunny`) now map to appropriate Home Assistant weather conditions instead of falling back to `partlycloudy`.
- **Classify active heavy rain with gale gusts as `severe-storm`:** In `determine_current_condition`, measured rain > 5 mm/h accompanied by gusts > 15 m/s previously returned `pre-storm`; it now returns `severe-storm`, keeping `pre-storm` exclusively for dry conditions where a storm is approaching.

## [2.14.1] - 2026-11-17

### Fixed

- **Exclude stale numeric source readings from Pattern Forecast learning (#201):** When mapped weather station entities stop reporting but retain last numeric states in Home Assistant, diagnosed stale sources (`_stale_sources`) are now consumed by `PatternRuntime._flagged_inputs()`. Stale readings are excluded from `engine.observe()` ticks, preventing stale temperature, pressure, wind, and gust values from falsely accumulating outcome-window coverage while allowing unaffected fresh targets to continue learning.

## [2.14.0] - 2026-11-17

### Changed

- **Auto-calibration elevation matching & one-time bias reset:** Adaptive sensor calibration (off by default) now passes your station's configured elevation (`elevation_m`) to Open-Meteo and skips temperature and pressure samples whose returned model elevation differs by more than 1 m. On first run with auto-calibration active in 2.14.0, the internal residual bias accumulators (`cal_bias_temp_c`, `cal_bias_humidity`, `cal_bias_pressure_hpa`, `cal_bias_n`) reset once so they relearn against elevation-matched reference values. **No other learned data is lost**: Pattern Forecast models, Rain Blend outcomes/weights, 90-day Climatology history, streak counters/records, `solar_lux_factor`, manual calibration offsets, and already-applied auto-calibration offsets are all preserved.
- **True 30-day climatology:** `sensor.ws_climatology_30d`, `sensor.ws_temperature_anomaly_30d`, and `sensor.ws_rain_anomaly_30d` now compute averages strictly from the most recent 30 days instead of all stored days (up to 90).

### Fixed

- Failed config entry unload no longer stops the coordinator or unregisters services while entities remain loaded.
- Failed forecast fetches now back off from the last attempt (including cold starts without a cached forecast), clear in-flight tracking on unexpected errors or cancellation, and cancel entry background tasks cleanly on stop without late updates.
- Unavailable rain gauges no longer emit false rain-stopped events or duplicate start events when readings return.
- Lightning strike events now track strike deltas per sample instead of requiring the 1-hour rolling strike count to rise.
- Uploaders (WUnderground, CWOP, Weathercloud, PWSWeather, WOW, AWEKAS) omit missing wind and rain values instead of fabricating `0`, while continuing to send genuine `0` readings.
- Pirate Weather precipitation now converts cm accumulations cleanly to mm (preferring liquid accumulation when present) and returns `None` when absent.
- OpenWeatherMap daily and hourly forecasts sum rain and snow liquid equivalent when mixed precipitation is forecast.
- Forecast tiles filter out empty padding rows when a provider supplies fewer than five days.
- Expired or prior-day cached forecasts no longer feed the rain blend or forecast agreement, drop stale rows from forecast outputs, and report `forecast_status` (`ok`, `degraded`, `local_only`) on the forecast provider sensor.
- Hourly forecast nowcast blending matches lead time (0–2 h ahead) instead of array position so far-ahead rows are never blended with current readings.
- HA weather entity daily and hourly forecasts emit native field keys (`native_temperature`, `native_templow`, `native_wind_speed`, `native_precipitation`, `native_wind_gust_speed`, `native_apparent_temperature`, `native_dew_point`) for accurate imperial unit conversion.
- Weather entity attribution now credits every active forecast provider.
- Polar latitudes (inside the Arctic and Antarctic circles) no longer raise math domain errors in extraterrestrial or clear-sky radiation calculations.
- Saving Core options unchanged preserves the freeze threshold across auto, explicit (`C`/`F`), and mixed unit configurations.
- Soil moisture respects explicit entity units (`%` vs volumetric fractions) and adds a `soil_moisture_unit` (`auto`, `percent`, `fraction`) option next to the soil sensor; ambiguous/unitless sensors keep the legacy fallback and surface a clearable `ambiguous_soil_moisture_unit` Repairs notice.
- Aligned `ws_core.apply_calibration` `cal_pressure_hpa` service selector bounds to ±10 hPa and `number.ws_staleness_timeout` upper limit to 86400 s so its 7200 s default sits inside the valid range.
- Solar energy today and peak sun hours show `0.0` instead of unknown immediately after midnight before the first sample tick.
- Blitzortung registry scanning is skipped when physical lightning sensors are configured and rate-limited otherwise.
- Added the missing `lightning_azimuth` label in initial setup optional sources plus `soil_moisture_unit` and `ambiguous_soil_moisture_unit` translations across all 8 languages.
- AWEKAS uploader error logs redact username and password credentials.
- Stored weekly, monthly, yearly, and all-time temperature and wind gust extremes remain published when the live sensor is temporarily unavailable.
- Per-entry Repairs issues (including `et0_pm_unavailable` and `ambiguous_soil_moisture_unit`) clear reliably when resolved, disabled, suppressed, or removed.

## [2.13.17] - 2026-11-16

### Fixed

- Pattern Forecast now reads the unit of the recorder statistics it learns from. It looked up a field Home Assistant does not send, so every statistic was taken for metric: °F as °C, mph or km/h as m/s, inches of rain as mm, inHg as hPa. Stations with metric statistics were not affected, but any station with a non-metric temperature, pressure, wind, gust or rain sensor learned from wrong values, and wind in km/h is enough. Frost, hot days, strong gusts and rain amounts were misjudged. The last 3 hours and 24 hours of readings filled in at each start were wrong in the same way.
- Stations affected by this start Pattern Forecast over, once, about 2 minutes after the first start on this version, and learn again from the recorder with the right units. Their forecasts return to `collecting` until that finishes, and their skill scores restart. A warning in the log names the sensors involved. Stations with metric statistics keep everything they have learned.
- The rain totals filled in from the recorder at startup (since 2.13.10) now use the unit Home Assistant returns the statistics in. When a rain sensor's unit had been changed after its statistics started, for example from inches to mm, the totals were read in the old unit and this week, month and year could be raised about 25 times too high. Totals are never lowered, so a total raised this way stays until that week, month or year ends.

## [2.13.16] - 2026-11-16

### Fixed

- Windy upload now supports Stations API v2 (`GET https://stations.windy.com/api/v2/observation/update`) when configured with an alphanumeric Station ID and Station password, avoiding HTTP 401 errors while preserving backwards compatibility with legacy numeric/empty v1 station IDs (#196).

## [2.13.15] - 2026-11-13

### Fixed

- The current condition no longer reports `hurricane` because the Zambretti outlook reads "stormy". Zambretti is a 6–12 hour barometric outlook driven by low and falling pressure, so it no longer decides a severe condition on its own: `hurricane` now needs measured gusts above 32 m/s, rain under a stormy outlook reports the rain, and a dry stormy outlook reports `pre-storm` (#193).
- The current condition no longer flips every few seconds when a reading sits on a threshold (for example fog ↔ overcast night). A new condition is reported once the classifier has returned it on every update for 5 minutes; `hurricane` and `severe-storm` are still reported at once. The weather entity's condition follows the same value (#193).
- Hourly forecast times on the weather entity were shifted by the UTC offset (1 hour in Central Europe in winter) with the Home Assistant weather entity, Met.no, NWS, OpenWeatherMap and Pirate Weather providers, because their times were stored as UTC without a timezone and shown as local time. All providers now store local time, the weather entity sends forecast times with the UTC offset, and hours that have already passed are dropped instead of leading the card until the next forecast refresh. Daily forecast dates from a weather entity that sends local midnight as UTC no longer land on the previous day (#194).

## [2.13.14] - 2026-11-11

### Fixed

- Pattern Forecast status and target attributes now explain what each forecast is waiting for during `learning` and `collecting`. `sensor.ws_pattern_forecast_status` exposes an overall `explanation` and per-target `explanation` showing live event progress toward `skilled` (`events_live` / `events_required`, noting that replayed `events_from_history` only leave `collecting` and do not count toward `skilled`) alongside current Brier skill vs the `0.02` threshold. While a target is `learning`, `progress_pct` now tracks live-event progress toward `skilled` (capped at `99` until `skilled` is reached) instead of jumping to `100` on leaving `collecting`. While a target is still `collecting`, `per_target` reports `events_required: 5` (matching its `"Collecting: X/5 events"` explanation) instead of the `10`/`15` live-event bar for `skilled`, and individual Pattern Forecast sensors also expose `events_live`, `events_from_history` and `events_required`. Existing stored Pattern Forecast data is preserved without reset (#191).

## [2.13.13] - 2026-11-07

### Fixed

- Home Assistant now saves Weather Station Core's daily accumulators during a clean shutdown. After a restart, Penman–Monteith ET₀ retains solar coverage already recorded since the last hourly checkpoint. Time when the integration was offline can still leave gaps (#186).
- Enhanced dashboard temperature cards now use each sensor's display unit instead of labelling Fahrenheit readings as Celsius. The five-day outlook converts Celsius forecast attributes to the selected temperature unit, preserves zero readings, and shows missing temperatures as unknown. Pool, sea, heat-index and wind-chill thresholds retain their physical meaning; Delta-T scales without an absolute-temperature offset. The main wind and pressure tiles also respect their sensor units. Reimport the updated `dashboards/weather_dashboard.yaml` to apply the fix to an existing dashboard (#188).

## [2.13.12] - 2026-11-05

### Fixed

- PM ET₀ no longer loses overnight coverage when a change-only radiation or illuminance source stays at zero. With station coordinates configured, an available numeric zero up to 24 hours old counts while the sun is below the horizon. Stale daylight readings, stale positive values and unavailable sources still leave gaps. Short, overcast days can now produce a completed-day result without a false insufficient-coverage repair (#186).

## [2.13.11] - 2026-11-05

### Added

- Named indoor rooms with both temperature and humidity sensors now get an absolute humidity sensor in g/m³ for ventilation automations. Each calculation uses the room's own readings, handles Celsius, Fahrenheit and Kelvin inputs, and becomes unknown when either source is unavailable. Enable Indoor Sensors and map both sources under Configure → Indoor Rooms; Comfort Indices is not required (#184).

## [2.13.10] - 2026-11-05

### Fixed

- Monthly, yearly and all-time gust records now reject gusts above 3 times the current wind speed plus 10 m/s. Existing records are preserved: historical hourly maxima and mean wind do not establish which observation set a legacy record, so startup cannot safely lower it automatically.
- Rain this week, month and year are backfilled at startup from available recorder counter changes. Recorder sums and raw station counters are handled separately, live counter jumps are bounded, and a gap across a period boundary is not attributed entirely to the new period. Totals are never lowered; mapped station year-to-date counters still take precedence. Missing historical coverage and counter resets can still limit recovery.
- Source health and data quality now use `last_reported` with a `last_updated` fallback, so unchanged values with fresh reports are not considered stale. A stale zero wind speed is treated as calm only while the configured gust is also zero and has reported within 10 minutes and the configured timeout (issue #181). Unavailable sources and genuine reporting outages still degrade health.
- Fresh pressure reports no longer raise stuck-pressure or pressure-consistency warnings solely because the value stayed constant for hours, including integer-only WS90 pressure readings (issue #182).

### Changed

- Added the Marketplace weather forecast category and updated installation guidance for Home Assistant 2026.11. New Marketplace installations open setup without a restart; updates still require one. Release validation now checks branding, and CI runs the full suite on HA 2026.10.4 and 2026.11.0.
- Dashboard installation instructions distinguish complete dashboards from individual views and cards, and explain replacements for obsolete Mushroom card names (discussions #162 and #82).

## [2.13.9] - 2026-10-31

### Fixed

- The "Weather station source entities not found" repair no longer appears right after a restart while the station's sensors are still coming up. Some integrations, such as Ecowitt, only create their sensors when the station sends its first reading, which can take a few minutes. The repair is now raised only once a source has been missing for 5 minutes, and is cleared as soon as it appears.

### Changed

- Dashboard docs: the Enhanced dashboard section now explains the optional weather background photos, which are not included with ws_core, and lists the file names it looks for.

## [2.13.8] - 2026-10-30

### Fixed

- Home Assistant no longer logs "The unit of measurement `Wh/m²` is not valid together with device class `energy`" for `ws_core_ws_solar_energy_today` at startup. MQTT discovery configs stay on the broker, and one sent by an older version (before 2.3.2) was read again at every start. With MQTT republishing off, ws_core now removes its old discovery configs from the broker a minute after startup, so the error shows once more on the first restart after updating and then stops.
- With MQTT republishing on, discovery is sent again later if the broker was not connected yet at startup. Before, it was skipped for the rest of the session, which left older discovery configs in place.
- MQTT republishing no longer sends the `wind_direction` device class to Home Assistant versions that do not have it (2025.1 and older). Those versions rejected the Wind Direction and Dominant Wind Direction discovery configs; the sensors are now published as plain ° sensors there.

## [2.13.7] - 2026-10-28

### Fixed

- Forecasts read from another Home Assistant weather entity are no longer converted twice on imperial installs. Home Assistant hands out that entity's forecast in its own display units (°F, mph, inches), but ws_core treated the numbers as °C, km/h and mm, so a 66 °F high showed as 151 °F. The forecast is now converted from the source entity's units, and a forecast of exactly 0 °C or 0 mm is no longer dropped.

## [2.13.6] - 2026-10-28

### Fixed

- Unit preferences now apply everywhere. Home Assistant was converting ws_core's sensors to the HA unit system's units, so a station set to m/s, hPa and mm on an imperial HA install showed mph, inHg and inches in entity cards, and a station set to imperial on a metric HA install showed metric. Sensors now tell HA to use the units chosen in ws_core, and sensors created before this release switch over on the next restart. A unit you pick in an entity's own settings in HA still wins.
- The temperature unit setting (°C / °F) is now applied. Temperatures used the HA unit system's unit, and degree days were always °C·day; they now follow the setting, with degree days in °F·day when it is °F.
- Temperature differences (the temperature anomalies, Delta-T and the indoor/outdoor delta) no longer gain 32 degrees when shown in °F. A +2 °C anomaly is now +3.6 °F, not 35.6 °F.
- The weather entity (weather.ws) uses the units chosen in ws_core when they are set explicitly rather than left on auto. Units you set yourself in the weather entity's settings are kept.
- The conditions summary, temperature display and alert messages use your units instead of always °C, m/s and mm/h.
- Pressure Out of Range no longer fires on high-altitude stations. The 870-1085 hPa limits are sea-level values, but the check compares station pressure, so a station at 2195 m reading a normal 784 hPa was flagged. The limits now scale with the configured elevation (about 666-831 hPa at 2195 m).

## [2.13.5] - 2026-10-27

### Fixed

- The adaptive rain chance now scores the forecast provider on the same 6-hour window as your station. Each window used to compare the local model against the provider's daily precipitation probability, so the two weren't answering the same question. The provider side is now its highest hourly probability over those 6 hours, with the daily probability as a fallback for providers that give no hourly ones, such as Met.no. Learned weights carry over: older windows keep counting until 10 windows have been scored the new way, about two and a half days. The published Brier scores use the same windows as the weights.

### Changed

- Bubble Card dashboard: an optional weather background, like the Enhanced dashboard's. A photo of the current scene (nearby lightning, heavy rain, rain, then the current condition, with day and night versions) shows behind the page, tinted toward your theme so text stays readable. It uses the same photos as the Enhanced dashboard, from `/config/www/weather` or `input_text.weather_background_path`; without them the page keeps your theme's background. It needs only Bubble Card.
- Enhanced dashboard: the pool tile is labelled "Pool".

## [2.13.4] - 2026-10-27

### Fixed

- Bubble Card dashboard: Vapour pressure deficit, Data quality score and Stuck sensors no longer show "Entity not found" when Comfort Indices or Station Diagnostics are off. They now appear only when their feature switch is on, and Battery appears only on stations that report one, such as the Shelly WS90.
- The dashboard entity validator now recognises `switch.ws_enable_diagnostics`.

### Changed

- Bubble Card dashboard: an active weather advisory or warning now shows as a banner at the top of the page. The main page is grouped into Now, Outlook, and Garden and station, with a Station button showing station health and alerts.
- Bubble Card dashboard: pop-up headers show their headline value. Rain adds this week's total, the heaviest rate in 24 hours and the nowcast time until dry. Wind is split into Now and Last 24 hours. Forecast shows the Zambretti text in full and adds the Pattern Forecast thunderstorm chance on stations with a lightning source. Station shows the alert message.
- Bubble Card dashboard: the page is now a single centred column on every screen, so a desktop no longer spreads the short main page across several mostly empty columns. The bottom bar is wide enough on desktop to show all six buttons; before, Bubble Card's 540px default cut off Garden and Station.
- Bubble Card dashboard: shows what the integration is learning. The Local outlook button and the Forecast pop-up show the adaptive rain chance. With Station Diagnostics on, the Forecast pop-up also shows the learned weight on your station and the local and Open-Meteo error scores. Pattern Forecast adds its skill sensor once you enable that entity, and the Station pop-up shows Adaptive calibration when it is on.

## [2.13.3] - 2026-10-27

### Fixed

- Data Quality no longer reports a sensor spike for the first reading after a temperature, humidity or pressure sensor comes back from being unavailable. Spike history now restarts after a gap instead of comparing against the last reading from before the outage.

## [2.13.2] - 2026-10-26

### Fixed

- Data Quality no longer warns about tiny temperature, humidity or pressure changes just because recent readings were nearly constant. Spike detection now requires a meaningful sudden step as well as a statistical outlier; large abrupt jumps still trigger the warning.

## [2.13.1] - 2026-10-25

### Fixed

- Nearby lightning now raises the existing dashboard alert state immediately and keeps the warning for 30 minutes after the last nearby strike. Wind, rain and freeze alerts continue to use their established thresholds.
- The enhanced Weather dashboard banner responds directly to lightning proximity, and the Pattern Forecast card displays missing-input explanations. Existing saved dashboards still require the corresponding card update; the Weather v2 dashboard on this installation was updated directly.
- Heavy rain now uses a 10 mm/h default alert threshold, matching the condition classifier. The dashboard banner also reacts directly to heavy rain, and its background selects rain or thunderstorm scenes from live rain and lightning readings.
- Observed nearby lightning raises Thunderstorm Risk to high even when cool nighttime surface readings alone produce a low score.

## [2.13.0] - 2026-10-25

### Added

- **Clearer station health.** Configuration readiness, source availability, and model readiness are reported separately. Required mappings, stale readings, and diagnostic flags now affect the public health and quality results.
- **Daily solar and ET₀ coverage.** Solar energy records identify their period and observed coverage. Daily Penman–Monteith ET₀ uses a completed local day with enough same-day radiation and weather observations; missing inputs remain unknown rather than becoming zero.
- **Entity usage and dashboard review.** A repository usage ledger maps 246 entities, and a streamlined dashboard preview offers an everyday view. The preview does not replace saved or shipped dashboards.

### Fixed

- **Forecast explanations and recovery.** Physical factors describe observed conditions and their time windows. Pressure history hydration and bounded recorder retries help forecasts resume after startup or recorder interruptions.
- **Feature prerequisites and fresh-install defaults.** Solar, irrigation, and Fire Weather Index entities are selected with consistent prerequisites. Primary Fire Risk is enabled for new registrations when selected; specialist entities remain optional. Existing entity IDs, names, and registry choices are preserved.

### Compatibility and migration

- Validated against Home Assistant 2026.10.4, the declared minimum Home Assistant 2024.6.0 entity contract, HACS, and hassfest.
- Existing solar totals remain available, but totals recorded before coverage tracking cannot establish a complete day for daily ET₀. Daily ET₀ becomes available after a sufficiently covered new day.
- Broad historical coverage backfill is deferred pending verification of recorder retention, units, resets, and overlapping periods. See the [release review](docs/release_review_2_12_followup.md).

## [2.12.0] - 2026-10-23

### Added

- **Explain unknown values.** Sensors expose `reason`, `explanation` and `data_status` attributes when no value can be calculated. Heat and wind-chill indices explain their valid conditions; solar sensors explain missing radiation inputs and the optional illuminance estimate; nowcast countdowns distinguish missing data from no predicted transition; lightning sensors explain missing strike locations or clearance history. Event entities explain when no event has been recorded. Valid numeric states, entity IDs and formulas are preserved.
- **Pattern Forecast waiting status and progress.** The overall status now reports `waiting` when missing inputs prevent forecasts from publishing, instead of suggesting that training is incomplete. Each collecting forecast exposes its event and checked-day requirements. Missing-input explanations are included on the target and status sensors. The waiting state is translated in all eight languages.
- **Startup diagnostics.** Pattern Forecast reports recent usable wind-direction and wind-speed bin counts in `warm_start`, including the three-bin requirement.

### Fixed

- **Wind speed discarded when direction was missing or unsuitable.** Live and replayed wind-speed coverage is now tracked independently of direction, so frost does not wait for a wind bearing it does not use. Existing stored bins remain readable without resetting learned models.
- **Wind startup delay with arithmetic direction statistics spanning north.** When recent direction statistics cannot safely provide vectors, startup can use the recorder's raw direction history to calculate time-weighted circular components. Unknown, unavailable, stale and incomplete periods are excluded. This reads only the last few hours locally, on the recorder executor; if history is unavailable, live collection still fills the gap.
- **Blank dashboard “Why” column.** Both Pattern Forecast dashboards now show the blocking explanation or collection progress before forecast factors, with a fallback for older integration versions. Existing pasted dashboards need their card YAML updated to receive this display change.

### Notes

- `unknown` remains correct for an inapplicable formula, a missing source, no recorded event, no predicted rain transition, or insufficient training. Values are never replaced with fabricated zeroes. Pattern Forecast skill requirements and automation gates are unchanged.

## [2.11.2] - 2026-10-23

### Fixed

- **Pattern Forecast showed no numbers for 1 to 3 hours after every start.** The 1 h and 3 h changes (`dpd_1h`, `t_1h`, `t_3h`), the 1 h wind and gust and the last-hour rain come from 15-minute history bins that only filled from live readings, so after switching the feature on, and after every restart, each forecast reported `waiting_for:...` until enough live readings existed. Every start now fills the last 3 hours of bins from the recorder's 5-minute short-term statistics, about 2 minutes after startup. The bins are built like the live ones (last 5-minute temperature and dew point depression, mean wind vector and speed, max gust, rise of the rain total, including totals recorded as measurement statistics). Live bins always win, unfinished 5-minute periods are never used, and a 5-minute direction mean is only trusted when that period's min and max are within 90 degrees (an arithmetic mean of degrees is meaningless across north) or the statistic is a circular mean.
- **`dry_hours` started from zero on a fresh start.** The history replay and the 5-minute warm start now set the time of the last rain from the recorder, instead of counting from the moment Pattern Forecast was switched on.

## [2.11.1] - 2026-10-23

### Fixed

- **Pattern Forecast rain and frost did not learn from history on many stations.** Stations that report their rain total with `state_class: measurement` (for example the Shelly WS90) get only hourly mean/min/max in the recorder's long-term statistics, and 2.11.0 looked only for a running sum or stored state. Rain (1/3/6 h) and frost then reported `history: too short (no complete hours of statistics)` and had to learn from scratch. The replay now reads such a running total from its hourly maximum, and forecasts that failed under 2.11.0 retry at the next replay instead of waiting a week.
- **Pattern Forecast showed no numbers for the first 24 hours.** The 24 h pressure change needs a reading from a day ago, which only built up live, so every forecast waited a day (`waiting_for:dp_24h`) even when it had already learned from history. The learning-from-history step now fills the last day of sea-level pressure from the recorder (interpolated to the 15-minute grid, never across a missing hour, live readings always win), so forecasts can publish as soon as it finishes, about 2 minutes after start.

## [2.11.0] - 2026-10-23

### Added

- **Pattern Forecast (opt-in, off by default).** A local, learning forecaster that trains only on your own station and gives the chance of **rain** (next 1, 3 and 6 h), **frost** (12 h), a **hot day** (24 h), a **strong gust** (3 h) and a **thunderstorm** (3 h), checked against what the station measures afterwards. Enable it under setup or Configure → Features (or `switch.ws_enable_pattern_forecast`).
  - **9 new entities:** `sensor.ws_pattern_rain_1h`, `_rain_3h`, `_rain_6h`, `_frost_12h`, `_heat_24h`, `_gust_3h`, `_storm_3h`, plus `sensor.ws_pattern_forecast_status` and a disabled-by-default diagnostic `sensor.ws_pattern_forecast_skill`. Values are `unknown` (never 0 %) until a forecast has seen enough examples; each carries a `maturity` attribute (`collecting`, `learning`, `skilled`, `degraded`, `paused`), its measured skill versus the station's usual rate and persistence, and up to three deterministic `top_factors`. Gate automations on `maturity` being `skilled`.
  - **Thresholds reuse your existing settings** (freeze, hot day, gust, lightning proximity). Changing one restarts only that forecast; the rain threshold is fixed at 0.2 mm.
  - **Learns from history.** On first enable, after a reset and for any forecast restarted by a settings change, it replays up to a year of Home Assistant's own long-term statistics (in the background, off the event loop) so seasonal forecasts do not start from zero. Replayed history counts toward leaving `collecting` but never toward `skilled`. The result is reported per forecast.
  - **Local by default.** Inputs and labels come only from your configured sensors; it never reads forecast, nowcast, climate-normal or neighbor-QC data and sends nothing anywhere. The one exception is the storm forecast: with no lightning detector mapped, an extra setup/Configure question offers to use Blitzortung internet lightning data. It is off by default, ignored whenever a detector is mapped, feeds only the storm forecast, and is labelled (sensor name suffix "(internet lightning)", `data_source: internet`, `internet_inputs` on the status sensor, and in diagnostics).
  - **Services and diagnostics:** `ws_core.reset_learning_state` gains target `pattern_forecast` (also included in `all`); `ws_core.export_learning_state` logs a Pattern Forecast summary; the diagnostics download has a `pattern_forecast` section (no location data).
  - **Blueprints:** the Frost Alert and Freeze Protection blueprints gain an optional early-warning input for `sensor.ws_pattern_frost_12h` that fires only while its `maturity` is `skilled`. Left empty, they behave exactly as before.
  - **Docs:** new [Pattern Forecast guide](https://kmich.github.io/ha_ws_core/guides/pattern_forecast/), a method section in the Scientific Documentation, sensor reference and troubleshooting sections, and translations in all 8 languages. No new dependencies.
  - **Heat and storm are labelled beta** until a full summer of live data has been checked.
- **Local solar-position helpers** (`solar_elevation_deg`, `night_fraction_ahead`) used for the frost forecast's night-length input.
- **Off switch for the hourly sensor sanity check (neighbor QC).** Once an hour ws_core compares your temperature, humidity and pressure with Open-Meteo's reading for your configured coordinates, which sends those coordinates to Open-Meteo. Until now this ran whenever a location was configured, with no way to turn it off, so ws_core could not run fully offline. A new **Sensor sanity check** option (setup and Configure → Features, plus `switch.ws_enable_neighbor_qc`) now controls it. It stays on by default, so existing installs behave exactly as before. With it off, no request is made and `sensor.ws_neighbor_qc_flags` reads unknown instead of "all clear". Adaptive sensor calibration uses the same hourly reference, so while that opt-in feature is enabled the request continues (only the QC flags stop).

### Changed

- **README and docs homepage now describe internet use accurately.** Removed the "100% local, zero cloud dependencies" and "predict the exact minute rain begins from your own gauge" claims: the precipitation nowcast is Open-Meteo's 15-minute forecast blended with your gauge. The Data & Privacy Disclosure now lists every external service the integration can contact, including the two that are on by default (the weather forecast and the sensor sanity check), adaptive calibration, sea temperature, climate normals, solar forecast, Vigicrues, and Blitzortung, and corrects French Vigilance (it sends coordinates to the government geocoder before querying by department code).

## [2.10.1] - 2026-10-12

### Fixed

- **Device registry setup crash on existing installations (issue #163):** In Home Assistant 2026.10+, _integration.version returns an AwesomeVersion instance. When updating an existing station device whose sw_version in the device registry was None or unset, evaluating AwesomeVersion != None raised AwesomeVersionCompareException: Not a valid AwesomeVersion object, aborting config entry setup. sw_version is now explicitly cast to string (str(_integration.version)).

## [2.10.0] - 2026-10-05

### Fixed

- **Rain This Year missing the station's existing annual total (issue #161):** Added an optional Year-to-date rainfall source. When mapped, Rain This Year reads the station's annual counter directly (with inch-to-mm conversion), including rainfall before installation and station counter resets. Previously it always started at zero and accumulated only new rainfall, so it could match Rain This Month after setup. Unmapped stations retain the calculated annual accumulator. Existing installations can select their annual sensor in Configure → Optional sensors.

## [2.9.3] - 2026-10-03

### Changed

- **God-class decomposition (`sensor.py` and `coordinator.py`):**
  - **`custom_components/ws_core/entity_descriptions.py`:** Extracted the entire declarative sensor catalog (`SENSORS`), `WSSensorDescription`, `_FEATURE_TOGGLE_MAP`, and unit conversion factor dictionaries out of `sensor.py`, reducing `sensor.py` from 3,568 lines to 996 lines (a 72% reduction, -2,572 lines).
  - **`custom_components/ws_core/uploaders.py`:** Extracted all 8 external weather network upload handlers (Weather Underground, CWOP APRS/TCP, Weathercloud, PWSWeather, UK Met Office WOW, AWEKAS, OpenWeatherMap Stations v3, and Windy.com Stations) along with protocol-specific helpers and `_redact_secrets` out of `coordinator.py` (-508 lines).
  - **100% Backwards Compatible:** Retained thin delegations in `WSStationCoordinator` and module-level re-exports via `__all__` in `sensor.py`, preserving all existing tests, mock sessions, and public/internal interfaces without breaking changes.

## [2.9.2] - 2026-10-03

### Added

- **Platform test suites:** Added dedicated unit test coverage for config-backed number entities (`tests/test_number_platform.py`), dashboard graph range selector (`tests/test_select_platform.py`), the `weather.*` platform (`tests/test_weather_platform.py`), and forecast provider registry (`tests/test_providers.py`).
- **Translation completeness:** Synchronized all 8 supported language translation files (`de.json`, `es.json`, `fr.json`, `it.json`, `nl.json`, `pl.json`, `pt.json`) with `en.json`, achieving 100% key parity (0 missing keys across all 1,211 translation entries).

### Changed

- **Modernized automation blueprints:** Upgraded all 10 automation blueprints in `blueprints/automation/ws_core/` to use Home Assistant's modern `action:` syntax instead of the deprecated `service:` syntax.
- **Explicit `config_entry` on coordinator:** `WSStationCoordinator` now explicitly receives and stores `config_entry` and passes it to `DataUpdateCoordinator.__init__()`, eliminating the ContextVar deprecation warning targeted for removal in Home Assistant 2026.8.

### Fixed

- **Diagnostics privacy leak for station IDs and APRS callsigns:** Expanded diagnostics redaction to include `cwop_callsign`, `wu_station_id`, `wc_station_id`, `wow_site_id`, `pws_station_id`, and `awekas_username`, ensuring users never accidentally disclose their physical home coordinates when attaching diagnostics to public bug reports.
- **Recorder database bloat prevention:** Added `_unrecorded_attributes` to `WSSensor` (`forecast`, `tiles`, `watt_hours_day`, `hourly`, `raw_times`, `raw_precip`, `active_alerts`, `_climatology_stats`), preventing large multi-element dictionaries and arrays from inflating Home Assistant's SQLite/MariaDB recorder database on every update.
- **Event-loop blocking during climate normals computation:** Wrapped `compute_climate_normals` in `hass.async_add_executor_job` so the 1.3M-iteration computation runs in a background thread instead of blocking Home Assistant's asyncio event loop.
- **Service deregistration on unload:** Unloading the final `ws_core` config entry now properly unregisters domain services (`reset_rain_baseline`, `reset_learning_state`, `export_learning_state`, `apply_calibration`) from Home Assistant.
- **Network timeout hygiene:** Replaced bare integer timeouts across all 11 network call sites in `coordinator.py` with explicit `aiohttp.ClientTimeout(total=...)` objects.

## [2.9.1] - 2026-09-27

### Fixed

- **Dashboard custom card dependencies corrected (issue #159).** In `dashboards/ws_core_dashboard.yaml` and `dashboards/ws_core_dashboard_mobile.yaml`, nonexistent `custom:mushroom-sensor-card` card types were replaced with the standard `custom:mushroom-entity-card`, and nonexistent `custom:mushroom-weather-info-card` was replaced with Home Assistant's built-in `weather-forecast` card. Dashboard validation now verifies card types alongside entity references.

## [2.9.0] - 2026-09-26

### Added

- **Illuminance-based fallback for ET₀ Penman-Monteith.** When no `solar_radiation` source is mapped, an optional "illuminance fallback" (Solar Forecast step of the config/options flow) derives an approximate solar radiation from a mapped illuminance (lux) sensor using a ~0.0079 W/m² per lux daylight conversion factor. `sensor.ws_et0_penman_monteith` reports the value's `radiation_source` attribute (`sensor` or `illuminance_estimate`) so automations can tell a real pyranometer reading from an estimate (accurate to roughly ±25%, since luminous efficacy varies with sky conditions and sun elevation).
- **Repair issue for a silently-missing PM ET₀ sensor.** `sensor.ws_et0_penman_monteith` never appeared when Solar Forecast was enabled but no `solar_radiation` source (and no illuminance fallback) was configured, with no indication why. A Repairs issue now explains it.
- **Nowcast staleness is now visible.** `binary_sensor.ws_rain_expected_1h` exposes `nowcast_fetched_at` and `nowcast_stale` attributes, and a `source` attribute (`nowcast` or `local_fallback`).
- **Local-only nowcast fallback.** When the Open-Meteo nowcast fetch has failed or its cache is older than 2x the fetch interval, `binary_sensor.ws_rain_expected_1h` now falls back to a coarser rain-expected signal derived from the local pressure-trend/Zambretti forecast instead of silently holding a stale value. The entity goes explicitly `unavailable` only if neither a fresh nowcast nor a Zambretti reading exists.

### Fixed

- **Two orphaned entities from an unreleased feature.** `switch.ws_enable_local_forecaster` and `number.ws_forecaster_learning_rate` are leftovers of the v2.0 AI/local-forecaster work that never shipped (v1.8.0 stripped its user-facing surfaces before release), but a handful of instances that briefly ran a pre-release build still carry them as `restored`/`unavailable`. They are now removed from the entity registry on every setup. Other restored/unavailable entities a user has legitimately disabled are untouched.
- **`binary_sensor.ws_rain_expected_1h` used `device_class: moisture`,** which Home Assistant reserves for a *current* wetness/leak reading, not a forecast flag. The device_class has been removed.

## [2.8.1] - 2026-09-25

### Changed

- **Per-sample state advances on a fixed 60-second tick.** Derived values were recomputed on every source-sensor update, and each recompute also advanced the 24h rolling histories, the rain-rate Kalman filter, wind-direction smoothing, degree-day means, spike/drift buffers, alert debounce counters and solar-factor learning. How fast those evolved therefore depended on how often the station reported: a station pushing a dozen entities every 16 s stepped the rain filter many times a minute, alerts debounced in seconds instead of two minutes, and the heating/cooling degree-day mean was weighted towards whenever sensors were busiest. That state now advances only on the 60-second tick. Updates between ticks still refresh every sensor, including the latest reading, but store nothing. The coordinator's redundant built-in 60-second poll was removed, so the tick is the single sampling clock.

- **CI consolidated into `validate.yml`.** `ci.yml` and `hacs.yml` ran the same hassfest, HACS, lint and test jobs a second time on every push and PR; they are removed. `validate.yml` (the workflow behind the README badge) keeps all seven jobs and can now also be run manually.

- **Coordinators are stored on `entry.runtime_data`** instead of `hass.data[DOMAIN]`, the pattern Home Assistant recommends since 2024.4. The services now target only loaded entries.

- **Config and options flows share one implementation of the upload-credential and indoor-room steps** (new `flow_steps.py`), replacing two hand-maintained copies. Step IDs and translations are unchanged. The options flow now cleans input the same way setup does: values are trimmed, a CWOP callsign is upper-cased, blank MQTT prefixes fall back to the defaults, and leaving a service's required credentials blank switches that service off instead of keeping it enabled with no credentials.

### Fixed

- **Setup skipped upload services after Weathercloud.** Each setup step hard-coded its own "what comes next" list, and the lists disagreed: after the Weathercloud credentials step the flow jumped to PWSWeather, WOW, AWEKAS or MQTT and never asked for OWM Stations, Windy or CWOP credentials, so those uploads were enabled but silently never ran. All upload steps now follow one ordered list.
- **Setup could offer a station's own sensors as sources.** Auto-detection only skipped `sensor.ws_*`; a station set up with a different prefix could have its own derived sensors suggested as source sensors when adding another station. Every configured prefix is now excluded.
- **Sensor drift detection flagged ordinary weather.** Its buffers held 288 recomputes (minutes, not the documented 72 h), and a slope was judged after only 20 samples, so a steady morning warm-up could be reported as temperature drift. The window is now 72 h of one-per-minute samples, no slope is judged on less than 24 h of data, and the regression runs once per tick.

## [2.8.0] - 2026-09-25

A correctness release from a full code review. Several derived values change meaning
slightly (noted below), so check automations that compare them against fixed thresholds.

### Fixed

- **Stuck-sensor detection never fired.** `sensor.ws_sensor_stuck`, the temperature/humidity/pressure *stuck* binary sensors and the "stuck sensors" Repairs issue compared each reading with a value stored on the per-cycle data dict, which is rebuilt from scratch every cycle, so nothing was ever flagged. Detection is now time-based: temperature is flagged after 4 h without moving more than 0.05 °C, humidity after 6 h within 0.5 % (never at 0-2 % or 98-100 %, e.g. fog), pressure after 6 h within 0.05 hPa. A count of identical consecutive cycles would have raised false alarms, because cycles run on every source update.
- **Degree-day season totals were wrong.** At midnight the day's running mean was reset *before* it was added to the season, so `sensor.ws_hdd_season` / `sensor.ws_cdd_season` accumulated the new day's first reading instead of the completed day (a 10 °C·day day added about 3). The completed day is now folded in first, `sensor.ws_cdd_season` now resets on 1 January like the others, and a day that ends while Home Assistant is stopped is still counted after the restart. GDD season uses the same logic. Existing season totals are not recomputed.
- **`reset_rain_baseline`, `reset_learning_state` and `export_learning_state` raised `AttributeError` when called without `entry_id`.** The event platform stored a plain dict alongside the coordinators in `hass.data[DOMAIN]`, and these services iterate every value there. Event entities are now kept on their coordinator.
- **FWI moisture codes were dried twice a day and observed at midnight.** After the daily update, every later cycle fed the already-updated codes back in as "yesterday", so the displayed FFMC/DMC/DC (and ISI/BUI/FWI/DSR from them) included an extra day of drying. The daily update also ran on the first reading after local midnight, but the FWI system is defined on noon observations, and the cool, humid night air biased fire danger low. The codes now advance once, on the first reading at or after 12:00 local time (the rolling 24 h rain at noon is exactly the standard noon-to-noon rainfall), and ISI/BUI/FWI/DSR are recomputed from the stored codes with the current wind the rest of the day. Expect higher daytime FWI values than before.
- **The configured pressure-trend window reverted to 3 h after a restart.** Restoring the pressure history rebuilt it with a fixed 12-sample capacity instead of the one derived from `number.ws_pressure_trend_window`.
- **The irrigation need score ignored today's rain.** It read `rain_today_mm` before that cycle had set it, so rain never offset ET₀ in `sensor.ws_irrigation_need_score`.
- **Weather Underground and PWSWeather received the rolling 24 h rain as `dailyrainin`.** The protocol defines it as rain since local midnight, which is what is now sent.
- **Hourly forecast blended local readings twice.** The coordinator blended the first three hourly forecast slots by list position, and the weather entity blended them again, so the current hour was about 91 % local instead of 70 %. The coordinator no longer blends; the weather entity's time-aware 70/40/20 % blend, applied from the current hour, is the only one.
- **`sensor.ws_et0_hourly` assumed daylight was 06:00-18:00 UTC.** It now follows local solar time from the station longitude (it peaked around 04:00 local time on the US west coast) and its hourly values sum to the daily total. Both `sensor.ws_et0_daily` (Hargreaves) and `sensor.ws_et0_penman_monteith` now use the FAO-56 daily mean temperature (T_max + T_min) / 2 instead of the current reading, so they no longer swing with the time of day.
- **`sensor.ws_river_flow` was 1000× too high.** Hub'Eau reports discharge in L/s; it is now converted to the sensor's m³/s.
- **Background loops died on the first unexpected error, and deferred start-up tasks outlived the entry.** All periodic uploads/fetches now log a failed run and retry on the next interval, and every background task (including the first fetches after start-up) is cancelled when the entry unloads, so a quick reload can no longer re-publish MQTT discovery after it was removed.
- **Forecast cards could keep showing stale forecasts.** The weather entity now pushes forecast updates to subscribed frontend cards whenever its data changes.
- **Repairs issues were shared across entries.** With two stations, one entry could overwrite or clear the other's issue (or clear it via *suppress notifications*). Issue IDs now include the config entry, and an entry's issues are removed when the entry is deleted. Leftover issues from the old shared IDs are cleared on start-up.

### Security

- **API keys could appear in the Home Assistant log.** OpenWeatherMap and Pirate Weather carry the key in the request URL, and on an HTTP error other than an auth or rate-limit response the logged aiohttp exception included that URL. They now raise a plain `HTTP <status>` error, and forecast and upload error messages are scrubbed of the configured keys.
- Air quality, solar forecast, Météo Vigilance, Vigicrues and the config-flow checks now use Home Assistant's shared HTTP session instead of opening their own.

### Changed (accuracy)

- **Frost point** used Buck's ice constants for both the humidity reference and the inversion, but relative humidity is measured against liquid water; it was about 1 °C too cold at -10 °C. It now takes vapour pressure from the water curve and inverts on the ice curve, and returns the dew point when the dew point is at or above 0 °C.
- **US AQI** uses the EPA's 2024 PM2.5 breakpoints (Good = 0-9.0 µg/m³) and truncates concentrations as the EPA specifies, so values between bands (e.g. 9.05 µg/m³) no longer drop the PM2.5 sub-index. Readings that were "Good" at 9-12 µg/m³ are now "Moderate".
- **Wind gust** now receives the wind-speed calibration offset (same anemometer); a positive offset could previously raise a false "gust below wind speed" flag.
- **Source units:** pressure sources in kPa or psi and wind sources in ft/s are now converted (kPa was previously read as hPa).
- **Current condition:** an illuminance reading of exactly 0 lx is now used as-is instead of being treated as missing (daylight).
- **CWOP:** 100 % humidity is sent as `h00` as APRS requires (was `h100`), and the packet now includes rain since local midnight (`P`).

### Internal

- `tests/` and `scripts/` are now linted and format-checked in CI; 27 regression tests cover the fixes above.

## [2.7.7] - 2026-09-19

### Fixed

- **Windrose dashboard example updated for lovelace-windrose-card v2.x (PR #151):** the vanilla dashboard now uses `data_period.period_back: -24h` instead of the removed `hours_to_show: 24` option.
- **Penman-Monteith ET₀ used instantaneous solar radiation as a 24-hour daily mean (issue #152):** the mapped solar sensor reports instantaneous W/m², but FAO-56 converts its radiation input as a daily mean. At solar noon this could inflate `sensor.ws_et0_penman_monteith` several-fold and make it follow the daytime solar curve. The coordinator now snapshots the completed day's accumulated solar irradiation, persists it across restarts, divides that Wh/m² total by 24 hours, and uses the resulting true daily-mean W/m² on the following day. Until one complete day of measured solar energy is available, the Penman-Monteith sensor remains unavailable rather than publishing a knowingly invalid estimate.

## [2.7.6] - 2026-09-17

### Fixed

- **Options flow: restrict auto-detection to sensor domain and keep cleared optional sources clear (issue #149):**
  - **Restrict auto-detection to sensor domain:** `_guess_defaults` now filters candidate entities strictly to the `sensor.` domain (`s.entity_id.startswith("sensor.")`), excluding entities from other domains such as `binary_sensor.*_battery` (e.g. Ecowitt WH65 battery status) or switches. This eliminates the `"Entity binary_sensor... belongs to domain binary_sensor, expected 'sensor'"` schema validation error.
  - **Preserve cleared optional sources on reopening Options:** `_current_sources_for_options` now reads configuration directly from `config_entry.options` (preventing keys deleted in options from being revived from `config_entry.data`). Furthermore, optional sources are no longer auto-guessed in the Options flow, ensuring optional fields deliberately cleared or not configured remain empty when reopening the options dialog.

## [2.7.5] - 2026-09-16

### Fixed

- **Options flow: source sensor validation and field clearing persistence (issue #149):**
  - **Entity Registry fallback:** `_validate_numeric_sensor` now falls back to checking Home Assistant's Entity Registry if an entity has no state in `hass.states` yet. This resolves false "Entity not found in Home Assistant" errors for registered sensors (e.g. Ecowitt GW3000A) during startup or between push update intervals.
  - **Tolerate unavailable/unknown states:** Source sensors currently sitting at `unavailable` or `unknown` (common after Home Assistant restarts or during sensor sleep) are now accepted rather than rejected as missing. Genuine validation failures are logged at `WARNING` level so they appear in default Home Assistant logs without custom logger YAML configuration.
  - **Cleared fields stay cleared:** Fixed `_merge_submitted_sources` so that fields cleared via the entity picker's X button (which Home Assistant frontend omits from the submission payload) are properly removed from pre-fill defaults rather than reverting on re-render.
  - **Auto-detection self-exclusion:** `_guess_defaults` now excludes Weather Station Core's own derived sensors (`sensor.ws_*`) so they are never suggested as source inputs.

## [2.7.4] - 2026-09-15

### Fixed

- **Options flow: source-sensor fields silently reverted on a validation error (issue #149):** the required/optional source-mapping steps - both the initial setup wizard and the post-install Options flow - rebuilt their pre-fill values from the stored config entry on every render, including the re-render after a validation error. So if any field on the page failed validation, every other field silently reverted to its old guessed/stored value, and a field the user had just cleared with the picker's X button reappeared pre-filled with its old value on the very next render. Matches the "Dew Point keeps reappearing and I can't save anything else" behavior reported by @Coolsero. The just-submitted values are now preserved across the re-render. Also added debug logging on the `entity_not_found` validation path to help pin down the remaining, unreproduced part of #149.

## [2.7.3] - 2026-09-13

### Added

- **South America (East) climate region (issue #147):** the southern hemisphere previously only offered `australia`, whose wind patterns are half inverted for the east coast of South America. `australia` maps wet to `N`/`W` and dry to `S`/`E`; in the Río de la Plata region north winds are indeed wet (warm humid subtropical air ahead of storms) and southerlies are indeed dry (the *pampero*, a cold dry outbreak that clears the sky), but west winds are continental and dry here, and east/southeast is the *sudestada* — a persistent onshore rain event and the region's signature bad-weather pattern. Under `australia` the Zambretti forecast and the local rain probability both trended toward "improving" exactly when a *sudestada* was setting in. The new `south_america_east` region maps wet to `N`/`E` and dry to `S`/`W`, keeps the generic pressure thresholds (Buenos Aires mean SLP is ~1013 hPa), and is auto-detected for southern-hemisphere longitudes between -75 and -34. Existing installs are unaffected; the region has to be selected in the options flow. Thanks to @testacode (#148).

## [2.7.2] - 2026-09-03

### Fixed

- **`sensor.ws_nowcast_confidence` was created with a mangled entity ID.** `_slug_for_key()`'s fallback stripped the substring `_c` (and `_ms`/`_hpa`/`_mmph`) *anywhere* in the key rather than only as a trailing unit suffix, so `nowcast_confidence` became `sensor.ws_nowcastonfidence`. It is the only sensor that was affected. The strip is now anchored to the end of the key. New installs get the correct `sensor.ws_nowcast_confidence`; existing installs keep the old ID until you delete and let the entity regenerate (same as issue #134).
- **Documentation referenced several entity IDs that don't exist.** `docs/sensors.md`, the irrigation/lightning/nowcast guides, `docs/use_cases.md` and `README.md` used names like `sensor.ws_et0_pm_daily`, `sensor.ws_rain_today`, `sensor.ws_dry_streak`, `sensor.ws_temperature_high_normal`, `sensor.ws_pwsweather_upload_status`, `sensor.ws_soil_moisture` and `number.ws_lightning_proximity_threshold`. Corrected to the real IDs (`sensor.ws_et0_penman_monteith`, `sensor.ws_rain_today_mm`, `sensor.ws_dry_streak_days`, `sensor.ws_temp_high_normal`, `sensor.ws_pws_upload_status`, `sensor.ws_soil_moisture_pct`, `number.ws_lightning_proximity`, etc.). Regenerated `docs/entity_map.html`.

## [2.7.1] - 2026-09-03

### Added

- **Snowiest Day record sensor (issue #144):** `sensor.ws_snow_record_day` (part of the opt-in Snow group) tracks the highest single-day estimated snow accumulation ever seen for this config entry, with a `date` attribute showing when that record was set. Like the all-time temperature and gust extremes it only ever steps up and never resets, and it survives restarts. Still a heuristic derived from rain rate, not a measurement. Added to the Snow section of the full, vanilla, and detailed dashboards.

### Fixed

- **`AttributeError` in Blitzortung auto-discovery took down the whole integration (issue #142):** `_discover_blitzortung()` scans *every* entity in the registry and called `.lower()` on each entity's `unique_id`. A few integrations (e.g. `nuki`) store `unique_id` as an `int`, so `async_setup_entry` crashed with `AttributeError: 'int' object has no attribute 'lower'` before it ever reached a Blitzortung entity, leaving every `sensor.ws_*` unavailable. The `unique_id` is now coerced to `str` and only inspected after the platform/prefix filter. Pre-existing bug, not new in 2.7.0. Thanks to @denisb88 for the detailed report.
- **Rain Next 60 min showed ~15 decimal places in inches (issue #141):** the nowcast total is rounded to 2 dp in millimetres, but the sensor had no `device_class` or `suggested_display_precision`, so once converted to inches Home Assistant rendered the raw float (e.g. `0.03937007874015748 in`). It now declares `device_class: precipitation` and 2-decimal display precision, matching the other rain accumulators. Thanks to @doctrdre for the report.

### Translations

- **French:** completed `fr.json` coverage for the v2.7 opt-in features (snow, adaptive calibration, historical climate normals) and their sensors, plus small wording fixes. Thanks to @Benjamin45590 (#143).

### Docs

- Regenerated `docs/entity_map.html` (it had drifted back to v2.6.2) and added the Snowiest Day sensor to `docs/sensors.md`.

## [2.7.0] - 2026-09-01

### Added

- **Adaptive Sensor Calibration (opt-in, off by default):** a new `sensor.ws_auto_calibration` feature that learns a slow bias estimate against the same regional forecast reference point already used for neighbor QC, and - once confident (roughly 10 days of hourly samples) and the bias persistently clears a noise deadband - nudges the existing `cal_temp_c`/`cal_humidity`/`cal_pressure_hpa` calibration offsets by a small, bounded amount at most once per day. Never overshoots the learned bias, and is fully reversible by turning the feature off or editing the calibration numbers by hand at any time. Enable under **Configure → Features → Adaptive Sensor Calibration**.
- **Historical Climate Normals (opt-in, off by default):** `sensor.ws_temperature_anomaly_normal` and `sensor.ws_rain_anomaly_normal` compare today against the long-term historical average for *this specific calendar day* at your location (~10 years of Open-Meteo archive/ERA5 data, one request, refreshed monthly) - distinct from the existing `_anomaly_30d`/`_90d` sensors, which compare against the station's own recent rolling average. Also adds `sensor.ws_temperature_high_normal`, `_low_normal`, and `sensor.ws_rain_normal`. Enable under **Configure → Features → Historical Climate Normals**.
- **Snow (opt-in, off by default):** since no station-agnostic snow gauge exists, `sensor.ws_snow_phase` and `binary_sensor.ws_snow_falling` estimate precipitation phase (rain/sleet/snow) from wet-bulb temperature, and `sensor.ws_snow_rate` plus day/month/year accumulators (`sensor.ws_snow_today`/`_this_month`/`_this_year`) estimate snow accumulation from your existing rain rate via a temperature-dependent snow-to-liquid ratio. Heuristic, not a measurement - never touches the existing rain sensors. Follows the same metric/imperial unit preference as rain (cm/in). Enable under **Configure → Features → Snow**.
- **Storm/event log on every dashboard:** the "Recent Weather Events" logbook card (rain start/stop, frost/thaw, lightning) was only on the full `ws_core_dashboard.yaml`; it's now on the vanilla and mobile dashboards too, and the window was extended from 24h to 72h everywhere.

### Fixed

- **Opt-in features enabled during initial setup could stay inactive until Configure was opened once:** the initial setup wizard writes every `enable_*` toggle into the config entry's `data`, but several per-cycle checks in the coordinator (e.g. soil sensors, calibration offsets, alert thresholds) only ever looked at the entry's `options`, which starts empty until the Configure dialog is opened and saved for the first time. The affected sensor entities existed but sat unavailable in the meantime. `entry_options` is now a proper merge of `data` (base) and `options` (override) from the moment the integration starts, so a feature enabled in the initial wizard works immediately.

## [2.6.9] - 2026-08-28

### Fixed

- **Mobile dashboard: `mushroom-weather-card` typo (follow-up to #82):** the 2.6.7-era fix that corrected `custom:mushroom-weather-card` to the real card type, `custom:mushroom-weather-info-card`, only touched `ws_core_dashboard.yaml` and missed the identical typo in `ws_core_dashboard_mobile.yaml`. Anyone using the mobile dashboard still hit a `Custom element doesn't exist: mushroom-weather-card` configuration error. Both dashboard files now use the correct card type.

## [2.6.8] - 2026-08-23

### Fixed

- **Rain Rate Max (24h) reset to zero on every HA restart (issue #139):** the rolling 24-hour rain-rate-max window is tracked in a plain in-memory deque, separate from the runtime history object that the integration already persists across restarts (used for the 24h temperature, gust, and rain-total windows). Because this deque was missing from that persistence pair entirely, it always started empty after a restart, so the very first coordinator update replaced the sensor's restored display value with a fresh single-sample "max" - effectively whatever the current rain rate happened to be, which reads as a reset to zero if it isn't actively raining. It's now saved and restored with the same 24h pruning as the other rolling windows. Thanks to @jake404 for the report (#139).

## [2.6.7] - 2026-08-17

### Fixed

- **Altitude sensors showed five decimal places (issue #137):** Cloud Base and Freezing Level are stored internally in metres and converted to the user's display unit (feet, if configured), but neither had a `suggested_display_precision`, so Home Assistant showed the raw converted float - e.g. `1234.56789 ft` instead of a clean whole number. Both now round to 0 decimal places for display, matching the other altitude-based sensors.

## [2.6.6] - 2026-08-11

### Fixed

- **Entity prefix consistency (issue #134):** most sensors (temperature, humidity, pressure, wind, and the two Vigicrues river sensors) ignored the configured entity prefix on a fresh install and were created as `sensor.weather_station_*` instead of `sensor.{prefix}_*`, breaking the pre-built dashboards which expect a consistent prefix. The 2.6.2 fix for the related "renamed entities revert on restart" bug relied on `_attr_suggested_object_id`, which Home Assistant only honours as a raw object id when `has_entity_name` is False; with `has_entity_name = True` (used by every entity here) it's treated as `object_id_base` and gets prefixed with the device name ("Weather Station") instead. All platforms (sensor, binary_sensor, number, select, switch, weather, event) now set `entity_id` directly at construction time, which Home Assistant *does* use verbatim regardless of `has_entity_name`. This also let us drop the ad-hoc "rename back to the expected id on every restart" logic a few platforms had grown as a workaround - which had its own bug of silently reverting a user's manual rename on every Home Assistant restart. If you already have entities stuck under the wrong `weather_station_` prefix, this fix only applies to newly created entities; rename the existing ones (or remove and let them regenerate) to match.
- **Vigicrues auto-detect and station picker stuck on HTTP 206 (issue #133):** Hub'Eau's station-lookup endpoint routinely answers HTTP 206 (Partial Content) rather than 200 whenever the result set doesn't include every matching station - this is normal, not an error, and the same coordinator already accepted it for the observations endpoint. The auto-detect fetch and the config/options flow's station dropdown only accepted a strict 200, so auto-detect looped on a `Vigicrues: auto-detect HTTP 206` warning every ~15 minutes and never resolved a station, and the manual "Stations Vigicrues" picker only ever showed "Auto (nearest station)". Both now accept 206 alongside 200.
- **Rain rate sawtooth (issue #132):** rain rate was computed as the instantaneous delta since the previous ~60s poll cycle. When the underlying rain-total sensor only updates in discrete bucket-tip increments, a tip landing inside one poll cycle read as a brief, disproportionate spike (e.g. 56 mm/h from a single 0.2-1mm tip) that decayed back to zero before the next tip - repeating for as long as it rained. Rain rate is now averaged over a short (10-minute) sliding window of the same rain-total history already tracked for the 1h/24h accumulation sensors, so a steady rain reads as a steady rate instead of oscillating every cycle.
- **Config flow: optional sensor fields couldn't be cleared (issue #135):** the optional source-sensor pickers (and the named-room temp/humidity/CO₂ pickers) pre-filled auto-detected guesses using a hard `default=`, which Home Assistant's entity picker cannot be cleared back to empty - if the guess was wrong, unavailable, or the wrong type, the form couldn't be saved at all. These fields now use `description={"suggested_value": ...}` instead, which still shows the same pre-filled suggestion but leaves the field genuinely optional and clearable.

## [2.6.5] - 2026-07-29

### Added

- **All-time longest streak records (issue #127 follow-up):** `sensor.ws_dry_streak_record`, `sensor.ws_heat_streak_record`, and `sensor.ws_frost_streak_record` track the longest dry/heat/frost streak ever recorded, separate from the existing `sensor.ws_dry_streak_days` / `_heat_streak_days` / `_frost_streak_days`, which reset the moment the current streak breaks. The record sensors never reset, so you can see e.g. the longest frost streak since the station started recording. Thanks to @Benjamin45590 for the follow-up (#127).

## [2.6.4] - 2026-07-29

### Added

- **Weekly and monthly temperature extremes (issue #127):** `sensor.ws_temperature_high_week` / `sensor.ws_temperature_low_week` (reset on the ISO week boundary, Monday, exposing a `week_ref` attribute) and `sensor.ws_temperature_high_month` / `sensor.ws_temperature_low_month` (reset on the 1st, exposing a `month_ref` attribute). Same pipeline, restore behaviour, and restart-persistence as the existing 24h/yearly/all-time temperature extreme sensors.
- **Monthly, yearly and all-time wind gust max (issue #127):** `sensor.ws_wind_gust_max_month`, `sensor.ws_wind_gust_max_year` (each reset on their period boundary, exposing a `month_ref` / `year_ref` attribute) and `sensor.ws_wind_gust_max_all_time` (never resets). Complements the existing `sensor.ws_wind_gust_max_24h`.

### Fixed

- **French translation for yearly/all-time temperature sensors:** `fr.json` was missing the names added in 2.6.3 for `sensor.ws_temperature_high_year` / `_low_year` / `_high_all_time` / `_low_all_time`, so those four sensors fell back to their English translation key on a French install. Thanks to @Benjamin45590 (#126).
- **Named indoor room sensors are now translatable (issue #128):** the per-room indoor temperature-delta, humidity, CO₂ and comfort sensors (added in 2.6.0) had their display name hardcoded in English (e.g. `"Humidity - {room}"`), bypassing Home Assistant's translation system entirely. They now use a `{room_name}` translation placeholder so their label follows the configured language, matching every other sensor in the integration.

## [2.6.3] - 2026-07-27

### Added

- **Yearly and all-time temperature extremes (issue #124):** four new sensors track temperature highs/lows beyond the existing rolling 24h window - `sensor.ws_temperature_high_year` / `sensor.ws_temperature_low_year` (reset automatically on January 1st, exposing a `year_ref` attribute so you can see which year the running extreme belongs to) and `sensor.ws_temperature_high_all_time` / `sensor.ws_temperature_low_all_time` (persist indefinitely - the record high/low since the station was set up, no automatic reset). All four hook into the same raw temperature pipeline that feeds the `_24h` sensors, are backed by `RestoreEntity` so they show their last value immediately on a Home Assistant restart, and their underlying extremes survive restarts via the existing history-persistence store.

### Fixed

- **French translation:** removed a stray `{provider}` placeholder from the `forecast_api_failures` repair title that didn't render (the description below it already includes the provider name). Thanks to @Benjamin45590 (#125).

## [2.6.2] - 2026-07-03

### Security

- **Diagnostics no longer leak credentials.** The config-entry diagnostics export
  previously included the full `entry.data` and `entry.options`, which contain
  forecast and upload-network API keys, passwords, and passcodes (Weather
  Underground, Weathercloud, PWSWeather, WOW, AWEKAS, OWM, Windy, CWOP, and the
  forecast provider). All fields whose name looks like a credential
  (`key`/`password`/`passcode`/`secret`/`token`/`auth`), plus location
  coordinates, are now redacted, including inside nested per-network blocks.
  If you shared a diagnostics export from an earlier version, rotate the exposed
  keys.

### Fixed

- **User-renamed entities are no longer reverted on restart.** The sensor
  platform used to force every entity id back to `sensor.{prefix}_{key}` on each
  startup, silently undoing manual renames and splitting recorder history. Entity
  ids are now set once at creation (fresh installs still get `sensor.ws_*`) and
  then left under user control.
- **Alert blueprints now respect their cooldown.** Several blueprints referenced
  their inputs inside Jinja templates without mapping them into `variables:`, so
  the value resolved to nothing. Most visibly, the `cooldown_hours` setting on the
  frost, storm, and fire-danger alerts did nothing and alerts could repeat on
  every trigger. All blueprint inputs used in templates are now mapped, and the
  storm and fire-danger blueprints gained the missing cooldown condition.
- **Penman-Monteith ET0 now uses your real latitude.** The FAO-56 ET0 calculation
  hardcoded latitude 37 N for the extraterrestrial-radiation term, biasing the
  irrigation figure for every site away from that latitude. It now uses the
  configured location latitude.
- **Fire Weather Index is correct in the Southern Hemisphere.** The DMC/DC
  day-length tables were Northern-Hemisphere only, so seasonal drying was
  six months out of phase south of the equator. `compute_fwi` now shifts the
  tables based on the configured hemisphere.
- **Timezone-correct time handling.** The current-condition classifier and the
  weather-entity forecast alignment used the host clock (`datetime.now()`) instead
  of the Home Assistant timezone; they now use `dt_util.now()`.
- **Docs and badge fixes.** The README build badge pointed at `validate.yaml`
  (the workflow is `validate.yml`); the sensors reference claimed an outdated
  version; and the science docs incorrectly stated that 24h windows reset on
  restart (they are persisted and restored).

### Changed

- **Sea-level pressure now uses a 12-hour mean temperature** for the hypsometric
  reduction, as recommended by WMO, instead of the instantaneous temperature.
  This removes a spurious diurnal wave from MSLP. Because MSLP feeds the Zambretti
  forecast, the forecast-agreement sensor, and the local rain-probability index,
  those values may shift slightly compared with earlier versions, especially at
  higher-elevation stations. The reduction falls back to the instantaneous
  temperature until at least an hour of history is available (for example, just
  after setup).
- ET0 and FWI values will change for sites affected by the two fixes above; this
  is a correctness improvement, not a regression.

## [2.6.1] - 2026-07-01

### Added

- **Named indoor rooms during initial setup (PR #120):** the add/edit/remove indoor rooms screen introduced in 2.6.0 for the options flow is now also available during first-time setup (Configure Weather Station -> Features -> Indoor Rooms), so multi-room monitoring can be configured without a follow-up trip to Options. Thanks @Benjamin45590.

### Fixed

- **Indoor Rooms step skipped in Options flow when Vigicrues was also enabled:** finishing the Vigicrues station step used to jump straight to Upload Services, bypassing the Indoor Rooms step entirely whenever both features were enabled. Options-flow navigation now correctly chains through every enabled feature step in order.
- **Missing English translations for the new indoor-room setup steps:** PR #120 added the new config-flow steps but only PR #121 supplied translations (French only). Added the corresponding `strings.json` / `en.json` entries so the flow renders correctly in English.

## [2.6.0] - 2026-06-30

### Added

- **Multiple indoor rooms with per-room comfort (issue #115):** the indoor monitoring feature now supports any number of named rooms, each with its own temperature, humidity and/or CO2 sensor. Every room gets dedicated sensors - indoor/outdoor temperature delta, humidity (with delta), CO2, and a composite comfort score (0-100) - created only for the metrics you assign. Rooms are managed from a new add/edit/remove screen in the options flow (Configure -> Indoor Rooms). Existing temperature-only rooms from 2.0.5 are migrated automatically (config schema v3 -> v4) and keep their delta sensors. Indoor comfort scoring is shared between the main indoor group and rooms via a single algorithm.

## [2.5.5] - 2026-06-30

### Fixed

- **Thunderstorm risk sensor unit (#113):** `sensor.ws_thunderstorm_risk` returns a 0-100 index but declared no unit, so Home Assistant could not render it as a percentage or build long-term statistics. It now reports `%`. Thanks @Benjamin45590.
- **French notification switch was inverted (issue #114):** the `ws_suppress_notifications` switch read "Bloquer les notifications HA" (Block) in French while every other language and the underlying logic use "Enable HA Notifications" semantics. French users who turned the switch ON to block notifications were actually enabling them, so HA Repairs alerts (e.g. stale-sensor warnings) kept appearing. The French label is now "Activer les notifications HA", consistent with the switch behaviour and all other locales.

## [2.5.2] - 2026-06-25

### Fixed

- **French translation metadata:** Updated `fr.json` from PR #108 and repaired JSON syntax so Home Assistant can load the French translation bundle.

## [2.5.1] - 2026-06-24

### Fixed

- **Compatibility with HA 2024.6 - 2024.12:** `sensor.py` referenced `SensorDeviceClass.WIND_DIRECTION` and `SensorStateClass.MEASUREMENT_ANGLE` (added in HA 2025.1) unconditionally, while the declared minimum is HA 2024.6.0. On those older cores the sensor platform failed to load with `AttributeError`. Both are now resolved defensively, so older cores fall back to a plain numeric `°` wind-direction sensor instead of crashing.

### Internal

- Added `tests/test_sensor_platform.py` (imports the sensor module so HA-version incompatibilities are caught by CI) and `tests/test_migration.py` (covers the v2 -> v3 hemisphere/climate-region slug migration).

## [2.5.0] - 2026-06-23

### Added

- **Frost Risk sensor (issue #105):** `frost_risk` was computed internally but never exposed. It is now a proper sensor (high / probable / unlikely / no risk) with EN/FR translations.
- **Localized conditions summary & alerts (issue #104):** The `conditions_summary` and `alert_message` sensor states are now localized to the Home Assistant language (English and French, with English fallback) instead of always being English.

### Changed

- **Translatable Hemisphere / Climate region selectors (issue #104):** The hemisphere and climate-region option values are now lowercase slugs (e.g. `Atlantic Europe` -> `atlantic_europe`) so the dropdowns can be translated. Existing config entries are migrated automatically (config schema v2 -> v3). French labels added.
- **Translated Air Quality / Pollen step descriptions (issue #104):** These config and options-flow steps no longer carry hardcoded English text; descriptions are now in the translation files (EN/FR).
- **Friendlier Forecast Provider state (issue #104):** The `forecast_provider` sensor now shows human-readable provider names (e.g. "Home Assistant weather entity" instead of `ha_weather_entity`).

### Fixed

- **Nonexistent MDI icons (issue #105):** `WS Forecast Daily`, `WS Forecast Tiles`, and `WS Indoor Humidity` used MDI icons that do not exist and rendered blank. Replaced with `mdi:api`, `mdi:weather-partly-cloudy`, and `mdi:water-percent`.

### Notes

- Unit-selector labels (`°C`/`m/s`/`hPa` etc.) remain in English for now; translating them needs a separate option-value migration and is tracked for a later release.

## [2.4.1] - 2026-06-23

### Fixed

- **Lightning source validation (issue #88):** The config and options flows no longer reject lightning distance/azimuth/count sensors as "entity not found" when they sit at `unknown`/`unavailable`. These sensors are normally idle outside of an active strike, so the validator now tolerates an unknown state for them while still requiring the entity to exist.

## [2.4.0] - 2026-06-21

### 🚀 Major Adoption & UX Update (The "Launch" Release)

This release drastically simplifies the setup process and cleans up the Home Assistant UI, preparing the integration for the default HACS store.

### Added

- **Auto-Discovery:** The Config Flow now actively scans your Home Assistant instance for Ecowitt, WeatherFlow, and Ambient Weather integrations. If found, it automatically fills in all 7 required sensor mappings for a "one-click" setup experience.
- **Onboarding Dashboards:** The success screen of the configuration flow now directly links to the recommended UI dashboards and automation blueprints.
- **New Blueprints:** Added native `heat_stress` (UTCI) and `poor_aqi` blueprints. All blueprints now include `source_url` for seamless 1-click importing via the HA UI.
- **Hardware Mapping Guide:** Added a comprehensive [Hardware Mapping Guide](docs/hardware_mapping.md) for users with manual setups.

### Changed

- **Taming Entity Vomit:** Over 30 "advanced" niche sensors (like ET0, FWI sub-components, and Frost Point) are now disabled by default for new installations to prevent dashboard clutter. You can easily re-enable them in the Entities UI.
- **Diagnostic Categories:** 10+ debugging and internal state entities (e.g., Climatology Stats, Package OK) have been moved to the Home Assistant `DIAGNOSTIC` category, hiding them from auto-generated Lovelace dashboards.
- **README & Science Docs:** Completely rewrote the `README.md` to focus on practical automations and outcomes. Moved the dense meteorological formulas into a dedicated `docs/science.md` file.

### Fixed

- **Windows Compatibility:** Resolved a massive test suite failure (`pytest-socket` breaking the `ProactorEventLoop`) that prevented Windows developers from running the tests locally. The suite is now 100% green.

## [2.3.0] - 2026-06-19

### Added

- **Descriptive Frost Risk diagnostic sensor (#90).** A new optional `sensor.ws_frost_risk` provides a categorized text state (`no_risk`, `unlikely`, `probable`, `high`) based on the current and forecasted daily minimum temperatures.

### Fixed

- **Vigicrues Entity Naming & Localization (#89).** Vigicrues sensors (`ws_river_level` and `ws_river_flow`) no longer have hardcoded English prefixes ("WS River Level — ") and now use Home Assistant's native translation system with dynamic placeholders for the station/river name, supporting full localization (e.g. French "Hauteur d'eau").
- **Translation Placeholder Mismatch in French (#91).** Corrected a schema error in `fr.json` for the `forecast_api_failures` error message where `{provider}` was missing, causing a formatting exception.
- **Config Flow Discoverability Hassfest Error.** The config flow now correctly sets an `async_set_unique_id` to comply with Home Assistant architectural requirements for discoverable configurations containing MQTT dependencies.

## [2.2.0] - 2026-06-18

### Added

- **Per-measurement unit selection (#84).** The "Display units" step in the setup wizard and the Configure dialog now expose individual unit selectors for every measurement type, in addition to the existing overall units preset:
  - **Wind speed** - m/s, km/h, mph, kn (knots)
  - **Pressure** - hPa, inHg, mmHg
  - **Rainfall** - mm, in
  - **Distance** (lightning distance) - km, mi
  - **Altitude** (cloud base, freezing level) - m, ft
  - All new selectors default to `auto`, which follows your Home Assistant unit system - fully backward-compatible with existing installs.
  - Individual selections take precedence over the overall units preset. Alert thresholds in the alerts step display in the configured unit.
  - Sensors that restore their last known value (ET0, rain accumulators, max gust, max rain rate) automatically discard stale restored values when the unit preference changes between restarts, preventing display corruption.

## [2.1.3] - 2026-06-16

### Fixed

- **CWOP skipped in options flow (Configure) when combined with other uploaders (#83).** The previous fix (v2.1.2) corrected the initial setup wizard but missed the options flow (Configure button), which has a separate set of step handlers. All five options flow upload handlers (`weathercloud_opt`, `pwsweather_opt`, `wow_opt`, `awekas_opt`, `owm_stations_opt`) had the same incomplete chain and now correctly route to CWOP before MQTT/save.

## [2.1.2] - 2026-06-16

### Fixed

- **CWOP skipped in options flow when combined with other uploaders (#83).** The upload-service step chain was incomplete in four handlers (`pwsweather`, `wow`, `awekas`, `owm_stations`): each jumped straight to MQTT/alerts after its own step, bypassing all later steps (OWM Stations, Windy, CWOP). Enabling PWSWeather + CWOP simultaneously left CWOP unconfigured and silently disabled. The chain now walks all remaining steps in the correct order.
- **Blitzortung auto-discovery misses some installs (#75).** Discovery now also matches by `sensor.blitzortung_*` entity_id prefix, covering forks or installs where the integration platform name differs. The lightning counter pattern now also checks for `"count"` in the entity_id (previously only `"counter"` was checked there).

### Changed

- **French translations (PR #81).** Added translations for soil sensors, `conditions_summary`, `forecast_brier_*`, `nowcast_confidence`, 90-day anomaly sensors, and various terminology improvements contributed by Benjamin45590. Corrected two strings that were accidentally left in English.

## [2.1.0] - 2026-06-13

### Added

- **Nowcast local blending.** The precipitation nowcast now blends live local gauge data into the first two 15-minute NWP buckets (70% local / 30% NWP for t+0–15 min; 50/50 at t+15–30 min) when the local rain rate sensor confirms active precipitation. A new diagnostic sensor `sensor.ws_nowcast_confidence` (`high` / `medium` / `low`) reflects how well the local gauge and NWP grid agree. Sensor is gated behind the Precipitation Nowcast feature toggle.

- **Soil sensor support.** New optional feature group (disabled by default) that reads soil moisture (volumetric %, auto-normalised from 0–1 or 0–100 formats) and soil temperature sensors. Derives:
  - `sensor.ws_soil_moisture` — volumetric soil moisture %
  - `sensor.ws_soil_temperature` — soil temperature °C
  - `sensor.ws_soil_moisture_deficit` — field-capacity deficit (40% FC minus current)
  - `sensor.ws_irrigation_need` — text label: None / Low / Moderate / High / Critical
  - `sensor.ws_irrigation_need_score` — 0–100 numeric irrigation demand score based on soil deficit and net ET₀ demand
  Enable in Configure → Features → Soil sensors.

- **Seasonal anomaly sensors (90-day climatology).** The rolling climatology buffer has been extended from 30 to 90 days. Two new diagnostic sensors compare the most recent 30-day period against the 90-day seasonal baseline:
  - `sensor.ws_temp_anomaly_90d` — temperature anomaly (°C above/below the 90-day mean)
  - `sensor.ws_rain_anomaly_90d` — precipitation anomaly (mm/d above/below the 90-day mean)
  Both sensors activate after 60 days of data and are gated behind the Diagnostics feature toggle.

- **Individual forecast skill sensors.** Three new diagnostic entities expose the per-source Brier score and learned blend weight that the self-learning rain probability system maintains internally:
  - `sensor.ws_forecast_brier_local` — Brier score for the local sensor model (lower is better)
  - `sensor.ws_forecast_brier_api` — Brier score for the NWP API model
  - `sensor.ws_forecast_blend_weight_local` — current learned weight of the local model (%)
  All three are gated behind the Diagnostics feature toggle and require ≥10 verified forecast outcomes.

- **Alert hysteresis / debounce.** Wind, rain, and freeze alert states now require a condition to be sustained for 2 consecutive update ticks before activating, and must be absent for 3 ticks before clearing. Eliminates chatty automations caused by sensor noise around threshold boundaries. Configurable via `ALERT_DEBOUNCE_ON_TICKS` and `ALERT_DEBOUNCE_OFF_TICKS` in `const.py`.

- **Current conditions text summary.** New always-on sensor `sensor.ws_conditions_summary` provides a human-readable description of current conditions (e.g. "Warm · 68% RH · Light rain · SE 12 km/h"). Useful for notification templates, TTS announcements, and Assist voice responses. Attributes include temperature, feels-like, humidity, rain rate, wind, and condition label.

- **HA Repairs issues for sensor faults.** Two new issue types appear in Settings → Repairs when sensor hardware problems are detected:
  - `stuck_sensors` — fires when one or more sensors report an unchanged value for an extended period (typical of frozen/failed sensor hardware)
  - `sensor_drift_detected` — fires when a sensor's value diverges from its historical pattern beyond expected bounds (e.g. mounting shift, electronics degradation)
  Both issues are cleared automatically when the sensor recovers or when Suppress Notifications is enabled.

- **Five automation blueprints.** Import-ready blueprints in `blueprints/automation/ws_core/`:
  - `heat_alert.yaml` — notifies when feels-like exceeds a threshold for ≥5 minutes
  - `freeze_alert.yaml` — notifies when temperature drops to or below a freeze threshold; optionally shuts off an irrigation switch
  - `rain_start.yaml` — triggers on rain start and/or stop; configurable rain rate threshold, optional actions for each event
  - `high_wind.yaml` — notifies on gust exceedances; optionally retracts covers/awnings
  - `poor_aqi.yaml` — notifies when AQI exceeds threshold for ≥10 minutes; optionally closes windows and activates air purifiers

- **Calibration service range validation.** The `ws_core.apply_calibration` service now enforces the same bounds used by the UI number entities via voluptuous `Range()` validators (temp ±10 °C, humidity ±20%, pressure ±10 hPa, wind ±5 m/s). A HA Repairs advisory (`large_calibration_offset`) fires when any applied offset exceeds 50% of its maximum, suggesting possible sensor hardware failure rather than calibration drift.

- **`WsData` typed coordinator model.** A new `models.py` module introduces `WsData(dict)` — a `dict` subclass with typed annotations for all ~140 coordinator data fields. IDE tools now provide autocomplete and type hints for all sensor data keys with zero breaking changes to existing code.

- **Voice/Assist optimisation.** The `weather.*` entity now sets `native_precipitation_unit = mm` and `suggested_display_precision = 1` for cleaner display in the frontend and Assist responses. The `attribution` property now always returns a non-null string.

### Changed

- **Climatology buffer extended from 30 to 90 days.** The rolling climatology window (`CLIMATOLOGY_WINDOW`) has been increased from 30 to 90 days. The existing 30-day anomaly sensors (`sensor.ws_temp_anomaly_30d`, `sensor.ws_rain_anomaly_30d`) are unaffected and continue to use the most recent 30 days; they now have a richer baseline to compare against.

- **`suggested_display_precision = 1` added to temperature and precipitation sensors.** All temperature sensors (dew point, feels-like, wet-bulb, frost point, 24h high/low/average) and precipitation sensors (rain rate, 1h/24h/today/week/month/year accumulators) now declare 1 decimal place as the preferred display precision for the HA frontend statistics graphs.

### Fixed

- **Calibration service accepted out-of-range offsets.** Offsets larger than the sensor's expected calibration range (e.g. `cal_temp_c: 100`) were silently written to the config entry options, corrupting all derived sensors. Voluptuous range validation now rejects these before writing.

## [2.0.8] - 2026-06-13

### Fixed

- **#77**: Binary sensor translations were ignored for all eight diagnostic problem sensors (`temperature_stuck`, `humidity_stuck`, `pressure_stuck`, etc.) — the entity set a hardcoded English `_attr_name` and never set `_attr_translation_key`, so HA always displayed English regardless of system language. All problem sensors now use `_attr_translation_key` and respect every supported locale.
- **#75**: Lightning nearest distance showed "Entity not found" when using Blitzortung as the source — the auto-discovery ran once at coordinator `__init__` time, before Blitzortung had registered its entities. Discovery now retries on every update tick until both count and distance sources are found.
- **#74** (thanks @miczu71): All 15 periodic upload and fetch schedulers (Weather Underground, Weathercloud, PWSWeather, WOW, AWEKAS, OpenWeatherMap Stations, Windy, CWOP, MQTT, AQI, Solar forecast, Météo Vigilance, Vigicrues, Precipitation nowcast, Spatial neighbor QC) were silently failing on HA 2025+ — `async_track_time_interval` fires from a thread outside the event loop, making `hass.async_create_task()` raise `RuntimeError`. Replaced all 15 with `asyncio.sleep` loops running inside `hass.async_create_background_task`.

## [2.0.7] - 2026-06-11

### Fixed

- **#70**: "Unknown error occurred" when editing source sensors via Configure — the options flow called `_validate_numeric_sensor`, which only existed on the config-flow class, raising `AttributeError`. The sensor validator is now a shared module-level helper used by both flows.
- **#71**: "Entity is neither a valid entity ID nor a valid UUID" blocking the whole options dialog — the inline HA weather-entity field carried an empty-string default that fails the weather `EntitySelector`. It now uses a suggested value and is simply omitted when left blank.
- **#72** (thanks @miczu71): Weather Underground credentials could never be saved (and so no uploads were ever sent) because the validator checked the read API (`api.weather.com`), which needs a separate 32-character read key. It now validates the **station key (password)** against the same PWS upload endpoint the uploader actually uses. The Weather Underground field is relabelled "Station key (password)" to match `wunderground.com/member/devices`.

## [2.0.6] - 2026-06-11

### Added

- **#68**: `Home Assistant weather entity` forecast provider — use any existing `weather.*` entity already set up in Home Assistant as the forecast source. No external API calls or keys needed; select it in Configure → Forecast and pick a weather entity from the picker. Uses the `weather.get_forecasts` service (HA 2024.2+) with fallback to the `forecast` attribute on older installations.
- **#63**: Multi-room indoor temperature delta sensors — configure any number of indoor temperature sensors (one per room) in Configure → Indoor. A dedicated `sensor.ws_indoor_room_delta_<room>` diagnostic entity is created for each room, reporting the temperature difference from outdoor and the room's temperature as an attribute.

### Fixed

- **#62**: Blitzortung lightning auto-fallback — when no physical lightning sensor is manually mapped, the coordinator now auto-discovers Blitzortung integration entities at startup and uses them as a fallback. If Blitzortung is installed, no manual mapping is needed.
- Synced `strings.json` with `translations/en.json` (forecast provider description had diverged after the v2.0.5 update).

## [2.0.5] - 2026-06-10

### Fixed

- **#58**: Missing MDI icons on several sensors — all `WSSensorDescription` entries now include an explicit `icon` field.
- **#59**: Dew point and frost point were returning identical values at sub-zero temperatures — frost point now correctly applies Buck (1981) ice-phase saturation constants below 0 °C.
- **#60**: Decimal precision standardised to 2 places across all derived sensors.
- **#56**: Options flow UI simplified — condensed multi-step settings and improved back-navigation flow.

## [2.0.4] - 2026-06-10

### Added

- Dedicated `sensor.ws_forecast_provider` diagnostic entity showing the active forecast provider.
- Configure-flow source remapping for required and optional weather station source sensors.

### Fixed

- Forecast failure Repairs text now names the active forecast provider instead of always saying Open-Meteo.
- `sensor.ws_wu_upload_status` is only created when Weather Underground upload is enabled.
- Clarified the purpose of `switch.ws_enable_animations` and `switch.ws_enable_display_sensors` in entity attributes and documentation.

## [2.0.2] - 2026-06-09

### Fixed

- **French translation (fr.json):** overhauled and expanded by @Benjamin45590 (PR #51),
  with the following corrections applied before merge:
  - NWS/NOAA description was accidentally left in English — restored to French
  - Typo in `leaf_wetness` sensor name (`feuillag` → `feuillage`)
  - Key mismatch: `enable_thunderstorm_risk` → `enable_thunderstorm` in config
    flow `data_description` (aligns with the renamed field)
  - `ws_suppress_notifications` switch label was inverted — now reads
    "Bloquer les notifications HA" (suppress = block)
  - `windy_status` sensor name corrected to "Statut Windy.com" (consistent with
    other upload-status sensors)

## [2.0.1] - 2026-06-08

### Fixed

- Minor version and metadata housekeeping following the 2.0.0 release.

## [2.0.0] - 2026-06-04

The largest release to date — a comprehensive expansion aimed at making
Weather Station Core the most complete personal-weather-station integration
for Home Assistant. All new features are opt-in via feature toggles, so
existing setups are unaffected until you enable them.

### New derived sensors

- **Atmospheric:** cloud base (LCL), freezing level, air density, specific
  humidity, wind gust factor.
- **Human comfort:** WBGT (indoor + solar-corrected outdoor) and **UTCI**
  (Universal Thermal Climate Index, full Bröde 2012 polynomial) — neither
  previously available in any HA weather integration.
- **Fire danger:** McArthur **FFDI** (Australian standard) and Fosberg
  **FFWI** (US/global), alongside the existing Canadian FWI.
- **Agrometeorological:** Heating / Cooling / Growing Degree Days (HDD/CDD/GDD)
  with configurable base temperatures, leaf wetness, irrigation water deficit.
- **Solar/energy:** daily solar irradiation accumulation (Wh/m²), max
  theoretical clear-sky radiation, peak sun hours, net radiation (FAO-56).
- **Wind statistics:** dominant wind direction and direction variability
  (circular statistics), monthly wind run.
- **Rain accumulators:** this week / this month / this year, plus rolling
  24-hour max rain rate.

### Lightning detection (new opt-in group)

- Accepts cumulative strike count + nearest distance from WH57, AS3935,
  Blitzortung, or any compatible sensor.
- Sensors: strikes (1 h), distance, strike rate, clearance timer, and a
  proximity state with a configurable threshold (number entity).

### Indoor sensors (new opt-in group)

- Indoor temperature, humidity, and CO₂ inputs with indoor/outdoor deltas
  and a composite indoor comfort score.

### Data-quality expansion (diagnostics group)

- Stuck-sensor detection, σ-based temporal spike detection, spatial neighbour
  QC (vs Open-Meteo grid point), an overall 0–100 data-quality score, and
  eight per-sensor problem binary sensors.

### Network uploads — seven new targets

- Weathercloud, PWSWeather, WOW (UK Met Office), AWEKAS, CWOP (APRS),
  OpenWeatherMap Stations, and Windy.com — each independently configurable
  with its own status sensor.

### MQTT Discovery republishing

- Publishes 70+ derived sensors as MQTT Discovery payloads for Node-RED,
  external dashboards, or other HA instances. Uses the built-in MQTT
  integration; no extra dependency.

### Home Assistant platform features

- **Event entities** for rain onset/cessation, frost/thaw, and lightning
  strikes/proximity (HA 2023.8+).

### Translations

- Full translations added for **German, Dutch, Spanish, Italian, Portuguese,
  and Polish**, joining English and French — eight languages, all at full
  entity-name parity.

### Dashboards & automations

- Pre-built full Lovelace dashboard (6 views), a mobile-optimised single-column
  dashboard, gauge-card presets, and five automation blueprints (frost alert,
  storm alert, irrigation rain-skip, lightning safety, fire danger).

### Fixes

- Fixed module import order in `const.py` that could raise `NameError` on load.
- Replaced the deprecated `hass.helpers.aiohttp_client` accessor (removed in
  recent HA) with the modern `async_get_clientsession` throughout — fixes all
  network uploads/fetches on HA 2025+.

## [1.10.1] - 2026-06-01

### Improvements

- **Translated selector labels.** Units mode and forecast provider selectors in the config flow now use translation keys, so labels render in the user's language rather than hardcoded English.
- **French translation improvements (PR #43/#44).** Better step descriptions for Weather Underground, AQI, pollen, and solar forecast steps. Switch and number entity names cleaned up. River level and Vigilance Météo state attributes translated. Moon phase state labels added. Forecast provider and units mode options translated.

_All changes contributed by @Benjamin45590._

## [1.10.0] - 2026-05-30

### Bug Fixes

- **Fixed wrong sensor filtering in setup wizard (issue #41).** Atmospheric pressure and other sensors were appearing in incorrect source slots. The device-class filter on entity pickers has been removed — any numeric sensor now appears in any slot.

### Improvements

- **Localised state labels (issue #25).** AQI level, fog probability risk level, thunderstorm risk level, and moon phase now use translation keys so HA renders them in the user's language rather than hardcoded English strings.
- **Per-species pollen levels.** `grass_level`, `tree_level`, and `weed_level` keys added to the pollen sensor attributes alongside the existing overall level.
- **Streak sensor unit corrected.** Dry/heat/frost streak sensors no longer display a literal "d" unit label.
- **French translations.** State translations added for AQI, moon phase, fog, and thunderstorm risk. Hemisphere and climate region selector options also translated.

_All changes contributed by @Benjamin45590._

## [1.9.1] - 2026-05-29

### Bug Fixes

- **Battery voltage sensor accepted (issue #33).** Stations that report battery state as a voltage sensor (e.g. GW3000A reporting `device_class: voltage`) were rejected by the config flow validator. Voltage is now accepted alongside the standard `battery` device class for the battery source slot.

## [1.9.0] - 2026-05-28

### New Features

- **Vigicrues multi-station support (issue #27).** The config flow now includes a station picker that lists up to 20 hydrometric stations within 50 km (powered by Hub'Eau v2). Pin a specific gauge or keep the default auto-detect behaviour. Station name and river name are stored and shown as attributes on `sensor.ws_river_level`. The options flow also exposes the picker for post-install changes.

## [1.8.4] - 2026-05-27

### New Features

- **Suppress HA Repairs notifications (issue #20).** A new `switch.ws_suppress_notifications` entity (off by default, under Settings) lets you silence the three HA Repairs issues that ws_core can raise (missing source entities, stale sensors, forecast API failures). Turning the switch on immediately clears any open issues and prevents new ones from being created. Turning it back off restores normal behaviour on the next coordinator update cycle.

## [1.8.3] - 2026-05-27

### Bug Fixes

- **French translation improvements, part 2 (PR #18).** Applied the remaining terminology improvements contributed by Benjamin45590: river_level, rain_probability, rain_probability_combined, rain_display, rain_anomaly_30d, temperature_anomaly_30d, et0_daily, et0_hourly, solar_lux_factor, wind_quadrant, fire_risk_score attributes, ws_enable_vigicrues switch, and ws_pressure_trend_window number entity labels updated.

## [1.8.2] - 2026-05-27

### Bug Fixes

- **French translation improvements (PR #18).** Applied terminology improvements contributed by Benjamin45590: required-source labels now use proper meteorological terms (Anemometre, Girouette, Pluviometre); entity names for rain_rate, thw_index, thsw_index, pressure_change_window, chill_hours updated; several feature descriptions improved.

## [1.8.1] - 2026-05-27

### Improvements

- **Smarter entity picker for sensor mapping (issue #23).** The config flow now filters the entity picker to only show sensors with the correct `device_class` for each slot, making it much faster to find the right sensor on large installations.
  - Filtered slots: temperature, humidity, atmospheric pressure, rain total, illuminance, dew point, battery, solar radiation.
  - Wind fields (wind speed, wind gust, wind direction) are intentionally left unfiltered — many weather station integrations (Ecowitt, Froggit, etc.) pre-date `device_class` on wind sensors and would produce an empty picker.
  - UV index is also unfiltered — there is no standard HA `device_class` for UV index yet.
  - A new `wrong_sensor_type` validation error surfaces if an entity is manually entered whose `device_class` is explicitly set to something incompatible. Entities with no `device_class` are always accepted.

## [1.8.0] - 2026-05-26

### New Features

- **Vigicrues station picker.** When Vigicrues is enabled, a new config-flow step lists nearby hydrometric stations (via Hub'Eau v2) so you can pin a specific one instead of relying on auto-detect. The station name and river name are stored and shown as state attributes on `sensor.ws_river_level`. The options flow also exposes this picker so you can change the station post-install.
- **Fire danger from Meteo Vigilance.** A dedicated `sensor.ws_fire_danger_vigilance` entity mirrors the fire-hazard phenomenon from your local Vigilance colour (vert → rouge), independent of the composite `sensor.ws_vigilance_max_level`. State attributes include department, all active phenomena, and last-fetched timestamp.

## [1.7.1] - 2026-05-24

### Bug Fixes

- **Rolling-window stats and daily accumulators no longer reset on restart (issue #16).** The 24h temperature/gust/rain buffers and the `rain_today`, `wind_run`, and `chill_hours` accumulators were held in memory only, so they reset on every Home Assistant restart (and therefore every upgrade), and the brief value-restore was immediately overwritten by the reset value. This state is now persisted to storage and rehydrated on startup:
  - 24h windows (`temperature_high/low/avg_24h`, `wind_gust_max_24h`, `rain_last_1h/24h`) are saved and pruned to the trailing 24 hours on reload, so they continue instead of recomputing from scratch.
  - Daily accumulators (`rain_today`, `wind_run`, `chill_hours_today`) are restored only when their saved date is still the current day, so they continue the day rather than carrying a stale total into a new one. The seasonal chill total persists across days.
  - Saved on clean shutdown (covers normal restarts and upgrades) and on an hourly backstop (limits loss to one interval on a hard crash). New installs and missing/corrupt state start fresh, so the change is fully backward-compatible.

## [1.7.0] - 2026-05-22

### New Features

- **Precipitation nowcast** (opt-in, no API key). Adds short-term "is it about to rain" intelligence derived from Open-Meteo's 15-minute precipitation buckets. This is a dedicated fetch independent of your chosen forecast provider, so it works even if you use Met.no / NWS / OpenWeatherMap as your main provider. New entities (created when the **Precipitation Nowcast** feature is enabled):
  - `sensor.ws_minutes_until_rain` - minutes until rain is expected to start (unknown when no rain is in the window).
  - `sensor.ws_minutes_until_dry` - minutes until rain is expected to stop (when currently raining).
  - `sensor.ws_rain_next_60min` - total precipitation expected in the next hour (mm).
  - `sensor.ws_nowcast_intensity` - none / light / moderate / heavy, from the peak rate in the next hour.
  - `binary_sensor.ws_rain_expected_1h` - on when measurable rain is expected within 60 minutes (handy for automations).
  - Enable via the **Precipitation Nowcast** switch or Configure -> Features. Refreshes every 15 minutes. A conditional "Rain Nowcast" dashboard tile is included.

## [1.6.6] - 2026-05-22

### Bug Fixes

- **Dry streak (`sensor.ws_dry_streak`) no longer ignores rain and no longer over-counts (issue #15).** Two bugs were corrected:
  - The streak was evaluated right after midnight against the *current* day's rain total - which had just reset to 0 - so a completed rainy day was never seen and the streak kept climbing (e.g. 12 mm fell but the streak still rose to 25). Streaks are now evaluated for the **completed** calendar day, using that day's final rain total snapshotted at the midnight rollover. A day with ≥ 1 mm now correctly resets the streak to 0.
  - The "once per day" guard was held in memory and reset on every Home Assistant restart or integration reload, so the streak could increment multiple times in a single day. The guard is now persisted in the learning state (`streak_last_counted_date`), so each calendar day is counted exactly once regardless of restarts.
- Added unit tests covering rain-resets-streak, dry-day-increments-by-one, and restart-does-not-double-count.

## [1.6.5] - 2026-05-22

### Dashboard

- **Fixed Station Health and Data Quality badges showing the right text but the wrong (red) color.** The `station_health` and `data_quality` sensors emit lowercase raw states ("online", "ok", "degraded", "stale") which Home Assistant translates to "Online"/"OK" for display. The dashboard's `custom:button-card` JavaScript reads the *raw* state and was comparing against the capitalized display text (`=== 'Online'`, `=== 'OK'`), so the comparisons always failed and the color fell through to red - while CSS `text-transform:uppercase` still rendered "ONLINE"/"OK", making the text look correct. Comparisons are now case-insensitive on both the Advanced top-bar health tile and the main-page header, and the `stale` health state is now handled (orange). Same root cause as the earlier Zambretti underscore fix.

## [1.6.4] - 2026-05-22

### Dashboard

- **Fixed the Air Quality tile showing no category label.** The tile read the AQI sensor's *state* (the numeric value, e.g. 58) and displayed it as the "level", so the category word never appeared. It now reads the category from the sensor's `level` attribute (e.g. "Moderate"), falls back to computing the US EPA category from the AQI number if the attribute is missing, and renders it as a colored badge consistent with the other tiles.

## [1.6.3] - 2026-05-22

### Dashboard

- **Color-coded good/bad badges on the basic metric tiles.** The specialized tiles (AQI, UV, pollen, comfort indices, hazards) already showed a colored category label, but the plain measurement tiles displayed bare numbers. Added at-a-glance qualitative badges:
  - **Temperature Detail** - comfort band (Freezing -> Cold -> Cool -> Comfortable -> Warm -> Hot -> Very hot)
  - **Temperature Extended** - dew-point comfort band (Dry -> Pleasant -> Comfortable -> Sticky -> Humid -> Very humid -> Oppressive)
  - **Wind Detail** - strength band from Beaufort (Calm -> Light -> Fresh -> Strong -> Gale -> Storm)
  - **Pressure Detail** - pressure band (Low -> Slightly low -> Normal -> High)

> Dashboard is copy-paste (HACS does not deliver it). Re-paste `dashboards/weather_dashboard.yaml` via the Raw configuration editor to pick up the badges.

## [1.6.2] - 2026-05-22

### New Features

- **Three new opt-in feature toggles replace the old "disabled by default" mechanism.** Previously, a set of sensors were created in the entity registry in a *disabled* state, meaning they were inert and had to be manually enabled one by one - and nothing ever enabled them automatically. They are now gated by proper feature switches: off = the entity is never created (no clutter, no recorder cost); on = the entity is created and works immediately.
  - **Station Diagnostics** (`switch.ws_enable_diagnostics`) - gates Sensor Drift, Sensor Consistency, Sensor Quality Flags, Forecast Skill, Forecast Agreement, Solar Lux Factor, and 30-day Climatology.
  - **FWI Components** (`switch.ws_enable_fwi_components`) - gates the 5 Canadian FWI intermediate codes (FFMC, DMC, DC, ISI, BUI). Requires **Fire Risk** enabled to produce data; the composite FWI and Daily Severity Rating remain tied to Fire Risk.
  - **Advanced Sensors** (`switch.ws_enable_advanced_sensors`) - gates Zambretti Number (numeric form of the text forecast), hourly ET₀, and smoothed wind direction.
- All three default to **off** (opt-in), consistent with every other optional feature. Enable via Configure -> Features or the switches on the device page.

### Changes

- **Removed `_DISABLED_BY_DEFAULT`** from `sensor.py` entirely. Temperature Display, which was double-gated (behind the Display Sensors toggle *and* disabled-by-default), now works correctly as soon as Display Sensors is enabled.
- New constants in `const.py`: `CONF_ENABLE_DIAGNOSTICS`, `CONF_ENABLE_FWI_COMPONENTS`, `CONF_ENABLE_ADVANCED_SENSORS` and their `DEFAULT_*` counterparts.

> **Existing installs:** the affected sensors were already disabled in your registry, so nothing was working before. After upgrading, enable the relevant feature toggle (Configure -> Features) to create the sensors fresh. Old disabled registry entries can be safely deleted.

## [1.6.1] - 2026-05-22

### Bug Fixes

- **Primary sub-sensors no longer disabled by default.** The following sensors were incorrectly placed in `_DISABLED_BY_DEFAULT`, meaning they were created in a disabled state in the entity registry even when their parent feature was enabled. They are now enabled by default and work immediately when the parent feature switch is turned on:
  - **AQI:** PM2.5, PM10
  - **Pollen:** Pollen Grass, Pollen Tree, Pollen Weed
  - **Moon:** Moon Illumination
  - **Solar Forecast:** Solar Forecast Tomorrow, ET₀ Penman-Monteith (Daily)
  - **Fire Risk:** Fire Weather Index (FWI composite), FWI Daily Severity Rating
- The 5 FWI intermediate components (FFMC, DMC, DC, ISI, BUI) remain disabled by default as they are calculation inputs rather than outputs.
- All diagnostic sensors (Sensor Drift, Sensor Consistency, Sensor Quality Flags, Forecast Skill, Forecast Agreement, Solar Lux Factor, Climatology 30-day, Zambretti Number, ET₀ Hourly, Temperature Display, Wind Direction Smoothed) remain disabled by default.

> **Existing installs:** already-disabled entities in your registry will not be automatically re-enabled on upgrade. Go to Settings -> Devices & Services -> your weather station device, find the affected entities, and click Enable. New installs are unaffected.

## [1.6.0] - 2026-05-22

### New Features

- **Meteo Vigilance** (`sensor.ws_vigilance`) - Worst departmental alert colour from Meteo-France Vigilance (vert/jaune/orange/rouge). State attributes include a full breakdown by weather phenomenon (rain, wind, flood, snow, thunderstorm, fog, heat, cold, avalanche, waves). France only. No API key required. Opt-in via the **Meteo Vigilance** feature switch.
- **Vigicrues River Level** (`sensor.ws_river_level`) - Real-time water height (m) from the nearest gauging station to your configured location, via Hub'Eau v2 API. State attributes include station name, river name, station code, and observation timestamp. France only. No API key required. Opt-in via the **Vigicrues River Level** feature switch.
- **Feature: Meteo Vigilance** (`switch.ws_enable_vigilance_meteo`) - Enables Meteo Vigilance. Fetches every 30 minutes with a 45-second startup delay. Uses BAN reverse geocoding to detect your department automatically.
- **Feature: Vigicrues River Level** (`switch.ws_enable_vigicrues`) - Enables Vigicrues. Fetches every 15 minutes with a 60-second startup delay. Nearest station looked up once then cached.

### Changes

- Config flow and options flow updated with `enable_vigilance_meteo` and `enable_vigicrues` on the features step.
- New constants in `const.py`: `CONF_ENABLE_VIGILANCE_METEO`, `CONF_ENABLE_VIGICRUES`, `DEFAULT_ENABLE_VIGILANCE_METEO`, `DEFAULT_ENABLE_VIGICRUES`, `KEY_VIGILANCE_MAX_LEVEL`, `KEY_RIVER_LEVEL_M`.
- French and English translations added for both new sensors and feature switches.

## [1.5.1] - 2026-05-22

### Bug Fixes

- **Comfort indices now opt-in** - `DEFAULT_ENABLE_COMFORT_INDICES` corrected from `True` to `False`, consistent with every other optional feature group (fog, thunderstorm, air quality, pollen, moon, solar forecast, sea temp). For existing installs, the `CONF_ENABLE_COMFORT_INDICES` key was absent from stored options, so the sensor filter's `False` fallback meant the 13 sensors were never created regardless of the README claim. Enable via the **Comfort Indices** switch on the device page, or via Configure -> Features.
- **Removed dead `entity_registry_enabled_default=False` lines** from all 13 comfort sensor descriptors. The field is not read by `WSSensorEntity.__init__` (only `_DISABLED_BY_DEFAULT` is checked), so these lines had no effect. Removed to eliminate confusion.

## [1.5.0] - 2026-05-21

### New Features

- **NWS Heat Index** (`sensor.ws_heat_index_c`) - Rothfusz regression, valid when T >= 27 C and RH >= 40 %. Returns `None` outside that envelope. Disabled by default; enable via the Comfort Indices feature switch.
- **WMO Wind Chill** (`sensor.ws_wind_chill_c`) - 2001 joint WMO/NWS formula, valid when T <= 10 C and wind > 1.34 m/s. Returns `None` otherwise.
- **Canadian Humidex** (`sensor.ws_humidex`) - Environment Canada formula using dew point. Returns `None` when humidex does not exceed ambient temperature.
- **Vapour Pressure Deficit** (`sensor.ws_vpd_kpa`) - Saturation minus actual vapour pressure in kPa. Essential for greenhouse control and irrigation scheduling.
- **Absolute Humidity** (`sensor.ws_absolute_humidity_gm3`) - Mass of water vapour per m³ of air (g/m³).
- **Delta-T** (`sensor.ws_delta_t_c`) - Dry-bulb minus wet-bulb temperature; the standard spray-application suitability index. State attribute `spray_suitability` classifies as `unsuitable_too_low` (< 2 C), `ideal` (2-8 C), or `unsuitable_too_high` (> 8 C).
- **Davis THW Index** (`sensor.ws_thw_index_c`) - Heat index with wind-cooling adjustment (Davis Instruments formula).
- **Davis THSW Index** (`sensor.ws_thsw_index_c`) - THW plus solar radiation heating effect; requires the optional solar radiation sensor.
- **Wind Run** (`sensor.ws_wind_run_km`) - Daily accumulated wind travel in km; resets at local midnight.
- **Chill Hours Today** (`sensor.ws_chill_hours_today`) - Hours spent at or below the configured base temperature today (default 7.2 C).
- **Chill Hours Season** (`sensor.ws_chill_hours_season`) - Season-to-date chill hour accumulation; season resets on the configured month/day (default July 1 for Northern Hemisphere).
- **Clearness Index Kt** (`sensor.ws_clearness_index_kt`) - Ratio of observed to theoretical clear-sky solar radiation; requires the optional solar radiation sensor. Returns `None` when sun elevation < 5 deg.
- **Cloud Cover %** (`sensor.ws_cloud_cover_pct`) - Approximate cloud cover percentage derived from the clearness index.
- **Feature: Comfort Indices** - New feature switch that gates all 13 sensors above. Default: **off** (opt-in). Enable via the Comfort Indices switch on the device page, or via Configure -> Features.

### Changes

- **Config flow** updated with `enable_comfort_indices` option on the features step.
- New constants in `const.py`: `CONF_ENABLE_COMFORT_INDICES`, `CONF_CHILL_HOUR_BASE_C`, `CONF_CHILL_SEASON_RESET_MONTH`, `CONF_CHILL_SEASON_RESET_DAY` and their `DEFAULT_*` counterparts; 13 new `KEY_*` data constants.
- French translations added for all 13 new sensors and the new feature switch.

## [1.4.2] - 2026-05-21

### Bug Fixes

- **Weather Underground `softwaretype` was stale** - hardcoded to `"ws_core_0.6.0"` since the initial release. Now reads the version dynamically from `manifest.json` at startup, so WU upload reports the correct software version automatically on every release.

### Cleanup

- **Extracted forecast agreement thresholds to constants** - `FORECAST_AGREEMENT_ALIGNED_PP = 20` and `FORECAST_AGREEMENT_CONFLICT_PP = 40` defined in `const.py`; the `_compute_forecast_agreement` logic now references these instead of bare integers.
- **Extracted drift detection thresholds to constants** - `DRIFT_SLOPE_TEMP_C_H`, `DRIFT_SLOPE_HUMIDITY_PCT_H`, `DRIFT_SLOPE_PRESSURE_HPA_H`, `DRIFT_R_SQ_THRESH`, `DRIFT_STUCK_BUCKET_SAMPLES`, `DRIFT_STUCK_BUCKET_MIN_RATE`, `DRIFT_STUCK_RATE_RANGE_MAX` added to `const.py`; `_compute_drift_detection` uses them throughout.
- **Alert threshold lookups now use `CONF_*` / `DEFAULT_*` constants** - three `.entry_options.get("thresh_...", <hardcoded>)` calls replaced with their proper `const.py` symbols (`CONF_THRESH_WIND_GUST_MS`, `CONF_THRESH_RAIN_RATE_MMPH`, `CONF_THRESH_FREEZE_C` and their `DEFAULT_*` counterparts).
- **Coordinator header version updated** - docstring still referenced `v0.3.0`.

## [1.4.1] - 2026-05-21

### Bug Fixes

- **Patch release to fix v1.4.0 release artifact** - the v1.4.0 GitHub release zip was published before CI fixes were committed, causing `translations/en.json` to contain a trailing comma that prevented the integration from loading. No code changes beyond the version bump; the fix was already on `main`.

## [1.4.0] - 2026-05-21

### New Features

- **`apply_calibration` service action** - write sensor calibration offsets directly from an automation or the Developer Tools UI without opening the config flow. Supports `cal_temp_c`, `cal_humidity`, `cal_pressure_hpa`, `cal_wind_ms`; reloads the entry immediately. Documented in `services.yaml` with full field selectors.
- **`temperature_anomaly_30d` and `rain_anomaly_30d` now unit-aware** - added `device_class=TEMPERATURE` and `device_class=PRECIPITATION` respectively so HA auto-converts values to °F / inches for imperial users, just like every other sensor.

### Bug Fixes

- **`wu_status` now translatable** - replaced dynamic strings like `"OK 14:32"` and `"Error HTTP 403: ..."` with enum state keys (`disabled`, `ok`, `error_http`, `error_network`, `error`). Last successful upload timestamp moved to the `last_upload` state attribute. State translations added in English and French.

### Cleanup

- **Removed dead `laundry_reminder.yaml` blueprint** - `sensor.ws_laundry_drying_score` was removed in v0.3.0; this blueprint has been broken for years. `blueprints/README.md` updated accordingly.
- **Removed dead config constants** - `CONF_ENABLE_LAUNDRY`, `CONF_ENABLE_STARGAZING`, `CONF_ENABLE_RUNNING`, `CONF_ENABLE_METAR`, `CONF_METAR_*`, `CONF_ENABLE_CWOP`, `CONF_CWOP_*`, `CONF_ENABLE_EXPORT`, `CONF_EXPORT_*`, `CONF_ENABLE_DEGREE_DAYS`, `CONF_DEGREE_DAY_BASE_C`, `CONF_ENABLE_ACTIVITY_SCORES`, `CONF_ENABLE_EXTENDED_SENSORS` and their corresponding defaults removed from `const.py`. All are already listed in `DEPRECATED_CONF_KEYS_V030` for migration.
- **Removed dead `rain_penalty` config fields** - `rain_penalty_light_mmph` and `rain_penalty_heavy_mmph` were config flow fields for the removed laundry/activity score feature. Removed from `config_flow.py`, `strings.json`, `en.json`, `fr.json`, and `number.py` comment.
- **Removed empty tracked files** - `git` and `ruff` (zero-byte files accidentally committed) removed from the repo.
- **Added `.ruff_cache/` to `.gitignore`** - the ruff cache directory was not gitignored.
- **Dashboard version headers updated** - `weather_dashboard.yaml` and `weather_dashboard_vanilla.yaml` were still labelled `v1.0.0`.
- **Entity map regenerated** - `docs/entity_map.html` was showing `WS Core 1.1.0`; regenerated at v1.4.0 (84 sensors, 11 switches).

## [1.3.2] - 2026-05-19

### Bug Fixes

- **Rain display state now translatable** - `sensor.ws_rain_display` was returning dynamic strings like `"Heavy (3.5 mm/h)"` which can't be used as translation keys. Fixed to return snake_case intensity keys (`dry`, `drizzle`, `light`, `moderate`, `heavy`) with the numeric rate already available in the `rain_rate` attribute. State translations added to all three translation files (closes #8). Reported by @Benjamin45590.

### Improvements

- **French translation polish** - 12 wording improvements contributed by @Benjamin45590: clearer descriptions for the location step, forecast step, and features options; improved Zambretti state labels (`"averses en début de journée"`, `"instable, éclaircies à venir"`, etc.); `"Pluie du jour"` instead of `"Pluie aujourd'hui"`; fog and thunderstorm risk labels shortened; pollen `"none"` changed from `"Nul"` to `"Aucun"`. PR #11.

## [1.3.1] - 2026-05-18

### Improvements

- **Sensor state translations** - all string-state sensors now have translatable values. 11 sensors covered: current condition (29 weather states), Zambretti forecast (25 phrases), pressure trend, alert state, station health, humidity level, UV level, pollen level, forecast agreement, sensor drift, sensor consistency. French translations included throughout.

## [1.3.0] - 2026-05-18

### New Features

- **Météo France forecast provider** - adds Météo France via the Météo Concept API as a 6th provider option. Free tier available, API key required (get one at api.meteo-concept.com). Full daily (7-day) and hourly (24-hour) support with correct WMO weathercode mapping. Contributed by @Benjamin45590.

## [1.2.3] - 2026-05-18

### Bug Fixes

- **Switch, number, select, and binary sensor names now translatable** - all non-sensor entity types (feature toggles, config numbers, graph range select, package OK binary sensor) were still using hardcoded English names. Wired up `has_entity_name = True` and `translation_key` on all four entity classes so names render in the user's language. French translations included (closes #8).

## [1.2.2] - 2026-05-18

### Improvements

- **French translation polish** - 16 copy improvements from native speaker @Benjamin45590: correct term for illuminance (`Éclairement`), missing grammatical articles added, more natural phrasing throughout (`Il pleut`, `Paquet OK`, `Température de surface de la mer`, etc.).

## [1.2.1] - 2026-05-18

### Bug Fixes

- **Entity attribute labels now translatable** - removed hardcoded English metadata strings (`method`, `reference`, `disclaimer`, etc.) from entity attributes; these were developer-documentation noise that couldn't be localised. All remaining attribute keys (`wind_contribution_ms`, `z_number`, `danger_level`, etc.) now have `state_attributes` translations in `strings.json`, `en.json`, and `fr.json`, so the labels render in the user's language in the HA UI (closes #6, thanks @Benjamin45590).
- **README updated** - added Forecast Provider section, corrected sensor count, added missing sensors (`ws_rain_today`, `ws_no2`, `ws_ozone`, `ws_forecast_agreement`), and documented the provider contribution path.

## [1.2.0] - 2026-05-18

### New Features

- **Pluggable forecast provider** - `sensor.ws_forecast_daily` and all NWP-derived sensors now use a swappable provider. Select in the config/options flow. Ships with two built-in providers: **Open-Meteo** (default, free, no API key) and **Met.no** (Norwegian Meteorological Institute, free, no API key, strong European coverage). Adding new providers requires only a new Python file + one-line registry entry.
- **Nowcast correction (0-3 h) - now actually implemented** - local station readings blend into the first three hourly forecast slots with tapering weights (70 % local at h+0, 40 % at h+1, 10 % at h+2, pure NWP from h+3). Blended fields: temperature, humidity, wind speed, dew point.
- **NO₂ and Ozone sensors** - `sensor.ws_no2` and `sensor.ws_ozone` expose the nitrogen dioxide and ozone values already fetched by the AQI module as standalone sensors (µg/m³, disabled by the Air Quality toggle, diagnostic category).
- **Rain Today sensor** - `sensor.ws_rain_today` exposes today's accumulated rainfall (resets at local midnight), separate from the 24 h rolling window.

## [1.1.1] - 2026-05-18

### Bug Fixes

- **All 82 sensor names now translatable** - sensors now use HA's `translation_key` + `has_entity_name` mechanism. Display names update automatically when HA language is changed (e.g. French users see "Température" instead of "WS Temperature"). Entity IDs are unchanged. French translations included out of the box (closes #4, thanks @Benjamin45590).

## [1.1.0] - 2026-05-18

### New Features

- **Full Canadian FWI system** - complete Van Wagner (1987) implementation: FFMC, DMC, DC daily moisture codes with persistent carry-over across HA restarts, ISI, BUI, FWI, DSR. Replaces the previous simplified heuristic. `sensor.ws_fire_risk_score` maps real FWI to a 1-10 danger scale; seven sub-index sensors available (disabled by default).
- **Nowcast correction (0-3h)** - local station readings (temperature, humidity, wind, dew point, rain rate, condition) blend into the first three hourly forecast slots using tapering weights (70 % local at hour 0, pure NWP by hour 3).
- **Adaptive rain probability** - `sensor.ws_rain_probability_combined` uses rolling 90-day Brier-score weights that learn which source (local sensors vs Open-Meteo) has been more accurate; falls back to fixed day/night weights until enough data accumulates.
- **Forecast agreement sensor** - `sensor.ws_forecast_agreement` compares Zambretti Z-number implied rain likelihood to Open-Meteo `precip_prob`; states: `aligned` (< 20 pp delta), `diverging` (20-40 pp), `conflict` (> 40 pp).
- **French translation** - complete `fr.json` covering config flow, options flow, entity names, and issues (thanks @Benjamin45590).

### Bug Fixes

- **Configure button 500 error on HA 2024.3+** - `async_get_options_flow` updated to `@classmethod` + `@callback`; framework now injects `self.config_entry` automatically (thanks @miczu71, PR #2).
- **AQI level attribute always `None`** - `KEY_AQI_LEVEL` was never written to the coordinator data dict; now populated from cached AQI data.
- **Moon phase attribute always `None`** - moon phase was stored under private key `_moon_phase` but sensor read `KEY_MOON_PHASE`; keys aligned.
- **Staleness timeout selector rejected default** - selector max was 3 600 s but default is 7 200 s; raised to 86 400 s (24 h).
- **`enable_fog` shown as raw key in config flow** - translation key was `enable_fog_probability`; aligned to `enable_fog` to match the const.
- **10 additional string/key audit fixes** - orphaned `enable_zambretti` translation, missing `ws_enable_fog` and `ws_enable_thunderstorm_risk` switch entries, missing `features_opt` data descriptions, pollen incorrectly attributed to Tomorrow.io.

## [1.0.0] - 2026-05-14

Initial public release.

### Features

- **Zambretti barometric forecaster** - authentic Negretti & Zambra lookup table (Z-numbers 1-26) with climate-region-aware wind corrections and seasonal adjustment. Accuracy 65-75% for 6-12h forecasts in maritime/Mediterranean climates.
- **36-condition weather classifier** - real-time condition derived from illuminance, rain rate, wind gust, and temperature, with severity levels and MDI icon mapping.
- **Wet-bulb temperature** (Stull 2011, ±0.3 °C), **frost point** (Buck 1981 ice constants), **apparent temperature** (Australian BOM/Steadman).
- **Kalman-filtered rain rate** - eliminates tipping-bucket spike-and-drop artefacts. Configurable smoothing coefficient.
- **Pressure trend** - least-squares regression over configurable window (default 3h), classified per WMO Table 4680.
- **Fog probability** - dew-point depression model with wind-speed and nocturnal corrections.
- **Thunderstorm risk index** - surface-based heuristic (T-Td gap, pressure fall rate, wind acceleration, illuminance drop).
- **Full Canadian FWI system** - complete Van Wagner (1987) implementation: FFMC, DMC, DC (daily moisture codes with persistent carry-over), ISI, BUI, FWI, DSR. `sensor.ws_fire_risk_score` now maps real FWI to a 1-10 danger scale. Seven FWI sub-index sensors available (disabled by default).
- **Streak counters** - consecutive dry, heat, and frost days, reset at local midnight.
- **24h rolling statistics** - temperature high/low, wind gust maximum.
- **Rain accumulation** - 1h and 24h rolling windows, plus today's total.
- **ET₀ reference evapotranspiration** - Hargreaves-Samani 1985 by default; upgrades to FAO-56 Penman-Monteith automatically when a solar radiation sensor (W/m²) is mapped.
- **7-day daily forecast** - Open-Meteo (free, no API key).
- **Air Quality Index** - PM2.5-based US EPA AQI via Open-Meteo (free, no API key).
- **Pollen levels** - grass, tree, weed via Tomorrow.io (free API key required).
- **Moon phase & illumination** - calculated from Meeus 1998 astronomical algorithms, no external API.
- **Solar PV forecast** - today + tomorrow kWh via forecast.solar (free, no API key). Configurable peak kWp, azimuth, tilt.
- **Sea surface temperature** - Open-Meteo Marine API (free, no API key). Optional lat/lon override.
- **Weather Underground upload** - credentials validated at setup; configurable interval.
- **30-day rolling climatology** - local temperature and rain anomalies built from station history. Meaningful after ~14 days.
- **Sensor drift detection** - 72h linear regression flags monotonic drift (R² ≥ 0.85) in temperature, humidity, pressure, and rain rate.
- **Cross-sensor consistency** - six physical-impossibility checks (dew point > temp, gust < wind speed, UV/lux mismatch, etc.).
- **Self-adapting solar lux factor** - updates lux→W/m² conversion on clear days near solar noon, improving ET₀ accuracy over time.
- **Nowcast correction (0-3h)** - local station readings (temperature, humidity, wind, dew point, rain rate, condition) blend into the first three hourly forecast slots using tapering weights (70% local at hour 0, pure NWP by hour 3).
- **Adaptive rain probability** - `sensor.ws_rain_probability_combined` uses rolling 90-day Brier-score weights that learn which source (local sensors vs Open-Meteo) has been more accurate; falls back to fixed day/night weights until enough data accumulates.
- **Forecast agreement sensor** - `sensor.ws_forecast_agreement` compares Zambretti Z-number implied rain likelihood to Open-Meteo `precip_prob`; states: `aligned` (< 20 pp delta), `diverging` (20-40 pp), `conflict` (> 40 pp).

### Integration

- Guided config flow (8 steps + optional feature sub-steps). All settings reconfigurable post-install via Configure button.
- Config entities on device page: 10 `number` entities for thresholds, calibration offsets, and algorithm parameters; 10 `switch` entities for feature toggles. Changes trigger coordinator reload automatically.
- Standard HA `weather` entity with daily forecast.
- Diagnostics export (location data redacted).
- HACS-compatible.
- CI: ruff lint, hassfest, HACS validation, unit tests, version consistency check, no-bytecode check, dashboard entity validator.
