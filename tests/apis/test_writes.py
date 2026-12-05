"""Write bodies & responses, as described by https://developers.hevy.com/docs."""

import json
from unittest.mock import Mock, patch

import pytest

from hevy_api.client import HevyClient
from hevy_api.models import Routine, Workout

SET = {"index": 0, "type": "warmup", "weight_kg": 60, "reps": 10, "rpe": 8}
EXERCISE = {
    "index": 0,
    "title": "Bench Press",
    "exercise_template_id": "05293BCA",
    "superset_id": 1,
    "rest_seconds": 90,
    "sets": [SET],
}
DATES = {"created_at": "2026-01-01T10:00:00Z", "updated_at": "2026-01-01T10:00:00Z"}
WORKOUT = {
    "id": "w1",
    "title": "Push",
    "description": None,
    "start_time": "2026-01-01T09:00:00Z",
    "end_time": "2026-01-01T10:00:00Z",
    "exercises": [EXERCISE],
    **DATES,
}
ROUTINE = {"id": "r1", "title": "Push", "exercises": [EXERCISE], **DATES}


@pytest.fixture
def client():
    return HevyClient(api_key="key")


def reply(data, status=200):
    return Mock(json=lambda: data, status_code=status, headers={})


def test_workout_body():
    body = json.loads(json.dumps(Workout(**WORKOUT).to_request()))["workout"]
    assert set(body) == {"title", "description", "start_time", "end_time", "exercises"}
    assert body["start_time"] == "2026-01-01T09:00:00Z"
    exercise = body["exercises"][0]
    assert set(exercise) == {"exercise_template_id", "superset_id", "notes", "sets"}
    assert exercise["sets"][0]["rpe"] == 8
    assert "index" not in exercise["sets"][0]


def test_workout_privacy_is_only_sent_when_set():
    workout = Workout(**WORKOUT, is_private=True)
    assert workout.to_request()["workout"]["is_private"] is True


def test_routine_body():
    body = json.loads(json.dumps(Routine(**ROUTINE).to_request()))["routine"]
    assert set(body) == {"title", "folder_id", "exercises"}
    assert body["exercises"][0]["rest_seconds"] == 90
    assert "rpe" not in body["exercises"][0]["sets"][0]
    assert "rep_range" in body["exercises"][0]["sets"][0]


def test_workout_without_description_has_a_summary():
    summary = Workout(**WORKOUT).summary
    assert "description" not in summary
    assert summary["exercises"][0]["sets"][0]["type"] == "warmup"


@pytest.mark.parametrize("data", [WORKOUT, {"workout": [WORKOUT]}])
@patch("requests.Session.request")
def test_created_workout_is_parsed(request, client, data):
    request.return_value = reply(data, 201)
    workout = client.create_workout(Workout(**WORKOUT)).workout
    assert workout is not None and workout.id == "w1"


@patch("requests.Session.request")
def test_writes_clear_the_cache(request, client):
    request.return_value = reply({"workout_count": 1})
    client.get_workout_count()
    client.get_workout_count()
    assert request.call_count == 1

    request.return_value = reply(WORKOUT)
    client.update_workout("w1", Workout(**WORKOUT))

    request.return_value = reply({"workout_count": 2})
    count = client.get_workout_count().workout_count
    assert count is not None and count.workout_count == 2


@patch("requests.Session.request")
def test_failed_listing_has_page_attributes(request, client):
    request.return_value = reply({"error": "nope"}, 500)
    response = client.get_workouts()
    assert (response.page, response.page_count, response.workouts) == (0, 0, [])
