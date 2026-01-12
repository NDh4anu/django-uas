from ninja import Router
from ninja.files import UploadedFile
from django.contrib.auth import authenticate, get_user_model
from django.http import HttpRequest
from django.core.cache import cache
from ninja.errors import HttpError
from django.core.files.storage import default_storage
from django.shortcuts import get_object_or_404

from .auth_utils import create_jwt
from .models import Course, Lesson, Assignment, Submission
from .jwt_auth import JWTAuth
from .rbac import require_role, can_manage_courses, can_grade_submissions
from .schemas import (
    RegisterSchema,
    LoginSchema,
    CourseSchema,
    CourseCreateSchema,
    LessonSchema,
    LessonCreateSchema,
    AssignmentSchema,
    AssignmentCreateSchema,
    SubmissionSchema,
    SubmissionCreateSchema,
    SubmissionGradeSchema,
)
from .utils.rate_limit import is_rate_limited

User = get_user_model()

# Auth Router for authentication endpoints
auth_router = Router(tags=["Authentication"])

# Course Router for CRUD operations
router = Router(tags=["Courses"])


# ==================== AUTH ENDPOINTS ====================

@auth_router.post("/register")
def register(request, data: RegisterSchema):
    """Register a new user."""
    if User.objects.filter(username=data.username).exists():
        raise HttpError(400, "Username already exists")
    
    user = User.objects.create_user(
        username=data.username,
        password=data.password,
        role=data.role
    )
    return {"message": "Register success", "user_id": user.id}


@auth_router.post("/login")
def login(request: HttpRequest, data: LoginSchema):
    """Login and get JWT token."""
    ip = request.META.get("REMOTE_ADDR")

    if is_rate_limited(ip):
        raise HttpError(429, "Too many login attempts. Please try again later.")

    user = authenticate(username=data.username, password=data.password)
    if not user:
        raise HttpError(401, "Invalid credentials")

    token = create_jwt(user)
    return {"token": token, "user": {"id": user.id, "username": user.username, "role": user.role}}


# ==================== COURSE ENDPOINTS ====================

@router.get("/courses", response=list[CourseSchema])
def list_courses(request):
    """List all courses (accessible to all authenticated users)."""
    cache_key = "courses_list"
    
    data = cache.get(cache_key)
    if not data:
        courses = Course.objects.select_related('instructor').all()
        data = [
            {
                "id": course.id,
                "title": course.title,
                "description": course.description,
                "instructor_id": course.instructor.id,
                "instructor_name": course.instructor.username,
                "created_at": course.created_at,
            }
            for course in courses
        ]
        cache.set(cache_key, data, timeout=60)  # Cache for 1 minute
    
    return data


@router.get("/courses/{course_id}", response=CourseSchema)
def get_course(request, course_id: int):
    """Get a single course by ID."""
    course = get_object_or_404(Course.objects.select_related('instructor'), id=course_id)
    return {
        "id": course.id,
        "title": course.title,
        "description": course.description,
        "instructor_id": course.instructor.id,
        "instructor_name": course.instructor.username,
        "created_at": course.created_at,
    }


@router.post("/courses", auth=JWTAuth(), response=CourseSchema)
@require_role("admin", "dosen")
def create_course(request, data: CourseCreateSchema):
    """Create a new course (admin/dosen only)."""
    # Verify instructor exists and has correct role
    instructor = get_object_or_404(User, id=data.instructor_id, role__in=['admin', 'dosen'])
    
    course = Course.objects.create(
        title=data.title,
        description=data.description,
        instructor=instructor
    )
    cache.delete("courses_list")  # Invalidate cache
    
    return {
        "id": course.id,
        "title": course.title,
        "description": course.description,
        "instructor_id": course.instructor.id,
        "instructor_name": course.instructor.username,
        "created_at": course.created_at,
    }


@router.put("/courses/{course_id}", auth=JWTAuth(), response=CourseSchema)
@require_role("admin", "dosen")
def update_course(request, course_id: int, data: CourseCreateSchema):
    """Update a course (admin/dosen only)."""
    course = get_object_or_404(Course, id=course_id)
    instructor = get_object_or_404(User, id=data.instructor_id, role__in=['admin', 'dosen'])
    
    course.title = data.title
    course.description = data.description
    course.instructor = instructor
    course.save()
    
    cache.delete("courses_list")  # Invalidate cache
    
    return {
        "id": course.id,
        "title": course.title,
        "description": course.description,
        "instructor_id": course.instructor.id,
        "instructor_name": course.instructor.username,
        "created_at": course.created_at,
    }


@router.delete("/courses/{course_id}", auth=JWTAuth())
@require_role("admin", "dosen")
def delete_course(request, course_id: int):
    """Delete a course (admin/dosen only)."""
    course = get_object_or_404(Course, id=course_id)
    course.delete()
    cache.delete("courses_list")  # Invalidate cache
    return {"success": True, "message": "Course deleted"}


# ==================== LESSON ENDPOINTS ====================

@router.get("/lessons", response=list[LessonSchema])
def list_lessons(request, course_id: int = None):
    """List lessons, optionally filtered by course."""
    lessons = Lesson.objects.select_related('course').all()
    if course_id:
        lessons = lessons.filter(course_id=course_id)
    
    return [
        {
            "id": lesson.id,
            "title": lesson.title,
            "content": lesson.content,
            "course_id": lesson.course.id,
            "course_title": lesson.course.title,
            "created_at": lesson.created_at,
        }
        for lesson in lessons
    ]


@router.get("/lessons/{lesson_id}", response=LessonSchema)
def get_lesson(request, lesson_id: int):
    """Get a single lesson by ID."""
    lesson = get_object_or_404(Lesson.objects.select_related('course'), id=lesson_id)
    return {
        "id": lesson.id,
        "title": lesson.title,
        "content": lesson.content,
        "course_id": lesson.course.id,
        "course_title": lesson.course.title,
        "created_at": lesson.created_at,
    }


@router.post("/lessons", auth=JWTAuth(), response=LessonSchema)
@require_role("admin", "dosen")
def create_lesson(request, data: LessonCreateSchema):
    """Create a new lesson (admin/dosen only)."""
    course = get_object_or_404(Course, id=data.course_id)
    
    lesson = Lesson.objects.create(
        title=data.title,
        content=data.content,
        course=course
    )
    
    return {
        "id": lesson.id,
        "title": lesson.title,
        "content": lesson.content,
        "course_id": lesson.course.id,
        "course_title": lesson.course.title,
        "created_at": lesson.created_at,
    }


@router.put("/lessons/{lesson_id}", auth=JWTAuth(), response=LessonSchema)
@require_role("admin", "dosen")
def update_lesson(request, lesson_id: int, data: LessonCreateSchema):
    """Update a lesson (admin/dosen only)."""
    lesson = get_object_or_404(Lesson, id=lesson_id)
    course = get_object_or_404(Course, id=data.course_id)
    
    lesson.title = data.title
    lesson.content = data.content
    lesson.course = course
    lesson.save()
    
    return {
        "id": lesson.id,
        "title": lesson.title,
        "content": lesson.content,
        "course_id": lesson.course.id,
        "course_title": lesson.course.title,
        "created_at": lesson.created_at,
    }


@router.delete("/lessons/{lesson_id}", auth=JWTAuth())
@require_role("admin", "dosen")
def delete_lesson(request, lesson_id: int):
    """Delete a lesson (admin/dosen only)."""
    lesson = get_object_or_404(Lesson, id=lesson_id)
    lesson.delete()
    return {"success": True, "message": "Lesson deleted"}


# ==================== ASSIGNMENT ENDPOINTS ====================

@router.get("/assignments", response=list[AssignmentSchema])
def list_assignments(request, course_id: int = None):
    """List assignments, optionally filtered by course."""
    assignments = Assignment.objects.select_related('course').all()
    if course_id:
        assignments = assignments.filter(course_id=course_id)
    
    return [
        {
            "id": assignment.id,
            "title": assignment.title,
            "description": assignment.description,
            "deadline": assignment.deadline,
            "course_id": assignment.course.id,
            "course_title": assignment.course.title,
            "created_at": assignment.created_at,
        }
        for assignment in assignments
    ]


@router.get("/assignments/{assignment_id}", response=AssignmentSchema)
def get_assignment(request, assignment_id: int):
    """Get a single assignment by ID."""
    assignment = get_object_or_404(Assignment.objects.select_related('course'), id=assignment_id)
    return {
        "id": assignment.id,
        "title": assignment.title,
        "description": assignment.description,
        "deadline": assignment.deadline,
        "course_id": assignment.course.id,
        "course_title": assignment.course.title,
        "created_at": assignment.created_at,
    }


@router.post("/assignments", auth=JWTAuth(), response=AssignmentSchema)
@require_role("admin", "dosen")
def create_assignment(request, data: AssignmentCreateSchema):
    """Create a new assignment (admin/dosen only)."""
    course = get_object_or_404(Course, id=data.course_id)
    
    assignment = Assignment.objects.create(
        title=data.title,
        description=data.description,
        deadline=data.deadline,
        course=course
    )
    
    return {
        "id": assignment.id,
        "title": assignment.title,
        "description": assignment.description,
        "deadline": assignment.deadline,
        "course_id": assignment.course.id,
        "course_title": assignment.course.title,
        "created_at": assignment.created_at,
    }


@router.put("/assignments/{assignment_id}", auth=JWTAuth(), response=AssignmentSchema)
@require_role("admin", "dosen")
def update_assignment(request, assignment_id: int, data: AssignmentCreateSchema):
    """Update an assignment (admin/dosen only)."""
    assignment = get_object_or_404(Assignment, id=assignment_id)
    course = get_object_or_404(Course, id=data.course_id)
    
    assignment.title = data.title
    assignment.description = data.description
    assignment.deadline = data.deadline
    assignment.course = course
    assignment.save()
    
    return {
        "id": assignment.id,
        "title": assignment.title,
        "description": assignment.description,
        "deadline": assignment.deadline,
        "course_id": assignment.course.id,
        "course_title": assignment.course.title,
        "created_at": assignment.created_at,
    }


@router.delete("/assignments/{assignment_id}", auth=JWTAuth())
@require_role("admin", "dosen")
def delete_assignment(request, assignment_id: int):
    """Delete an assignment (admin/dosen only)."""
    assignment = get_object_or_404(Assignment, id=assignment_id)
    assignment.delete()
    return {"success": True, "message": "Assignment deleted"}


# ==================== SUBMISSION ENDPOINTS ====================

@router.get("/submissions", auth=JWTAuth(), response=list[SubmissionSchema])
def list_submissions(request, assignment_id: int = None):
    """List submissions. Students see only their own, teachers see all."""
    user = request.auth
    submissions = Submission.objects.select_related('assignment', 'student').all()
    
    if assignment_id:
        submissions = submissions.filter(assignment_id=assignment_id)
    
    # Students can only see their own submissions
    if user.role == 'mahasiswa':
        submissions = submissions.filter(student=user)
    
    return [
        {
            "id": submission.id,
            "file": submission.file.url if submission.file else "",
            "grade": submission.grade,
            "submitted_at": submission.submitted_at,
            "assignment_id": submission.assignment.id,
            "assignment_title": submission.assignment.title,
            "student_id": submission.student.id,
            "student_name": submission.student.username,
        }
        for submission in submissions
    ]


@router.get("/submissions/{submission_id}", auth=JWTAuth(), response=SubmissionSchema)
def get_submission(request, submission_id: int):
    """Get a single submission by ID."""
    user = request.auth
    submission = get_object_or_404(Submission.objects.select_related('assignment', 'student'), id=submission_id)
    
    # Students can only view their own submissions
    if user.role == 'mahasiswa' and submission.student != user:
        raise HttpError(403, "You can only view your own submissions")
    
    return {
        "id": submission.id,
        "file": submission.file.url if submission.file else "",
        "grade": submission.grade,
        "submitted_at": submission.submitted_at,
        "assignment_id": submission.assignment.id,
        "assignment_title": submission.assignment.title,
        "student_id": submission.student.id,
        "student_name": submission.student.username,
    }


@router.post("/submissions", auth=JWTAuth(), response=SubmissionSchema)
@require_role("mahasiswa")
def create_submission(request, data: SubmissionCreateSchema, file: UploadedFile):
    """Create a new submission (students only)."""
    user = request.auth
    assignment = get_object_or_404(Assignment, id=data.assignment_id)
    
    # Check if submission already exists
    if Submission.objects.filter(assignment=assignment, student=user).exists():
        raise HttpError(400, "You have already submitted for this assignment")
    
    # Save the uploaded file
    file_path = default_storage.save(f'submissions/{file.name}', file)
    
    submission = Submission.objects.create(
        assignment=assignment,
        student=user,
        file=file_path
    )
    
    return {
        "id": submission.id,
        "file": submission.file.url,
        "grade": submission.grade,
        "submitted_at": submission.submitted_at,
        "assignment_id": submission.assignment.id,
        "assignment_title": submission.assignment.title,
        "student_id": submission.student.id,
        "student_name": submission.student.username,
    }


@router.put("/submissions/{submission_id}/grade", auth=JWTAuth())
@require_role("admin", "dosen")
def grade_submission(request, submission_id: int, data: SubmissionGradeSchema):
    """Grade a submission (admin/dosen only)."""
    submission = get_object_or_404(Submission, id=submission_id)
    submission.grade = data.grade
    submission.save()
    
    return {"success": True, "message": f"Submission graded: {data.grade}"}


# ==================== SESSION TEST ENDPOINT ====================


# ==================== SESSION TEST ENDPOINT ====================

@router.get("/test-session")
def test_session(request):
    """Test Redis session storage."""
    request.session["test"] = "redis_ok"
    return {"session": "created", "message": "Session stored in Redis"}
