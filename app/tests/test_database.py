import json

from app.database import get_task
import os

print("Current Working Directory:")
print(os.getcwd())

print("\nDatabase Absolute Path:")
print(os.path.abspath("research.db"))

task_id = "49e1700d-102b-499b-9146-6638e2d2f459"

task = get_task(task_id)

print("Task:")
print(task)

print("\nStored Plan:")

plan = json.loads(task["plan"])

print(plan)

print("\nSub Questions:")

for question in plan["sub_questions"]:
    print("-", question)