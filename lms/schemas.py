from ninja import Schema
from typing import Optional
from datetime import datetime


class RegisterSchema(Schema):
    """Schema for user registration."""
    username: str
    password: str
    role: str = "mahasiswa"


class LoginSchema(Schema):
    """Schema for user login."""
    username: str
    password: str


class CourseSchema(Schema):
    """Schema for course response."""
    id: int
    title: str
    description: str
    instructor_id: int
    instructor_name: str
    created_at: datetime


class CourseCreateSchema(Schema):
    """Schema for creating a course."""
    title: str
    description: str
    instructor_id: int


class LessonSchema(Schema):
    """Schema for lesson response."""
    id: int
    title: str
    content: str
    course_id: int
    course_title: str
    created_at: datetime


class LessonCreateSchema(Schema):
    """Schema for creating a lesson."""
    title: str
    content: str
    course_id: int


class AssignmentSchema(Schema):
    """Schema for assignment response."""
    id: int
    title: str
    description: str
    deadline: datetime
    course_id: int
    course_title: str
    created_at: datetime


class AssignmentCreateSchema(Schema):
    """Schema for creating an assignment."""
    title: str
    description: str = ""
    deadline: datetime
    course_id: int


class SubmissionSchema(Schema):
    """Schema for submission response."""
    id: int
    file: str
    grade: Optional[float]
    submitted_at: datetime
    assignment_id: int
    assignment_title: str
    student_id: int
    student_name: str


class SubmissionCreateSchema(Schema):
    """Schema for creating a submission."""
    assignment_id: int


class SubmissionGradeSchema(Schema):
    """Schema for grading a submission."""
    grade: float
