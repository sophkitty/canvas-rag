import sys

from canvas_rag import config
from canvas_rag.client import CanvasClient
import argparse 

def list_courses(args):
    client = CanvasClient(config.CANVAS_BASE_URL, config.CANVAS_TOKEN)
    courses = client.get_all("/api/v1/courses")

    course_names = []

    for course in courses:
        course_name = course.get("name")
        if not course_name:
            continue
        course_names.append(course_name)

    for course in course_names:
        print(course)
    return 0

def main():

  
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)
    p_courses = subparsers.add_parser("courses", help="lists all courses")
    p_courses.set_defaults(func=list_courses)

    args = parser.parse_args()
    return args.func(args)
        

if __name__ == "__main__":
    sys.exit(main())