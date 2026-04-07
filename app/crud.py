import requests
from time import monotonic
from sqlalchemy.orm import Session

from . import models, schemas

ARTIC_PLACE_ENDPOINT = "https://api.artic.edu/api/v1/places/{external_id}"
PROJECT_PLACE_LIMIT = 10
PLACE_EXISTS_CACHE_TTL_SECONDS = 300
_PLACE_EXISTS_CACHE: dict[str, tuple[bool, float]] = {}


class ValidationError(Exception):
    pass


def _ensure_artic_place_exists(external_id: str) -> None:
    cached = _PLACE_EXISTS_CACHE.get(external_id)
    now = monotonic()
    if cached and now < cached[1]:
        if not cached[0]:
            raise ValidationError("Place does not exist in Art Institute of Chicago API")
        return

    try:
        response = requests.get(
            ARTIC_PLACE_ENDPOINT.format(external_id=external_id), timeout=10
        )
    except requests.RequestException as exc:
        raise ValidationError("Failed to validate place via Art Institute API") from exc

    exists = response.status_code == 200
    _PLACE_EXISTS_CACHE[external_id] = (exists, now + PLACE_EXISTS_CACHE_TTL_SECONDS)

    if not exists:
        raise ValidationError("Place does not exist in Art Institute of Chicago API")


def _count_project_places(db: Session, project_id: int) -> int:
    return db.query(models.Place).filter(models.Place.project_id == project_id).count()


def _project_has_external_place(db: Session, project_id: int, external_id: str) -> bool:
    return (
        db.query(models.Place)
        .filter(
            models.Place.project_id == project_id,
            models.Place.external_id == external_id,
        )
        .first()
        is not None
    )


def update_project_completion_status(db: Session, project_id: int) -> None:
    project = get_project(db, project_id)
    if not project:
        return

    places = get_project_places(db, project_id)
    project.is_completed = len(places) > 0 and all(place.is_visited for place in places)
    db.add(project)
    db.commit()


def create_project(db: Session, project_in: schemas.ProjectCreate) -> models.Project:
    places_payload = project_in.places or []
    if len(places_payload) > PROJECT_PLACE_LIMIT:
        raise ValidationError("Cannot add more than 10 places to a project")

    external_ids = [place.external_id for place in places_payload]
    if len(external_ids) != len(set(external_ids)):
        raise ValidationError("Duplicate external_id in project places payload")

    for place in places_payload:
        _ensure_artic_place_exists(place.external_id)

    project = models.Project(
        name=project_in.name,
        desc=project_in.desc,
        start_date=project_in.start_date,
    )
    db.add(project)
    db.commit()
    db.refresh(project)

    for place_in in places_payload:
        place = models.Place(
            external_id=place_in.external_id,
            notes=place_in.notes,
            is_visited=place_in.is_visited,
            project_id=project.id,
        )
        db.add(place)
    db.commit()

    update_project_completion_status(db, project.id)
    db.refresh(project)
    return project


def get_project(db: Session, project_id: int) -> models.Project | None:
    return db.query(models.Project).filter(models.Project.id == project_id).first()


def get_projects(db: Session, skip: int = 0, limit: int = 100) -> list[models.Project]:
    return db.query(models.Project).offset(skip).limit(limit).all()


def get_projects_filtered(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    is_completed: bool | None = None,
    name_query: str | None = None,
) -> list[models.Project]:
    query = db.query(models.Project)
    if is_completed is not None:
        query = query.filter(models.Project.is_completed == is_completed)
    if name_query:
        query = query.filter(models.Project.name.contains(name_query))
    return query.offset(skip).limit(limit).all()


def update_project(
    db: Session, project: models.Project, project_in: schemas.ProjectUpdate
) -> models.Project:
    update_data = project_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(project, field, value)
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


def delete_project(db: Session, project: models.Project) -> None:
    visited_exists = (
        db.query(models.Place)
        .filter(
            models.Place.project_id == project.id,
            models.Place.is_visited.is_(True),
        )
        .first()
    )
    if visited_exists:
        raise ValidationError(
            "Cannot delete project: it contains at least one visited place"
        )
    db.delete(project)
    db.commit()


def create_place(
    db: Session, project_id: int, place_in: schemas.PlaceCreate
) -> models.Place:
    total_places = _count_project_places(db, project_id)
    if total_places >= PROJECT_PLACE_LIMIT:
        raise ValidationError("Cannot add more than 10 places to a project")

    if _project_has_external_place(db, project_id, place_in.external_id):
        raise ValidationError(
            "Place with this external_id already exists in this project"
        )

    _ensure_artic_place_exists(place_in.external_id)

    place = models.Place(
        external_id=place_in.external_id,
        notes=place_in.notes,
        is_visited=place_in.is_visited,
        project_id=project_id,
    )
    db.add(place)
    db.commit()
    update_project_completion_status(db, project_id)
    db.refresh(place)
    return place


def get_project_places(db: Session, project_id: int) -> list[models.Place]:
    return db.query(models.Place).filter(models.Place.project_id == project_id).all()


def get_project_places_filtered(
    db: Session,
    project_id: int,
    skip: int = 0,
    limit: int = 100,
    is_visited: bool | None = None,
    external_id: str | None = None,
) -> list[models.Place]:
    query = db.query(models.Place).filter(models.Place.project_id == project_id)
    if is_visited is not None:
        query = query.filter(models.Place.is_visited == is_visited)
    if external_id:
        query = query.filter(models.Place.external_id == external_id)
    return query.offset(skip).limit(limit).all()


def get_place(db: Session, project_id: int, place_id: int) -> models.Place | None:
    return (
        db.query(models.Place)
        .filter(models.Place.project_id == project_id, models.Place.id == place_id)
        .first()
    )


def update_place(
    db: Session, place: models.Place, place_in: schemas.PlaceUpdate
) -> models.Place:
    update_data = place_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(place, field, value)
    db.add(place)
    db.commit()
    update_project_completion_status(db, place.project_id)
    db.refresh(place)
    return place


def delete_place(db: Session, place: models.Place) -> None:
    project_id = place.project_id
    db.delete(place)
    db.commit()
    update_project_completion_status(db, project_id)
