from contextlib import asynccontextmanager

from fastapi import FastAPI

from submission.api.submission_router import submission_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(lifespan=lifespan)
app.include_router(submission_router, prefix='/api/v1/submissions', tags=['submissions'])
