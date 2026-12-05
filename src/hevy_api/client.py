import os
from typing import Optional, TypeVar

import requests
from cachetools import TTLCache
from dotenv import load_dotenv

from hevy_api.models.base import BaseRequest, BaseResponse
from hevy_api.models.model import Routine, Workout
from hevy_api.models.request import (
    GetExerciseTemplate,
    GetExerciseTemplates,
    GetRoutineRequest,
    GetRoutinesRequest,
    GetWorkoutRequest,
    GetWorkoutsCountRequest,
    GetWorkoutsRequest,
    PostRoutineRequest,
    PostWorkoutRequest,
    PutRoutineRequest,
    PutWorkoutRequest,
)
from hevy_api.models.response import (
    ExerciseTemplateResponse,
    ExerciseTemplatesResponse,
    RoutineResponse,
    RoutinesResponse,
    WorkoutCountResponse,
    WorkoutResponse,
    WorkoutsResponse,
)

REQUEST_TIMEOUT_SECONDS = 30

ResponseT = TypeVar("ResponseT", bound=BaseResponse)


class HTTPClient:
    def __init__(
        self,
        base_url: str,
        api_key: str,
    ):
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()

        # Set default headers from config
        headers = {
            "User-Agent": "HevyClient/1.0",
            "Accept": "application/json",
            "Content-Type": "application/json",
            "api-key": api_key,
        }

        self.session.headers.update(headers)

    def execute(self, request: BaseRequest) -> BaseResponse:
        url = f"{self.base_url}{request.get_endpoint()}"

        # Merge request headers with session headers
        headers = {**self.session.headers, **request.headers}

        try:
            response = self.session.request(
                method=request.get_method(),
                url=url,
                headers=headers,
                json=request.get_body() or None,
                timeout=REQUEST_TIMEOUT_SECONDS,
            )

            # Try to parse JSON, fallback to text
            try:
                data = response.json()
            except ValueError:
                data = response.text

            return BaseResponse(
                data=data,
                status_code=response.status_code,
                headers=dict(response.headers),
            )

        except requests.RequestException as e:
            # Return error response
            return BaseResponse(data={"error": str(e)}, status_code=0, headers={})


class HevyClient:
    env_token: str = "HEVY_API_KEY"
    base_url: str = "https://api.hevyapp.com"

    def __init__(
        self,
        api_key: Optional[str] = None,
        cache_ttl: int = 300,  # 5 minutes,
        cache_maxsize: int = 1_000,
    ):
        if not api_key:
            load_dotenv()
            api_key = os.environ.get(self.env_token)
        if not api_key:
            raise ValueError(
                "api-key must be provided either directly or via configuration"
            )

        self.http_client = HTTPClient(
            base_url=self.base_url,
            api_key=api_key,
        )
        self._cache = TTLCache(maxsize=cache_maxsize, ttl=cache_ttl)

    def get_workout_count(self) -> WorkoutCountResponse:
        return self._get(GetWorkoutsCountRequest(), WorkoutCountResponse)

    def get_workouts(
        self, page_number: int = 1, page_size: int = 5
    ) -> WorkoutsResponse:
        return self._get(GetWorkoutsRequest(page_number, page_size), WorkoutsResponse)

    def get_workout(self, workout_id: str) -> WorkoutResponse:
        return self._get(GetWorkoutRequest(workout_id), WorkoutResponse)

    def create_workout(self, workout: Workout) -> WorkoutResponse:
        return self._write(PostWorkoutRequest(workout), WorkoutResponse)

    def update_workout(self, workout_id: str, workout: Workout) -> WorkoutResponse:
        """Replace a workout.

        The API doesn't say whether a workout is private, and makes it public unless
        told otherwise: set `workout.is_private` when updating a private workout.
        """
        return self._write(PutWorkoutRequest(workout_id, workout), WorkoutResponse)

    def get_routines(
        self, page_number: int = 1, page_size: int = 5
    ) -> RoutinesResponse:
        return self._get(GetRoutinesRequest(page_number, page_size), RoutinesResponse)

    def get_routine(self, routine_id: str) -> RoutineResponse:
        return self._get(GetRoutineRequest(routine_id), RoutineResponse)

    def create_routine(self, routine: Routine) -> RoutineResponse:
        return self._write(PostRoutineRequest(routine), RoutineResponse)

    def update_routine(self, routine_id: str, routine: Routine) -> RoutineResponse:
        return self._write(PutRoutineRequest(routine_id, routine), RoutineResponse)

    def get_exercise_templates(
        self, page_number: int = 1, page_size: int = 5
    ) -> ExerciseTemplatesResponse:
        return self._get(
            GetExerciseTemplates(page_number, page_size), ExerciseTemplatesResponse
        )

    def get_exercise_template(
        self, exercise_template_id: str
    ) -> ExerciseTemplateResponse:
        return self._get(
            GetExerciseTemplate(exercise_template_id), ExerciseTemplateResponse
        )

    def _get(self, request: BaseRequest, response_type: type[ResponseT]) -> ResponseT:
        cache_key = request.get_endpoint()
        cached_response = self._cache.get(cache_key)
        if isinstance(cached_response, response_type):
            return cached_response

        response = self._execute(request, response_type)

        # Avoid caching responses which failed or could not be parsed
        if response.is_success and response.is_parsed:
            self._cache[cache_key] = response

        return response

    def _write(self, request: BaseRequest, response_type: type[ResponseT]) -> ResponseT:
        response = self._execute(request, response_type)
        # Counts and pages may all have shifted. A failed request (e.g. a timeout)
        # may still have gone through, so clear regardless.
        self._cache.clear()
        return response

    def _execute(
        self, request: BaseRequest, response_type: type[ResponseT]
    ) -> ResponseT:
        raw = self.http_client.execute(request)
        return response_type(
            data=raw.data, status_code=raw.status_code, headers=raw.headers
        )
