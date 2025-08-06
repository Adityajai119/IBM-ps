from fastapi import FastAPI, HTTPException, Depends, status, UploadFile, File, Form
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, EmailStr
from typing import Optional, List
import motor.motor_asyncio
from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv
import google.generativeai as genai
import PyPDF2
import io
import json
import logging
from pathlib import Path

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(title="ACHARYA Career Platform", version="2.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static files
app.mount("/static", StaticFiles(directory="."), name="static")

# MongoDB connection
MONGODB_URI = os.getenv("MONGODB_URI")
if not MONGODB_URI:
    raise ValueError("MONGODB_URI environment variable is required")

client = motor.motor_asyncio.AsyncIOMotorClient(MONGODB_URI)
database = client.acharya_db

# Collections
users_collection = database.users
activities_collection = database.activities
jobs_collection = database.jobs
clients_collection = database.clients
applications_collection = database.applications
chat_messages_collection = database.chat_messages
mock_tests_collection = database.mock_tests
coding_practice_collection = database.coding_practice
assigned_mock_tests_collection = database.assigned_mock_tests
resume_analysis_collection = database.resume_analysis

# Security
SECRET_KEY = os.getenv("JWT_SECRET", "your-secret-key-here")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

# Gemini AI setup
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "AIzaSyCEfBjtgmX3YCBoMUbnIacHXo6BbsIVMX0")
genai.configure(api_key=GEMINI_API_KEY)
gemini_model = genai.GenerativeModel('gemini-pro')

# Pydantic models
class UserCreate(BaseModel):
    username: str
    password: str
    role: str

class UserLogin(BaseModel):
    username: str
    password: str

class UserProfile(BaseModel):
    skills: Optional[str] = None
    experience: Optional[str] = None
    education: Optional[str] = None
    projects: Optional[str] = None

class JobCreate(BaseModel):
    title: str
    company: str
    location: str

class ClientCreate(BaseModel):
    name: str
    contact: str

class ApplicationCreate(BaseModel):
    job: str
    resume: str
    status: Optional[str] = "Pending"

class ChatMessage(BaseModel):
    message: str

class MockTestCreate(BaseModel):
    testName: str
    score: int

class CodingPracticeCreate(BaseModel):
    problem: str
    code: str
    output: Optional[str] = None

class AssignedMockTestCreate(BaseModel):
    candidate: str
    testType: str
    questions: List[dict]
    duration: int

class Token(BaseModel):
    access_token: str
    token_type: str
    role: str

# Utility functions
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    user = await users_collection.find_one({"username": username})
    if user is None:
        raise credentials_exception
    return user

async def extract_text_from_pdf(file_content: bytes) -> str:
    try:
        pdf_reader = PyPDF2.PdfReader(io.BytesIO(file_content))
        text = ""
        for page in pdf_reader.pages:
            text += page.extract_text()
        return text
    except Exception as e:
        logger.error(f"Error extracting text from PDF: {e}")
        raise HTTPException(status_code=400, detail="Failed to extract text from PDF")

async def analyze_resume_with_gemini(resume_text: str, job_description: str) -> dict:
    try:
        prompt = f"""
        You are an experienced HR Manager with 20 years of experience in recruitment and talent acquisition.
        Your task is to analyze the candidate's resume against the provided job description and provide a detailed evaluation.
        The evaluation should include:

        1. **Suitability Score**: A percentage (0-100) indicating how suitable the candidate is for the job based on skills, experience, and qualifications.
        2. **Missing Skills**: A list of key skills mentioned in the job description that are missing from the resume.
        3. **Capability Analysis**: A detailed paragraph (100-150 words) explaining the candidate's capability to perform the job, including strengths, weaknesses, and areas for improvement.

        Here is the resume text:
        {resume_text}

        Here is the job description:
        {job_description}

        Provide the response in the following JSON format:
        {{
            "suitabilityScore": number,
            "missingSkills": [string],
            "capabilityAnalysis": string
        }}
        """

        response = gemini_model.generate_content(prompt)
        analysis = json.loads(response.text)
        return analysis
    except Exception as e:
        logger.error(f"Error analyzing resume with Gemini AI: {e}")
        raise HTTPException(status_code=500, detail="Failed to analyze resume with AI")

# API Routes

@app.get("/", response_class=HTMLResponse)
async def read_root():
    with open("index.html", "r") as f:
        return HTMLResponse(content=f.read())

@app.post("/api/register", response_model=dict)
async def register(user: UserCreate):
    if user.role not in ["Admin", "Recruiter", "Candidate"]:
        raise HTTPException(status_code=400, detail="Invalid role")
    
    existing_user = await users_collection.find_one({"username": user.username})
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already exists")
    
    hashed_password = get_password_hash(user.password)
    user_doc = {
        "username": user.username,
        "password": hashed_password,
        "role": user.role,
        "skills": "",
        "experience": "",
        "education": "",
        "projects": "",
        "created_at": datetime.utcnow()
    }
    
    await users_collection.insert_one(user_doc)
    await activities_collection.insert_one({
        "description": f"User {user.username} registered as {user.role}",
        "timestamp": datetime.utcnow()
    })
    
    logger.info(f"User {user.username} registered successfully as {user.role}")
    return {"success": True, "message": "User registered successfully"}

@app.post("/api/login", response_model=Token)
async def login(user: UserLogin):
    db_user = await users_collection.find_one({"username": user.username})
    if not db_user or not verify_password(user.password, db_user["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username, "role": db_user["role"]}, 
        expires_delta=access_token_expires
    )
    
    await activities_collection.insert_one({
        "description": f"User {user.username} logged in",
        "timestamp": datetime.utcnow()
    })
    
    logger.info(f"User {user.username} logged in successfully")
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "role": db_user["role"]
    }

@app.get("/api/activities")
async def get_activities(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "Admin":
        raise HTTPException(status_code=403, detail="Access denied")
    
    activities = await activities_collection.find().sort("timestamp", -1).to_list(100)
    for activity in activities:
        activity["_id"] = str(activity["_id"])
    return activities

@app.get("/api/jobs")
async def get_jobs(current_user: dict = Depends(get_current_user)):
    jobs = await jobs_collection.find().to_list(100)
    for job in jobs:
        job["_id"] = str(job["_id"])
    return jobs

@app.post("/api/jobs")
async def create_job(job: JobCreate, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "Recruiter":
        raise HTTPException(status_code=403, detail="Access denied")
    
    job_doc = {
        "title": job.title,
        "company": job.company,
        "location": job.location,
        "created_by": current_user["username"],
        "created_at": datetime.utcnow()
    }
    
    result = await jobs_collection.insert_one(job_doc)
    await activities_collection.insert_one({
        "description": f"Job {job.title} posted by {current_user['username']}",
        "timestamp": datetime.utcnow()
    })
    
    logger.info(f"Job {job.title} posted by {current_user['username']}")
    job_doc["_id"] = str(result.inserted_id)
    return job_doc

@app.get("/api/applications")
async def get_applications(current_user: dict = Depends(get_current_user)):
    if current_user["role"] not in ["Recruiter", "Admin"]:
        raise HTTPException(status_code=403, detail="Access denied")
    
    applications = await applications_collection.find().to_list(100)
    for app in applications:
        app["_id"] = str(app["_id"])
    return applications

@app.post("/api/applications")
async def create_application(application: ApplicationCreate, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "Candidate":
        raise HTTPException(status_code=403, detail="Access denied")
    
    app_doc = {
        "candidate": current_user["username"],
        "job": application.job,
        "resume": application.resume,
        "status": application.status,
        "created_at": datetime.utcnow()
    }
    
    result = await applications_collection.insert_one(app_doc)
    await activities_collection.insert_one({
        "description": f"Application submitted by {current_user['username']}",
        "timestamp": datetime.utcnow()
    })
    
    logger.info(f"Application submitted by {current_user['username']}")
    app_doc["_id"] = str(result.inserted_id)
    return app_doc

@app.post("/api/recruiter/analyze-resume")
async def analyze_resume(
    candidate: str = Form(...),
    jobDescription: str = Form(...),
    resume: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    if current_user["role"] != "Recruiter":
        raise HTTPException(status_code=403, detail="Access denied")
    
    if resume.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    
    # Read and extract text from PDF
    file_content = await resume.read()
    resume_text = await extract_text_from_pdf(file_content)
    
    # Analyze with Gemini AI
    analysis = await analyze_resume_with_gemini(resume_text, jobDescription)
    
    # Save analysis to database
    analysis_doc = {
        "candidate": candidate,
        "jobDescription": jobDescription,
        "resumeText": resume_text,
        "suitabilityScore": analysis["suitabilityScore"],
        "missingSkills": analysis["missingSkills"],
        "capabilityAnalysis": analysis["capabilityAnalysis"],
        "analyzedBy": current_user["username"],
        "analyzedAt": datetime.utcnow()
    }
    
    await resume_analysis_collection.insert_one(analysis_doc)
    logger.info(f"Resume analyzed for candidate {candidate} by recruiter {current_user['username']}")
    
    return {
        "success": True,
        "analysis": {
            "suitabilityScore": analysis["suitabilityScore"],
            "missingSkills": analysis["missingSkills"],
            "capabilityAnalysis": analysis["capabilityAnalysis"]
        }
    }

@app.get("/api/chat-messages")
async def get_chat_messages(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "Candidate":
        raise HTTPException(status_code=403, detail="Access denied")
    
    messages = await chat_messages_collection.find().sort("timestamp", -1).to_list(50)
    for message in messages:
        message["_id"] = str(message["_id"])
    return messages

@app.post("/api/chat-messages")
async def send_chat_message(message: ChatMessage, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "Candidate":
        raise HTTPException(status_code=403, detail="Access denied")
    
    message_doc = {
        "sender": current_user["username"],
        "message": message.message,
        "timestamp": datetime.utcnow()
    }
    
    result = await chat_messages_collection.insert_one(message_doc)
    message_doc["_id"] = str(result.inserted_id)
    return message_doc

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)