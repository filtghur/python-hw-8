from fastapi import FastAPI
from .database import Base, engine
from .routers import users, programs

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Training Platform API")

app.include_router(users.router)
app.include_router(programs.router)

@app.get("/")
def root():
    return {"ok": True}
