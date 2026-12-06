from sqlalchemy.exc import IntegrityError

from lesson.services.lesson_access_service import LessonAccessService
from lesson.exc.exceptions import (
    LessonContentNotFound,
    LessonTestCasesConflict,
    LessonTestCasesNotFound,
)
from lesson.repositories.lesson_test_case_repository import \
    LessonTestCaseRepository, TEST_CASES_PER_PAGE
from lesson.schemas.schemas import (
    CurrentUser,
    LessonTestCaseRead,
    LessonTestCaseSet,
    LessonTestCaseSetWrite,
    LessonTestCaseWrite,
    PaginatedLessonTestCaseSet,
)


class LessonTestCaseService:
    def __init__(
        self,
        repo: LessonTestCaseRepository,
        access_service: LessonAccessService,
    ):
        self.repo = repo

        self.access_service = access_service

    def _response(self, cases) -> LessonTestCaseSet:
        return LessonTestCaseSet(
            test_cases=[
                LessonTestCaseRead.model_validate(case)
                for case in cases
            ],
        )

    async def create_lesson_test_cases(
        self,
        lesson_id: int,
        course_id: int,
        lesson_content_id: int,
        data: LessonTestCaseSetWrite,
        user: CurrentUser,
    ) -> LessonTestCaseSet:
        await self.access_service.ensure_can_manage_lesson(lesson_id, course_id, user)
        try:
            cases = await self.repo.create_lesson_test_cases(
                lesson_id,
                lesson_content_id,
                data.test_cases,
            )
            if cases is None:
                raise LessonContentNotFound('Содержимое урока не найдено')
            await self.repo.db.commit()
        except IntegrityError:
            await self.repo.db.rollback()
            raise LessonTestCasesConflict('Ошибка сохранения тест-кейсов')
        return self._response(cases)

    async def update_lesson_test_case(
        self,
        lesson_id: int,
        course_id: int,
        lesson_content_id: int,
        case_id: int,
        data: LessonTestCaseWrite,
        user: CurrentUser,
    ) -> LessonTestCaseRead:
        await self.access_service.ensure_can_manage_lesson(lesson_id, course_id, user)
        try:
            case = await self.repo.update_lesson_test_case(
                lesson_id,
                lesson_content_id,
                case_id,
                data,
            )
            if case is None:
                raise LessonTestCasesNotFound('Тест-кейс не найден')
            await self.repo.db.commit()
            await self.repo.db.refresh(case)
        except IntegrityError:
            await self.repo.db.rollback()
            raise LessonTestCasesConflict('Ошибка обновления тест-кейса')
        return LessonTestCaseRead.model_validate(case)

    async def get_all_lesson_test_cases(
        self,
        lesson_id: int,
        course_id: int,
        lesson_content_id: int,
        user: CurrentUser,
    ) -> LessonTestCaseSet:
        await self.access_service.ensure_can_access_to_lesson_content(lesson_id, course_id, lesson_content_id, user)
        cases = await self.repo.list_cases_for_content(lesson_content_id)
        if not cases:
            raise LessonTestCasesNotFound('Тест-кейсы не найдены')
        return self._response(cases)

    async def get_paginated_lesson_test_cases(
        self,
        lesson_id: int,
        course_id: int,
        lesson_content_id: int,
        user: CurrentUser,
        page: int,
    ) -> PaginatedLessonTestCaseSet:
        await self.access_service.ensure_can_access_to_lesson_content(lesson_id, course_id, lesson_content_id, user)
        total_cases = await self.repo.total_test_cases(lesson_content_id)
        if total_cases == 0:
            raise LessonTestCasesNotFound('Тест-кейсы не найдены')

        cases = await self.repo.list_cases_page_for_content(
            lesson_content_id,
            page
        )

        validated_cases = PaginatedLessonTestCaseSet(
            test_cases=self._response(cases).test_cases,
            total=total_cases,
            page=page,
            limit=TEST_CASES_PER_PAGE,
            pages=(total_cases + TEST_CASES_PER_PAGE - 1) // TEST_CASES_PER_PAGE,
        )
        return validated_cases

    async def get_preview_lesson_test_cases(
        self,
        lesson_id: int,
        course_id: int,
        lesson_content_id: int,
        user: CurrentUser,
    ) -> LessonTestCaseSet:
        await self.access_service.ensure_can_access_to_lesson_content(lesson_id, course_id, lesson_content_id, user)
        cases = await self.repo.list_preview_cases_for_content(lesson_content_id)
        return self._response(cases)

    async def delete_lesson_test_case(
        self,
        lesson_id: int,
        course_id: int,
        lesson_content_id: int,
        case_id: int,
        user: CurrentUser,
    ) -> None:
        await self.access_service.ensure_can_manage_lesson(lesson_id, course_id, user)
        try:
            cases = await self.repo.delete_lesson_test_case(
                lesson_id,
                lesson_content_id,
                case_id,
            )
            if cases is None:
                raise LessonTestCasesNotFound('Тест-кейс не найден')
            await self.repo.db.commit()
        except IntegrityError:
            await self.repo.db.rollback()
            raise LessonTestCasesConflict('Не удалось удалить тест-кейс')

    async def get_lesson_test_cases_for_runner(
        self,
        lesson_id: int,
        lesson_content_id: int,
    ) -> LessonTestCaseSet:
        await self.access_service.ensure_content_in_lesson(lesson_id, lesson_content_id)
        cases = await self.repo.list_cases_for_content(lesson_content_id)
        if not cases:
            raise LessonTestCasesNotFound('Тест-кейсы не найдены')
        return self._response(cases)
