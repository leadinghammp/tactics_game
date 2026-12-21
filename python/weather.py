"""
weather.py - Per-chapter weather conditions that modify combat.

combat.py's build_forecast()/resolve_combat() have accepted a
`weather_effect: dict | None` parameter (with "hit_modifier"/
"avoid_modifier" keys) since early in this project, and save_state.py has
had a `weather_state` persistence slot the whole time too -- but no module
anywhere ever defined what a weather condition actually *is*, and nothing
in tactics_mode.py or enemy_ai.py ever passed one in. Every battle has
always silently run with `weather_effect=None`. This module is the
missing piece: real weather types, a deterministic per-chapter table, and
the dict shape combat.py already expects.
"""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum


class WeatherType(Enum):
    CLEAR = "clear"
    RAIN = "rain"
    FOG = "fog"
    SNOW = "snow"
    SANDSTORM = "sandstorm"


@dataclass(frozen=True)
class Weather:
    weather_type: WeatherType
    display_name: str
    description: str
    hit_modifier: int      # added to attacker's hit chance
    avoid_modifier: int    # added to defender's avoid chance

    def as_combat_dict(self) -> dict:
        """The exact shape combat.py's build_forecast()/resolve_combat()
        already read: {"hit_modifier": int, "avoid_modifier": int}."""
        return {"hit_modifier": self.hit_modifier, "avoid_modifier": self.avoid_modifier}


WEATHER: dict[WeatherType, Weather] = {
    WeatherType.CLEAR: Weather(
        WeatherType.CLEAR, "Clear",
        "No effect on the battle.",
        hit_modifier=0, avoid_modifier=0,
    ),
    WeatherType.RAIN: Weather(
        WeatherType.RAIN, "Rain",
        "Slick footing makes everyone harder to hit.",
        hit_modifier=-10, avoid_modifier=10,
    ),
    WeatherType.FOG: Weather(
        WeatherType.FOG, "Fog",
        "Poor visibility sharply reduces accuracy for both sides.",
        hit_modifier=-20, avoid_modifier=0,
    ),
    WeatherType.SNOW: Weather(
        WeatherType.SNOW, "Snow",
        "Heavy snow slows reactions; harder to hit, harder to dodge.",
        hit_modifier=-5, avoid_modifier=-5,
    ),
    WeatherType.SANDSTORM: Weather(
        WeatherType.SANDSTORM, "Sandstorm",
        "Blowing sand stings the eyes, and accuracy suffers badly.",
        hit_modifier=-15, avoid_modifier=5,
    ),
}

# Deterministic per-chapter weather, matching the same "fixed table, not
# random" approach level_scaling.py already uses for enemy scaling -- so a
# playthrough is reproducible and this is testable without a fixed seed.
# Chosen to match each chapter's established setting where maps.py/
# world_lore.py describe one (e.g. late-chapter fog for the encroaching
# Dark Empire), plain CLEAR elsewhere rather than guessing.
CHAPTER_WEATHER: dict[int, WeatherType] = {
    1: WeatherType.CLEAR,
    2: WeatherType.RAIN,
    3: WeatherType.CLEAR,
    4: WeatherType.SNOW,
    5: WeatherType.FOG,
}


def get_chapter_weather(chapter_id: int) -> Weather:
    """The Weather for a given chapter. Falls back to CLEAR for any
    chapter not in the table (e.g. skirmish/future chapters) rather than
    raising, since an unrecognized chapter shouldn't crash a battle over a
    cosmetic/tactical layer."""
    weather_type = CHAPTER_WEATHER.get(chapter_id, WeatherType.CLEAR)
    return WEATHER[weather_type]
