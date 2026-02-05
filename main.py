"""FastAPI main application"""
from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from typing import Optional

from config import settings
from database import Base, Worker, WorkerPhone, Client, NFCTag, Visit
from models import ClockinRequest, ClockinResponse, ErrorResponse
from ntag424 import NTAG424Verifier

# Create database engine
engine = create_engine(settings.database_url, echo=settings.DEBUG)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create FastAPI app
app = FastAPI(
    title="NTAG 424 DNA Visit Logging System",
    description="Home Care Worker Clock-in System using NTAG 424 DNA tags",
    version="1.0.0",
    debug=settings.DEBUG
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files and templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# Dependency to get database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/", response_class=HTMLResponse)
async def root():
    """Root endpoint - redirect to docs"""
    return RedirectResponse(url="/docs")


@app.get("/clockin", response_class=HTMLResponse)
async def clockin_page(
    request: Request,
    picc_data: Optional[str] = None,
    cmac: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Clock-in page - users are redirected here from NTAG 424 DNA tag tap
    
    Query parameters (from NTAG 424 DNA SUN message):
    - picc_data: PICC data (UID + counter) in hex format
    - cmac: CMAC value in hex format
    """
    # If no NFC parameters, show error
    if not picc_data or not cmac:
        return templates.TemplateResponse(
            "error.html",
            {
                "request": request,
                "error": "Invalid NFC tag",
                "details": "This page should be accessed by tapping an NTAG 424 DNA tag.",
                "allow_retry": False
            }
        )
    
    # Extract UID from PICC data
    uid = NTAG424Verifier.extract_uid_from_picc(picc_data)
    if not uid:
        return templates.TemplateResponse(
            "error.html",
            {
                "request": request,
                "error": "Invalid tag data",
                "details": "Could not extract UID from tag data.",
                "allow_retry": False
            }
        )
    
    # Find NFC tag in database
    nfc_tag = db.query(NFCTag).filter(NFCTag.tag_uid == uid, NFCTag.is_active == True).first()
    if not nfc_tag:
        return templates.TemplateResponse(
            "error.html",
            {
                "request": request,
                "error": "Unregistered NFC tag",
                "details": f"Tag UID {uid} is not registered in the system.",
                "allow_retry": False
            }
        )
    
    # Verify CMAC
    verifier = NTAG424Verifier(nfc_tag.aes_key)
    cmac_valid = verifier.verify_cmac(picc_data, cmac)
    
    if not cmac_valid:
        return templates.TemplateResponse(
            "error.html",
            {
                "request": request,
                "error": "Tag verification failed",
                "details": "The tag signature could not be verified. This may indicate a security issue.",
                "allow_retry": False
            }
        )
    
    # Get client information
    client = nfc_tag.client
    
    # Render clock-in page with verified tag information
    return templates.TemplateResponse(
        "clockin.html",
        {
            "request": request,
            "client_name": client.name,
            "client_address": client.address,
            "tag_uid": uid,
            "picc_data": picc_data,
            "cmac": cmac,
            "cmac_verified": cmac_valid
        }
    )


@app.post("/api/clockin/submit", response_model=ClockinResponse)
async def submit_clockin(
    clockin: ClockinRequest,
    picc_data: str,
    cmac: str,
    db: Session = Depends(get_db)
):
    """
    Submit clock-in with phone number and GPS location
    """
    # Extract UID from PICC data
    uid = NTAG424Verifier.extract_uid_from_picc(picc_data)
    if not uid:
        raise HTTPException(status_code=400, detail="Invalid tag data")
    
    # Find NFC tag
    nfc_tag = db.query(NFCTag).filter(NFCTag.tag_uid == uid, NFCTag.is_active == True).first()
    if not nfc_tag:
        raise HTTPException(status_code=404, detail="NFC tag not found")
    
    # Verify CMAC again
    verifier = NTAG424Verifier(nfc_tag.aes_key)
    cmac_valid = verifier.verify_cmac(picc_data, cmac)
    
    # Find worker by phone number
    worker_phone = db.query(WorkerPhone).filter(
        WorkerPhone.phone_number == clockin.phone_number
    ).first()
    
    if not worker_phone:
        raise HTTPException(
            status_code=404,
            detail=f"Phone number {clockin.phone_number} is not registered"
        )
    
    worker = worker_phone.worker
    client = nfc_tag.client
    
    # Create visit record
    visit = Visit(
        worker_id=worker.id,
        phone_number=clockin.phone_number,
        client_id=client.id,
        tag_uid=uid,
        latitude=clockin.latitude,
        longitude=clockin.longitude,
        user_agent=clockin.user_agent,
        cmac_verified=cmac_valid
    )
    
    db.add(visit)
    db.commit()
    db.refresh(visit)
    
    return ClockinResponse(
        success=True,
        message=f"Clock-in successful! Welcome {worker.name}",
        visit_id=visit.id,
        worker_name=worker.name,
        client_name=client.name,
        visited_at=visit.visited_at
    )


@app.get("/api/workers")
async def get_workers(db: Session = Depends(get_db)):
    """Get all workers (for admin)"""
    workers = db.query(Worker).all()
    return [
        {
            "id": w.id,
            "name": w.name,
            "phones": [p.phone_number for p in w.phones]
        }
        for w in workers
    ]


@app.get("/api/visits")
async def get_visits(
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Get recent visits (for admin)"""
    visits = db.query(Visit).order_by(Visit.visited_at.desc()).limit(limit).all()
    return [
        {
            "id": v.id,
            "worker_name": v.worker.name if v.worker else "Unknown",
            "phone_number": v.phone_number,
            "client_name": v.client.name,
            "visited_at": v.visited_at.isoformat(),
            "latitude": float(v.latitude),
            "longitude": float(v.longitude),
            "cmac_verified": v.cmac_verified
        }
        for v in visits
    ]


@app.on_event("startup")
async def startup_event():
    """Create database tables on startup"""
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
