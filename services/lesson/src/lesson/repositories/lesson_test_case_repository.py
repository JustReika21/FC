from sqlalchemy import select, update, case, func
from sqlalchemy.ext.asyncio import AsyncSession

from lesson.database.models import Lesson, LessonContent, LessonTestCase
from lesson.schemas.schemas import LessonTestCaseCreate, LessonTestCaseWrite


TEST_CASES_PER_PAGE = 50


class LessonTestCaseRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_course_id(self, lesson_id: int) -> int | None:
        stmt = (
            select(Lesson.course_id)
            .where(Lesson.id == lesson_id)
        )
        return await self.db.scalar(stmt)

    async def lesson_content_belongs_to_lesson(
        self,
        lesson_id: int,
        lesson_content_id: int,
    ) -> bool:
        stmt = select(LessonContent.id).where(
            LessonContent.id == lesson_content_id,
            LessonContent.lesson_id == lesson_id,
        )
        return await self.db.scalar(stmt) is not None

    async def _lock_content(self, lesson_id: int, lesson_content_id: int) -> bool:
        stmt = (
            select(LessonContent.id)
            .where(
                LessonContent.id == lesson_content_id,
                LessonContent.lesson_id == lesson_id,
            )
            .with_for_update()
        )
        return await self.db.scalar(stmt) is not None

    async def list_cases_for_content(self, lesson_content_id: int) -> list[LessonTestCase]:
        stmt = (
            select(LessonTestCase)
            .where(LessonTestCase.lesson_content_id == lesson_content_id)
            .order_by(LessonTestCase.position)
        )
        return list((await self.db.scalars(stmt)).all())

    async def total_test_cases(self, lesson_content_id: int) -> int:
        stmt = (
            select(func.count(LessonTestCase.id))
            .select_from(LessonTestCase)
            .where(LessonTestCase.lesson_content_id == lesson_content_id)
        )
        return await self.db.scalar(stmt)

    async def list_cases_page_for_content(
        self,
        lesson_content_id: int,
        page: int,
    ) -> list[LessonTestCase]:
        stmt = (
            select(LessonTestCase)
            .where(LessonTestCase.lesson_content_id == lesson_content_id)
            .order_by(LessonTestCase.position, LessonTestCase.id)
            .offset((page - 1) * TEST_CASES_PER_PAGE)
            .limit(TEST_CASES_PER_PAGE)
        )
        return list((await self.db.scalars(stmt)).all())

    async def list_preview_cases_for_content(
        self,
        lesson_content_id: int,
    ) -> list[LessonTestCase]:
        stmt = (
            select(LessonTestCase)
            .where(LessonTestCase.lesson_content_id == lesson_content_id)
            .order_by(LessonTestCase.position)
            .limit(3)
        )
        return list((await self.db.scalars(stmt)).all())

    async def _write_contiguous_positions(self, cases: list[LessonTestCase]) -> None:
        update_data = {
            c.id: position
            for position, c in enumerate(cases, start=1)
        }

        stmt = (
            update(LessonTestCase)
            .where(LessonTestCase.id.in_(update_data.keys()))
            .values(
                position=case(
            update_data,
                    value=LessonTestCase.id
                )
            )
        )
        await self.db.execute(stmt)

    async def create_lesson_test_cases(
        self,
        lesson_id: int,
        lesson_content_id: int,
        cases: list[LessonTestCaseCreate],
    ) -> list[LessonTestCase] | None:
        if not await self._lock_content(lesson_id, lesson_content_id):
            return None

        existing = await self.list_cases_for_content(lesson_content_id)
        next_position = len(existing) + 1
        new_cases = [
            LessonTestCase(
                lesson_content_id=lesson_content_id,
                position=next_position + index,
                input=c.input,
                output=c.output,
            )
            for index, c in enumerate(cases)
        ]
        self.db.add_all(new_cases)
        await self.db.flush()
        return await self.list_cases_for_content(lesson_content_id)

    async def update_lesson_test_case(
        self,
        lesson_id: int,
        lesson_content_id: int,
        case_id: int,
        data: LessonTestCaseWrite,
    ) -> LessonTestCase | None:
        if not await self._lock_content(lesson_id, lesson_content_id):
            return None

        cases = await self.list_cases_for_content(lesson_content_id)
        current_index = next(
            (index for index, case in enumerate(cases) if case.id == case_id),
            None,
        )
        if current_index is None:
            return None

        selected = cases[current_index]
        updates = data.model_dump(exclude_unset=True)
        new_position = updates.pop('position', selected.position)

        for field, value in updates.items():
            setattr(selected, field, value)

        if new_position != selected.position:
            cases.pop(current_index)
            cases.insert(new_position - 1, selected)
            await self._write_contiguous_positions(cases)

        return selected

    async def delete_lesson_test_case(
        self,
        lesson_id: int,
        lesson_content_id: int,
        case_id: int,
    ) -> list[LessonTestCase] | None:
        if not await self._lock_content(lesson_id, lesson_content_id):
            return None

        cases = await self.list_cases_for_content(lesson_content_id)

        remaining, selected = [], None
        for c in cases:
            if c.id == case_id:
                selected = c
                continue
            remaining.append(c)
        if selected is None:
            return None

        await self.db.delete(selected)
        await self.db.flush()
        if remaining:
            await self._write_contiguous_positions(remaining)
        return await self.list_cases_for_content(lesson_content_id)
