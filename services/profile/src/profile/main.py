from contextlib import asynccontextmanager

from fastapi import FastAPI

from profile.api.profile_router import profile_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(lifespan=lifespan)
app.include_router(profile_router, prefix='/api/v1/profiles', tags=['profiles'])
