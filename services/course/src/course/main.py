from fastapi import FastAPI

from course.api.router import course_router
from course.exc.exception_hanlders import register_course_exception_handlers

app = FastAPI()

app.include_router(course_router, prefix='/api/v1/course')

register_course_exception_handlers(app)
