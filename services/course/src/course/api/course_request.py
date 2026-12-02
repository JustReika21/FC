from json import JSONDecodeError

from fastapi import HTTPException, Request
from pydantic import ValidationError
from python_multipart.exceptions import MultipartParseError
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser

from course.exc.exceptions import CourseCoverTooLargeError, InvalidCourseCoverError
from course.schemas.cover import MAX_COURSE_COVER_SIZE
from course.schemas.schemas import CourseCreateRequest, CourseUpdateRequest


async def _multipart_stream(request: Request):
    remaining = MAX_COURSE_COVER_SIZE + 64 * 1024
    async for chunk in request.stream():
        remaining -= len(chunk)
        if remaining < 0:
            raise CourseCoverTooLargeError('Превышен допустимый размер запроса с обложкой')
        yield chunk


async def _read_multipart(request: Request) -> dict:
    parser = MultiPartParser(
        request.headers, _multipart_stream(request), max_files=1, max_fields=8, max_part_size=32 * 1024,
    )
    try:
        form = await parser.parse()
    except (MultiPartException, MultipartParseError) as exc:
        raise HTTPException(422, 'Некорректная форма загрузки обложки') from exc

    try:
        values = {}
        for field, value in form.multi_items():
            if field in values:
                raise HTTPException(422, 'Поля формы не должны повторяться')
            if field == 'cover':
                if not isinstance(value, UploadFile):
                    raise InvalidCourseCoverError('Передайте обложку файлом')
                value = {'data': await value.read(MAX_COURSE_COVER_SIZE + 1)}
            elif isinstance(value, UploadFile):
                raise InvalidCourseCoverError('Передайте файл в поле cover')
            values[field] = value
        return values
    finally:
        await form.close()


async def _read_course_request[RequestModel: (CourseCreateRequest, CourseUpdateRequest)](
        request: Request,
        schema: type[RequestModel],
) -> RequestModel:
    content_type = request.headers.get('content-type', '').split(';', 1)[0].strip().lower()
    try:
        if content_type == 'multipart/form-data':
            values = await _read_multipart(request)
            if schema is CourseCreateRequest:
                values.setdefault('description', None)
            return await run_in_threadpool(schema.model_validate, values)

        if content_type and content_type != 'application/json' and not content_type.endswith('+json'):
            raise HTTPException(415, 'Используйте JSON или multipart/form-data')
        try:
            values = await request.json()
        except (JSONDecodeError, UnicodeDecodeError) as exc:
            raise HTTPException(422, 'Некорректное тело JSON-запроса') from exc
        if isinstance(values, dict) and values.get('cover') is not None:
            raise InvalidCourseCoverError('Загрузите файл обложки через multipart/form-data')
        return schema.model_validate(values)
    except ValidationError as exc:
        errors = exc.errors(include_url=False, include_context=False, include_input=False)
        for error in errors:
            error['loc'] = ('body', *error['loc'])
        raise HTTPException(422, detail=errors) from exc


async def read_course_create_request(request: Request) -> CourseCreateRequest:
    return await _read_course_request(request, CourseCreateRequest)


async def read_course_update_request(request: Request) -> CourseUpdateRequest:
    return await _read_course_request(request, CourseUpdateRequest)


def course_request_openapi(schema: type[CourseCreateRequest | CourseUpdateRequest]) -> dict:
    json_schema = schema.model_json_schema()
    json_schema.pop('$defs', None)
    json_schema['properties']['cover'] = {'type': 'null', 'default': None}
    form_schema = {
        **json_schema,
        'properties': {
            **json_schema['properties'],
            'cover': {'type': 'string', 'format': 'binary'},
        },
    }
    if schema is CourseCreateRequest:
        form_schema['required'] = ['title']
    return {
        'requestBody': {
            'required': True,
            'content': {
                'application/json': {'schema': json_schema},
                'multipart/form-data': {'schema': form_schema},
            },
        },
    }
