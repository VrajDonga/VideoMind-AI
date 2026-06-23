from datetime import datetime
import uuid
from typing import List, Optional
from pydantic import BaseModel, Field, EmailStr

# --- USER SCHEMAS ---

class UserBase(BaseModel):
    email: EmailStr
    username: str

class UserCreate(UserBase):
    pass

class UserResponse(UserBase):
    id: uuid.UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# --- OTP SCHEMAS ---

class OtpBase(BaseModel):
    email: EmailStr
    otp_code: str = Field(..., min_length=6, max_length=6, pattern=r"^\d{6}$")

class OtpCreate(OtpBase):
    expiry_time: datetime

class OtpResponse(OtpBase):
    id: uuid.UUID
    expiry_time: datetime
    created_at: datetime
    verified_at: Optional[datetime] = None
    attempts: int

    class Config:
        from_attributes = True


# --- VIDEO SCHEMAS ---

class VideoBase(BaseModel):
    url: str
    title: Optional[str] = None
    duration: Optional[int] = None
    status: str = "processing"

class VideoCreate(VideoBase):
    user_id: uuid.UUID

class VideoUpdate(BaseModel):
    title: Optional[str] = None
    duration: Optional[int] = None
    status: Optional[str] = None
    transcript: Optional[str] = None
    summary: Optional[str] = None

class VideoResponse(VideoBase):
    id: uuid.UUID
    user_id: uuid.UUID
    transcript: Optional[str] = None
    summary: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# --- VIDEO CHUNK SCHEMAS ---

class VideoChunkBase(BaseModel):
    chunk_text: str
    chunk_index: int
    start_time: Optional[float] = None
    end_time: Optional[float] = None

class VideoChunkCreate(VideoChunkBase):
    video_id: uuid.UUID
    embedding: Optional[List[float]] = None

class VideoChunkResponse(VideoChunkBase):
    id: uuid.UUID
    video_id: uuid.UUID
    embedding: Optional[List[float]] = None

    class Config:
        from_attributes = True


# --- KNOWLEDGE BASE SCHEMAS ---

class KnowledgeBaseBase(BaseModel):
    name: str
    description: Optional[str] = None

class KnowledgeBaseCreate(KnowledgeBaseBase):
    user_id: uuid.UUID

class KnowledgeBaseResponse(KnowledgeBaseBase):
    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    videos: List[VideoResponse] = []

    class Config:
        from_attributes = True


# --- COLLECTION SCHEMAS ---

class CollectionBase(BaseModel):
    name: str
    description: Optional[str] = None

class CollectionCreate(CollectionBase):
    user_id: uuid.UUID

class CollectionResponse(CollectionBase):
    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    videos: List[VideoResponse] = []

    class Config:
        from_attributes = True


# --- SEARCH HISTORY SCHEMAS ---

class SearchHistoryBase(BaseModel):
    query: str
    response: str
    video_id: Optional[uuid.UUID] = None

class SearchHistoryCreate(SearchHistoryBase):
    user_id: uuid.UUID

class SearchHistoryResponse(SearchHistoryBase):
    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime

    class Config:
        from_attributes = True


# --- REPORT SCHEMAS ---

class ReportBase(BaseModel):
    title: str
    content: str
    video_id: Optional[uuid.UUID] = None

class ReportCreate(ReportBase):
    user_id: uuid.UUID

class ReportResponse(ReportBase):
    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# --- ANALYTICS SCHEMAS ---

class AnalyticsBase(BaseModel):
    event_type: str
    event_data: dict

class AnalyticsCreate(AnalyticsBase):
    user_id: uuid.UUID

class AnalyticsResponse(AnalyticsBase):
    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime

    class Config:
        from_attributes = True
