import logging
from typing import Any, Optional

from hevy_api.models.base import BaseResponse
from hevy_api.models.model import ExerciseTemplate, Routine, Workout, WorkoutCount

logger = logging.getLogger(__name__)


def _unwrap(data: Any, key: str) -> Any:
    """Depending on the endpoint, items come bare, under a key, or in a list."""
    if isinstance(data, dict) and key in data:
        data = data[key]
    return data[0] if isinstance(data, list) else data


class WorkoutCountResponse(BaseResponse):
    def __init__(self, data: Any, status_code: int, headers: dict[str, str]) -> None:
        super().__init__(data, status_code, headers)
        # Only create WorkoutCount model if response is successful and data is valid
        if self.is_success and data:
            try:
                self.workout_count: Optional[WorkoutCount] = WorkoutCount(**data)
            except Exception as e:
                logger.warning("Failed to serialize WorkoutCountResponse: %s", e)
                self.workout_count = None
        else:
            self.workout_count = None

    @property
    def is_parsed(self) -> bool:
        return self.workout_count is not None


class ExerciseTemplateResponse(BaseResponse):
    def __init__(self, data: Any, status_code: int, headers: dict[str, str]) -> None:
        super().__init__(data, status_code, headers)
        # Only create WorkoutCount model if response is successful and data is valid
        if self.is_success and data:
            try:
                self.exercise_template: Optional[ExerciseTemplate] = ExerciseTemplate(
                    **data
                )
            except Exception as e:
                logger.warning("Failed to serialize ExerciseTemplateResponse: %s", e)
                self.exercise_template = None
        else:
            self.exercise_template = None

    @property
    def is_parsed(self) -> bool:
        return self.exercise_template is not None


class ExerciseTemplatesResponse(BaseResponse):
    def __init__(self, data: Any, status_code: int, headers: dict[str, str]) -> None:
        super().__init__(data, status_code, headers)
        self.page: int = 0
        self.page_count: int = 0
        if self.is_success and data:
            try:
                self.page = data["page"]
                self.page_count = data["page_count"]
                self.exercise_templates: list[ExerciseTemplate] = [
                    ExerciseTemplate(**exercise_template)
                    for exercise_template in data["exercise_templates"]
                ]
            except Exception as e:
                logger.warning("Failed to serialize ExerciseTemplatesResponse: %s", e)
                self.exercise_templates = []
        else:
            self.exercise_templates = []

    @property
    def is_parsed(self) -> bool:
        return self.page > 0


class WorkoutsResponse(BaseResponse):
    def __init__(self, data: Any, status_code: int, headers: dict[str, str]) -> None:
        super().__init__(data, status_code, headers)
        self.page: int = 0
        self.page_count: int = 0
        # Only create Workouts model if response is successful and data is valid
        if self.is_success and data:
            try:
                self.page = data["page"]
                self.page_count = data["page_count"]
                self.workouts: list[Workout] = [
                    Workout(**workout_data) for workout_data in data["workouts"]
                ]
            except Exception as e:
                logger.warning("Failed to serialize WorkoutsResponse: %s", e)
                self.workouts = []
        else:
            self.workouts = []

    @property
    def is_parsed(self) -> bool:
        return self.page > 0


class WorkoutResponse(BaseResponse):
    def __init__(self, data: Any, status_code: int, headers: dict[str, str]) -> None:
        super().__init__(data, status_code, headers)
        # Only create Workout model if response is successful and data is valid
        if self.is_success and data:
            try:
                self.workout: Optional[Workout] = Workout(**_unwrap(data, "workout"))
            except Exception as e:
                logger.warning("Failed to serialize WorkoutResponse: %s", e)
                self.workout = None
        else:
            self.workout = None

    @property
    def is_parsed(self) -> bool:
        return self.workout is not None


class RoutinesResponse(BaseResponse):
    def __init__(self, data: Any, status_code: int, headers: dict[str, str]) -> None:
        super().__init__(data, status_code, headers)
        self.page: int = 0
        self.page_count: int = 0
        # Only create Routines model if response is successful and data is valid
        if self.is_success and data:
            try:
                self.page = data["page"]
                self.page_count = data["page_count"]
                self.routines: list[Routine] = [
                    Routine(**routine_data) for routine_data in data["routines"]
                ]
            except Exception as e:
                logger.warning("Failed to serialize RoutinesResponse: %s", e)
                self.routines = []
        else:
            self.routines = []

    @property
    def is_parsed(self) -> bool:
        return self.page > 0


class RoutineResponse(BaseResponse):
    def __init__(self, data: Any, status_code: int, headers: dict[str, str]) -> None:
        super().__init__(data, status_code, headers)
        # Only create Routine model if response is successful and data is valid
        if self.is_success and data:
            try:
                self.routine: Optional[Routine] = Routine(**_unwrap(data, "routine"))
            except Exception as e:
                logger.warning("Failed to serialize RoutineResponse: %s", e)
                self.routine = None
        else:
            self.routine = None

    @property
    def is_parsed(self) -> bool:
        return self.routine is not None
