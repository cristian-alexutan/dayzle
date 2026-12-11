"""Write operations and business rules for the GeoGuesser game app."""

import logging
import random
import uuid
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from datetime import date

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.common.time import today_in_romania
from apps.puzzles.exceptions import NoPuzzleError
from apps.puzzles.models import DailyPuzzle, Game
from apps.puzzles.selectors import get_playable_puzzle
from apps.results.exceptions import AlreadyPlayedError
from apps.results.models import GameResult, PracticeGame
from apps.results.selectors import get_current_practice, get_result
from apps.results.services import (
    complete,
    complete_practice,
    give_up_practice,
    lock_practice_in_progress,
    save_practice_progress,
    save_progress,
    start_or_resume,
    start_practice,
)
from apps.results.services import give_up as give_up_result
from apps.results.services import open_practice as open_current_practice

from . import rules, streetview
from .exceptions import (
    AlreadyAnsweredError,
    InvalidGuessError,
    NothingToHintError,
    RegionLockedError,
    StreetViewError,
    TemporaryStreetViewError,
)
from .models import GeoPuzzle, GeoPuzzleLocation, Location, Region
from .selectors import (
    active_location_count,
    active_regions,
    get_active_region,
    get_geo_puzzle,
    has_players,
    locations_in_order,
    ordered_locations,
    pick_locations,
    upcoming_location_ids,
)

logger = logging.getLogger(__name__)

# How far from a random point generate_locations looks for a panorama.
SEARCH_RADIUS_M = 100
# Random points tried per location wanted before generate_locations gives up.
ATTEMPTS_PER_LOCATION = 20
# generate_locations and recheck_locations stop after this many temporary Google errors in a row.
MAX_TEMPORARY_ERRORS_IN_A_ROW = 5
# seed_dev fills a region's bank up to a week's worth of games (with room for the spacing
# rule) when it has fewer than two games' worth.
SEED_BANK_SIZE = 7 * rules.ROUNDS * 2
SEED_BANK_MINIMUM = 2 * rules.ROUNDS


@dataclass(frozen=True)
class GeoGame:
    """A player's daily game: their result, the region's game and its locations by round."""

    result: GameResult
    puzzle: GeoPuzzle
    locations: list[Location]

    @property
    def region(self) -> Region:
        return self.puzzle.region

    @property
    def score_scale_m(self) -> int:
        return self.puzzle.score_scale_m


@dataclass(frozen=True)
class GeoPractice:
    """A subscriber's practice game: the practice, its region and its locations by round."""

    result: PracticeGame
    region: Region
    score_scale_m: int
    locations: list[Location]


Board = GeoGame | GeoPractice


# Daily games


def _create_puzzle(daily_puzzle: DailyPuzzle, region: Region, rng: random.Random) -> GeoPuzzle:
    locations = pick_locations(region, rng)
    if len(locations) < rules.ROUNDS:
        logger.warning(
            "Geo region %s has too few usable locations for a game: run generate_locations, or "
            "check_panoramas --all if the bank hasn't been rechecked in 30 days.",
            region.key,
        )
        raise NoPuzzleError()
    with transaction.atomic():
        puzzle = GeoPuzzle.objects.create(
            daily_puzzle=daily_puzzle, region=region, score_scale_m=region.score_scale_m
        )
        GeoPuzzleLocation.objects.bulk_create(
            GeoPuzzleLocation(puzzle=puzzle, location=location, position=position)
            for position, location in enumerate(locations, start=1)
        )
    return puzzle


def ensure_daily_game(
    daily_puzzle: DailyPuzzle, region: Region, rng: random.Random | None = None
) -> GeoPuzzle:
    """The region's game for this day, made from random locations if it doesn't exist yet.

    A game nobody has opened yet is made again if one of its panoramas was removed since (see
    ``_replace_if_unplayed``). Safe when several requests make it at once: one wins and the
    others load its game.
    """
    puzzle = get_geo_puzzle(daily_puzzle, region)
    if daily_puzzle.date < today_in_romania():
        # A past day (archive) only opens a game that was already made: it is never made now,
        # so it can't become a second game nobody played that day or use up locations.
        if puzzle is None or len(puzzle.entries.all()) != rules.ROUNDS:
            raise NoPuzzleError()
        return puzzle
    if puzzle is not None and any(not loc.is_active for loc in ordered_locations(puzzle)):
        puzzle = _replace_if_unplayed(puzzle, rng or random.Random())
    if puzzle is None:
        try:
            _create_puzzle(daily_puzzle, region, rng or random.Random())
        except IntegrityError:
            pass  # another request made it first
        puzzle = get_geo_puzzle(daily_puzzle, region)
    if puzzle is None or len(puzzle.entries.all()) != rules.ROUNDS:
        raise NoPuzzleError()
    return puzzle


def _replace_if_unplayed(puzzle: GeoPuzzle, rng: random.Random) -> GeoPuzzle | None:
    """Make a game with a removed panorama again, as long as nobody has opened that day.

    A game someone has started is kept, so their rounds don't change under them; it's logged so
    the broken round can be looked at. If no new game can be made, the old one is kept too.
    """
    daily_puzzle, region = puzzle.daily_puzzle, puzzle.region
    if has_players(daily_puzzle):
        logger.warning(
            "Geo game %s has a removed panorama but players have started it; kept as is.", puzzle
        )
        return puzzle
    try:
        with transaction.atomic():
            GeoPuzzle.objects.filter(pk=puzzle.pk).delete()
            _create_puzzle(daily_puzzle, region, rng)
    except IntegrityError:
        pass  # another request made the new game first
    except NoPuzzleError:
        return puzzle  # rolled back: the old game stays
    return get_geo_puzzle(daily_puzzle, region)


def get_playable_day(day: date) -> DailyPuzzle:
    """The Geo calendar entry for a playable day, made for today if it doesn't exist yet.

    Other days follow the shared rules (past days need a subscriber, future days are ``no_puzzle``).
    """
    if day == today_in_romania():
        DailyPuzzle.objects.get_or_create(game=Game.GEO, date=day)
    return get_playable_puzzle(Game.GEO, day)


# Playing


def open_game(guest_id: uuid.UUID, region_key: str | None, day: date) -> GeoGame:
    """Return the player's game for the day, starting it (and its clock) on first open.

    The first region a player opens is theirs for the day: opening another one raises
    ``RegionLockedError``.
    """
    region = get_active_region(region_key, daily=True)
    daily_puzzle = get_playable_day(day)
    existing = get_result(guest_id, daily_puzzle)
    if existing is not None and existing.details.get("region") not in (None, region.key):
        raise RegionLockedError(details={"region": existing.details["region"]})
    puzzle = ensure_daily_game(daily_puzzle, region)
    result = start_or_resume(guest_id, daily_puzzle)
    if result.details.get("region") is None and result.status == GameResult.Status.IN_PROGRESS:
        with transaction.atomic():
            locked = GameResult.objects.select_for_update().get(pk=result.pk)
            if locked.details.get("region") is None:
                locked = save_progress(locked, {"region": region.key, "guesses": []})
            result = locked
    played = result.details.get("region")
    if played != region.key:
        raise RegionLockedError(details={"region": played})
    return GeoGame(result, puzzle, ordered_locations(puzzle))


def _lock(game: Board) -> GameResult | PracticeGame:
    """Lock the result so two simultaneous requests can't both change the same round."""
    if isinstance(game.result, PracticeGame):
        return lock_practice_in_progress(game.result)
    result = GameResult.objects.select_for_update().get(pk=game.result.pk)
    if result.status == GameResult.Status.COMPLETED:
        raise AlreadyPlayedError()
    return result


def _save(result: GameResult | PracticeGame, details: dict) -> GameResult | PracticeGame:
    if isinstance(result, PracticeGame):
        return save_practice_progress(result, details)
    return save_progress(result, details)


def _complete(result: GameResult | PracticeGame, **outcome) -> GameResult | PracticeGame:
    if isinstance(result, PracticeGame):
        return complete_practice(result, **outcome)
    return complete(result, **outcome)


def guess(
    guest_id: uuid.UUID,
    region_key: str | None,
    day: date,
    round_number: int,
    lat: float,
    lng: float,
) -> GeoGame:
    """Score a guess for the current round and reveal that round's location.

    Rounds are guessed in order, once each. A guess outside the region is refused without
    using up the round. A round with a hint loses ``rules.HINT_PENALTY`` points. The fifth guess
    finishes the game with the sum of the round scores.
    """
    return _guess(open_game(guest_id, region_key, day), round_number, lat, lng)


def _guess(game: Board, round_number: int, lat: float, lng: float) -> Board:
    region = game.region
    point = rules.Point(lat, lng)
    with transaction.atomic():
        result = _lock(game)
        guesses = result.details.get("guesses", [])
        current = len(guesses) + 1
        if round_number < current:
            raise AlreadyAnsweredError()
        if round_number != current:
            raise InvalidGuessError(
                f"Round {current} is the one to guess.", details={"current_round": current}
            )
        if not region.bounds.contains(point):
            raise InvalidGuessError(
                f"The guess must be inside {region.name}.", details={"bounds": "outside"}
            )

        distance = rules.distance_m(point, game.locations[current - 1].point)
        hints = result.details.get("hints", [])
        hinted = any(hint["round"] == current for hint in hints)
        points = rules.round_score(distance, game.score_scale_m)
        guesses = [
            *guesses,
            {
                "round": current,
                "lat": lat,
                "lng": lng,
                "distance_m": round(distance),
                "score": rules.hinted_round_score(points, hinted),
                "hinted": hinted,
            },
        ]
        details = {"region": region.key, "guesses": guesses, "hints": hints}
        if len(guesses) == rules.ROUNDS:
            total = rules.total_score(given["score"] for given in guesses)
            result = _complete(result, solved=rules.is_solved(total), score=total, details=details)
        else:
            result = _save(result, details)
    return replace(game, result=result)


def give_up(guest_id: uuid.UUID, region_key: str | None, day: date) -> GeoGame:
    """End the game unsolved; the rounds not guessed yet score 0.

    The guessed rounds keep their points, and the game then reveals every round's location.
    """
    return _give_up(open_game(guest_id, region_key, day))


def _give_up(game: Board) -> Board:
    with transaction.atomic():
        result = _lock(game)
        total = rules.total_score(given["score"] for given in result.details.get("guesses", []))
        if isinstance(result, PracticeGame):
            result = give_up_practice(result, score=total)
        else:
            result = give_up_result(result, score=total)
    return replace(game, result=result)


def hint(guest_id: uuid.UUID, region_key: str | None, day: date) -> GeoGame:
    """Draw a circle that holds the current round's spot, sized to the region
    (``rules.hint_radius_m``).

    One hint per round (``NothingToHintError`` for a second one); the round's guess then scores
    ``rules.HINT_PENALTY`` points less. The circle is saved, so a refresh shows it again.
    """
    return _hint(open_game(guest_id, region_key, day))


def _hint(game: Board) -> Board:
    with transaction.atomic():
        result = _lock(game)
        current = len(result.details.get("guesses", [])) + 1
        hints = result.details.get("hints", [])
        if any(given["round"] == current for given in hints):
            raise NothingToHintError()
        spot = game.locations[current - 1].point
        bounds = game.region.bounds
        radius = rules.hint_radius_m(bounds)
        center = rules.hint_circle(spot, bounds, radius, random.Random())
        circle = {
            "round": current,
            "lat": center.lat,
            "lng": center.lng,
            "radius_m": radius,
        }
        result = _save(result, {**result.details, "hints": [*hints, circle]})
    return replace(game, result=result)


# Practice


def _practice_content(region: Region, rng: random.Random):
    """Makes a practice's content: random locations of the region, none from a daily game of
    today on, and none of the previous practice while the bank has enough others."""

    def make(previous: PracticeGame | None) -> dict:
        upcoming = upcoming_location_ids()
        seen = set(previous.content.get("locations", [])) if previous else set()
        for exclude in (upcoming | seen, upcoming):
            locations = pick_locations(region, rng, exclude=exclude, least_used_first=False)
            if len(locations) == rules.ROUNDS:
                return {
                    "region": region.key,
                    "score_scale_m": region.score_scale_m,
                    "locations": [location.pk for location in locations],
                }
        raise NoPuzzleError()

    return make


def _as_practice(practice: PracticeGame) -> GeoPractice:
    content = practice.content
    return GeoPractice(
        result=practice,
        region=Region.objects.get(key=content["region"]),
        score_scale_m=content["score_scale_m"],
        locations=locations_in_order(content["locations"]),
    )


def _still_playable(practice: PracticeGame) -> bool:
    """An admin may switch off the region a practice is in, or delete one of its locations; it
    can't be played then."""
    content = practice.content
    region_on = active_regions().filter(key=content["region"]).exists()
    return region_on and len(locations_in_order(content["locations"])) == len(content["locations"])


def new_practice(
    player_id: uuid.UUID, region_key: str | None = None, rng: random.Random | None = None
) -> GeoPractice:
    """Start a practice in the region with this key; without one, in the region of the
    player's last practice, or the default region for a first one."""
    if region_key is None:
        last = get_current_practice(player_id, Game.GEO)
        region_key = last.content["region"] if last else None
    region = get_active_region(region_key)
    content = _practice_content(region, rng or random.Random())
    return _as_practice(start_practice(player_id, Game.GEO, content))


def open_practice(player_id: uuid.UUID) -> GeoPractice:
    """The player's current practice, finished or not, or a new one in the default region."""

    def make(previous: PracticeGame | None) -> dict:
        return _practice_content(get_active_region(), random.Random())(previous)

    practice = open_current_practice(player_id, Game.GEO, make)
    if not _still_playable(practice):
        region_key = practice.content["region"]
        if not active_regions().filter(key=region_key).exists():
            region_key = get_active_region().key
        return new_practice(player_id, region_key)
    return _as_practice(practice)


def practice_guess(player_id: uuid.UUID, round_number: int, lat: float, lng: float) -> GeoPractice:
    return _guess(open_practice(player_id), round_number, lat, lng)


def practice_hint(player_id: uuid.UUID) -> GeoPractice:
    return _hint(open_practice(player_id))


def practice_give_up(player_id: uuid.UUID) -> GeoPractice:
    """End the practice unsolved, like ``give_up``: the guessed rounds keep their points."""
    return _give_up(open_practice(player_id))


# Location bank


@dataclass
class GenerationReport:
    added: int = 0
    attempts: int = 0
    # Tries lost to temporary Google errors (counted in ``attempts`` too).
    errors: int = 0


# Random points drawn per try, looking for one inside a region's outline. Romania fills about
# two thirds of its bounding box, so one or two are usually enough.
START_DRAWS = 100


def _random_start(region: Region, rng: random.Random) -> rules.Point:
    """A random point where the region can hold a location, so no Google request is spent on a
    neighbouring country. Without an outline, any point in the bounds."""
    point = region.bounds.random_point(rng)
    for _ in range(START_DRAWS):
        if region.can_hold(point):
            break
        point = region.bounds.random_point(rng)
    return point


def generate_locations(
    region: Region, count: int, rng: random.Random | None = None
) -> GenerationReport:
    """Add up to ``count`` random Google panoramas inside the region to its location bank.

    Each try picks a random point in the region (inside its outline, if it has one) and asks
    Google for the nearest outdoor panorama, kept only if the region can hold it. Stops after
    ``ATTEMPTS_PER_LOCATION`` tries per location wanted. A temporary Google error only costs
    that try; ``MAX_TEMPORARY_ERRORS_IN_A_ROW`` of them in a row raise
    ``TemporaryStreetViewError``, keeping the locations added so far.
    """
    rng = rng or random.Random()
    report = GenerationReport()
    known = set(Location.objects.values_list("panorama_id", flat=True))
    errors_in_a_row = 0
    while report.added < count and report.attempts < count * ATTEMPTS_PER_LOCATION:
        report.attempts += 1
        start = _random_start(region, rng)
        try:
            panorama = streetview.find_panorama(start.lat, start.lng, SEARCH_RADIUS_M)
        except TemporaryStreetViewError:
            report.errors += 1
            errors_in_a_row += 1
            if errors_in_a_row >= MAX_TEMPORARY_ERRORS_IN_A_ROW:
                raise
            continue
        errors_in_a_row = 0
        if panorama is None or panorama.pano_id in known:
            continue
        if not region.can_hold(rules.Point(panorama.lat, panorama.lng)):
            continue
        Location.objects.create(
            region=region,
            panorama_id=panorama.pano_id,
            latitude=panorama.lat,
            longitude=panorama.lng,
            last_checked_at=timezone.now(),
        )
        known.add(panorama.pano_id)
        report.added += 1
    return report


@dataclass
class RecheckReport:
    checked: int = 0
    # Deactivated: Google no longer has the panorama, or it now lies outside its region.
    removed: list[Location] = field(default_factory=list)
    outside: list[Location] = field(default_factory=list)
    # Not checked because of a temporary Google error; tried again on the next run.
    skipped: int = 0


def recheck_locations(locations: Iterable[Location]) -> RecheckReport:
    """Refresh the locations' coordinates from Google and deactivate the ones that can't be used.

    Google allows keeping panorama IDs, but coordinates only as a cache, so run this regularly
    (new games skip locations not checked for 30 days). A location is deactivated when Google
    removed its panorama or the panorama moved outside the region (or its outline).
    A temporary Google error skips that location, keeping its ``last_checked_at``;
    ``MAX_TEMPORARY_ERRORS_IN_A_ROW`` of them in a row stop the run.
    """
    report = RecheckReport()
    errors_in_a_row = 0
    for location in locations:
        try:
            panorama = streetview.get_panorama(location.panorama_id)
        except TemporaryStreetViewError:
            report.skipped += 1
            errors_in_a_row += 1
            if errors_in_a_row >= MAX_TEMPORARY_ERRORS_IN_A_ROW:
                raise
            continue
        errors_in_a_row = 0
        report.checked += 1
        location.last_checked_at = timezone.now()
        if panorama is None:
            location.is_active = False
            report.removed.append(location)
        else:
            location.latitude, location.longitude = panorama.lat, panorama.lng
            if not location.region.can_hold(location.point):
                location.is_active = False
                report.outside.append(location)
        location.save(update_fields=["latitude", "longitude", "is_active", "last_checked_at"])
    return report


def seed_puzzle(daily_puzzle: DailyPuzzle) -> None:
    """``seed_dev`` hook: make every daily region's game for a new day.

    Generates a week's worth of locations first for any active region whose bank is too small
    (practice-only regions too), which
    needs ``GOOGLE_MAPS_SERVER_KEY``. Without it, or when Google fails, a region whose bank is
    still too small is skipped with a warning; ``seed_dev`` seeds the day again on its next run.
    """
    for region in active_regions():
        size = active_location_count(region)
        if size < SEED_BANK_MINIMUM:
            if not streetview.is_configured():
                logger.warning(
                    "Geo: no location bank for %s and GOOGLE_MAPS_SERVER_KEY is not set; skipped.",
                    region.key,
                )
                continue
            try:
                generate_locations(region, SEED_BANK_SIZE - size)
            except StreetViewError as error:
                # Keep seed_dev going for the other games; the next run fills this day in.
                logger.warning("Geo: generating locations for %s failed: %s", region.key, error)
        if not region.has_daily_game:
            continue
        try:
            ensure_daily_game(daily_puzzle, region)
        except NoPuzzleError:
            continue
