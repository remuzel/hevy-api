from datetime import datetime
from typing import Any, Optional

from pydantic import AliasChoices, BaseModel, Field


class WorkoutCount(BaseModel):
    workout_count: int


class RepRange(BaseModel):
    start: Optional[float] = None
    end: Optional[float] = None


class ExerciseTemplate(BaseModel):
    id: str
    title: str
    type: str
    primary_muscle_group: str
    secondary_muscle_groups: list[str] = []
    equipment: Optional[str] = None
    is_custom: bool = False


_SET_FIELDS = {
    "type",
    "weight_kg",
    "reps",
    "distance_meters",
    "duration_seconds",
    "custom_metric",
}
WORKOUT_SET_FIELDS = _SET_FIELDS | {"rpe"}
ROUTINE_SET_FIELDS = _SET_FIELDS | {"rep_range"}


class Set(BaseModel):
    index: int
    type: str
    weight_kg: Optional[float] = None
    reps: Optional[int] = None
    distance_meters: Optional[float] = None
    duration_seconds: Optional[int] = None
    rpe: Optional[float] = None
    custom_metric: Optional[float] = None
    rep_range: Optional[RepRange] = None

    @property
    def summary(self):
        # Only mention the type when it is noteworthy (warmup, dropset, failure)
        exclude = {"index", "type"} if self.type == "normal" else {"index"}
        return self.model_dump(exclude=exclude, exclude_none=True)


class Exercise(BaseModel):
    index: int
    title: str
    notes: Optional[str] = None
    exercise_template_id: str
    superset_id: Optional[int] = Field(
        default=None, validation_alias=AliasChoices("superset_id", "supersets_id")
    )
    rest_seconds: Optional[int] = None
    sets: list[Set]

    @property
    def summary(self):
        summary = self.model_dump(include={"title", "notes"}, exclude_none=True)
        summary["sets"] = [set.summary for set in self.sets]
        return summary


class Workout(BaseModel):
    id: str
    title: str
    description: Optional[str] = None
    routine_id: Optional[str] = None
    # Never returned by the API. Hevy treats it as False when omitted from a write.
    is_private: Optional[bool] = None
    start_time: datetime
    end_time: datetime
    updated_at: datetime
    created_at: datetime
    exercises: list[Exercise]

    @property
    def duration(self):
        return self.end_time - self.start_time

    @property
    def summary(self):
        summary = self.model_dump(
            include={"id", "title", "description"}, exclude_none=True
        )
        if not summary.get("description"):
            summary.pop("description", None)
        summary["duration"] = str(self.duration)
        summary["exercises"] = [exercise.summary for exercise in self.exercises]
        return summary

    def to_request(self) -> dict[str, Any]:
        """Body expected by the create & update endpoints"""
        workout = self.model_dump(
            mode="json",
            include={"title", "description", "start_time", "end_time"},
        )
        if self.is_private is not None:
            workout["is_private"] = self.is_private
        workout["exercises"] = [
            exercise.model_dump(
                include={
                    "exercise_template_id": True,
                    "superset_id": True,
                    "notes": True,
                    "sets": {"__all__": WORKOUT_SET_FIELDS},
                }
            )
            for exercise in self.exercises
        ]
        return {"workout": workout}


class Routine(BaseModel):
    id: str
    title: str
    folder_id: Optional[int] = None
    notes: Optional[str] = None
    updated_at: datetime
    created_at: datetime
    exercises: list[Exercise]

    @property
    def summary(self):
        summary = self.model_dump(include={"id", "title"}, exclude_none=True)
        summary["exercises"] = [exercise.summary for exercise in self.exercises]
        return summary

    def to_request(self) -> dict[str, Any]:
        """Body expected by the create & update endpoints"""
        routine: dict[str, Any] = {"title": self.title, "folder_id": self.folder_id}
        if self.notes is not None:
            routine["notes"] = self.notes
        routine["exercises"] = [
            exercise.model_dump(
                include={
                    "exercise_template_id": True,
                    "superset_id": True,
                    "rest_seconds": True,
                    "notes": True,
                    "sets": {"__all__": ROUTINE_SET_FIELDS},
                }
            )
            for exercise in self.exercises
        ]
        return {"routine": routine}
