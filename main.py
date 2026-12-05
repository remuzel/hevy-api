from dotenv import load_dotenv

from hevy_api.client import HevyClient
from hevy_api.models.model import Workout, WorkoutCount

load_dotenv()


def main():
    print("Hello from hevy-api!")
    client = HevyClient()

    response = client.get_workout_count()
    n_workouts: WorkoutCount | None = response.workout_count
    if n_workouts is None:
        exit(f"Could not load workouts (HTTP {response.status_code}): {response.data}")
    print(n_workouts.model_dump(exclude_none=True, exclude_unset=True))

    last_workout: Workout | None = (client.get_workouts().workouts or [None])[0]
    if last_workout is None:
        exit("Could not find workouts.")
    print(last_workout.summary)
    with open(f"data/{last_workout.id}.json", "w") as f:
        f.write(last_workout.model_dump_json(indent=4, exclude_none=True))


if __name__ == "__main__":
    main()
