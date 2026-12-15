from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..controllers import DashboardController
from ..database.connection import get_db
from ..schemas.dashboard_schema import DashboardResponse

router = APIRouter(tags=["Dashboard"])


@router.get("/students/{student_id}/dashboard", response_model=DashboardResponse)
def dashboard(student_id: int, db: Session = Depends(get_db)):
    return DashboardController(db).get_dashboard(student_id)
