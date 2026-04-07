import os
import secrets
from typing import Generator

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from sqlalchemy.orm import Session

from . import crud, models, schemas
from .database import SessionLocal, engine

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Projects API")
security = HTTPBasic()
API_USERNAME = os.getenv("TRAVEL_API_USER", "admin")
API_PASSWORD = os.getenv("TRAVEL_API_PASSWORD", "admin")


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def require_basic_auth(
    credentials: HTTPBasicCredentials = Depends(security),
) -> str:
    is_correct_username = secrets.compare_digest(credentials.username, API_USERNAME)
    is_correct_password = secrets.compare_digest(credentials.password, API_PASSWORD)
    if not (is_correct_username and is_correct_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid basic auth credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username


@app.post("/projects", response_model=schemas.ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    project_in: schemas.ProjectCreate,
    db: Session = Depends(get_db),
    _: str = Depends(require_basic_auth),
) -> schemas.ProjectOut:
    try:
        return crud.create_project(db, project_in)
    except crud.ValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/projects", response_model=list[schemas.ProjectOut])
def list_projects(
    skip: int = 0,
    limit: int = 100,
    is_completed: bool | None = None,
    q: str | None = None,
    db: Session = Depends(get_db),
    _: str = Depends(require_basic_auth),
) -> list[schemas.ProjectOut]:
    return crud.get_projects_filtered(
        db, skip=skip, limit=limit, is_completed=is_completed, name_query=q
    )


@app.get("/projects/{project_id}", response_model=schemas.ProjectOut)
def read_project(
    project_id: int, db: Session = Depends(get_db), _: str = Depends(require_basic_auth)
) -> schemas.ProjectOut:
    project = crud.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@app.put("/projects/{project_id}", response_model=schemas.ProjectOut)
def update_project(
    project_id: int,
    project_in: schemas.ProjectUpdate,
    db: Session = Depends(get_db),
    _: str = Depends(require_basic_auth),
) -> schemas.ProjectOut:
    project = crud.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return crud.update_project(db, project, project_in)


@app.delete("/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: int, db: Session = Depends(get_db), _: str = Depends(require_basic_auth)
) -> None:
    project = crud.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    try:
        crud.delete_project(db, project)
    except crud.ValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post(
    "/projects/{project_id}/places",
    response_model=schemas.PlaceOut,
    status_code=status.HTTP_201_CREATED,
)
def create_place(
    project_id: int,
    place_in: schemas.PlaceCreate,
    db: Session = Depends(get_db),
    _: str = Depends(require_basic_auth),
) -> schemas.PlaceOut:
    project = crud.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    try:
        return crud.create_place(db, project_id, place_in)
    except crud.ValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/projects/{project_id}/places", response_model=list[schemas.PlaceOut])
def list_places(
    project_id: int,
    skip: int = 0,
    limit: int = 100,
    is_visited: bool | None = None,
    external_id: str | None = None,
    db: Session = Depends(get_db),
    _: str = Depends(require_basic_auth),
) -> list[schemas.PlaceOut]:
    project = crud.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return crud.get_project_places_filtered(
        db,
        project_id=project_id,
        skip=skip,
        limit=limit,
        is_visited=is_visited,
        external_id=external_id,
    )


@app.get("/projects/{project_id}/places/{place_id}", response_model=schemas.PlaceOut)
def read_place(
    project_id: int,
    place_id: int,
    db: Session = Depends(get_db),
    _: str = Depends(require_basic_auth),
) -> schemas.PlaceOut:
    project = crud.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    place = crud.get_place(db, project_id, place_id)
    if not place:
        raise HTTPException(status_code=404, detail="Place not found")
    return place


@app.patch("/projects/{project_id}/places/{place_id}", response_model=schemas.PlaceOut)
def update_place(
    project_id: int,
    place_id: int,
    place_in: schemas.PlaceUpdate,
    db: Session = Depends(get_db),
    _: str = Depends(require_basic_auth),
) -> schemas.PlaceOut:
    project = crud.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    place = crud.get_place(db, project_id, place_id)
    if not place:
        raise HTTPException(status_code=404, detail="Place not found")
    return crud.update_place(db, place, place_in)


@app.delete(
    "/projects/{project_id}/places/{place_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_place(
    project_id: int,
    place_id: int,
    db: Session = Depends(get_db),
    _: str = Depends(require_basic_auth),
) -> None:
    project = crud.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    place = crud.get_place(db, project_id, place_id)
    if not place:
        raise HTTPException(status_code=404, detail="Place not found")
    crud.delete_place(db, place)
