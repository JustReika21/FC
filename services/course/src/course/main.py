from fastapi import FastAPI

from course.api.course_router import course_router
from course.api.enrollment_router import enrollment_router
from course.exc.exception_hanlders import register_course_exception_handlers

app = FastAPI()

app.include_router(course_router, prefix='/api/v1/course', tags=['course'])
app.include_router(enrollment_router, prefix='/api/v1/enrollment', tags=['enrollment'])

register_course_exception_handlers(app)
