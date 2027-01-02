import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]
CASES = (
    (
        "app/faculty/grading_repository.py",
        b".where(model.tenant_id == self.tenant_id)",
        b"",
        "test_isolation.py::test_grading_isolation",
    ),
    (
        "app/faculty/grading_repository.py",
        b".where(field.in_(self.assigned(self.actor)))",
        b"",
        "test_isolation.py::test_grading_isolation",
    ),
    (
        "app/faculty/roll_repository.py",
        b"Instructor.tenant_id == self.tenant_id,",
        b"",
        "test_roll_call.py::test_attendance_isolation",
    ),
    (
        "app/faculty/roll_repository.py",
        b"Instructor.faculty_id == faculty_id,",
        b"",
        "test_roll_call.py::test_attendance_isolation",
    ),
    (
        "app/faculty/repository.py",
        b"Instructor.tenant_id == self.tenant_id,",
        b"",
        "test_isolation.py::test_faculty_access",
    ),
    (
        "app/faculty/repository.py",
        b"Instructor.faculty_id == faculty_id,",
        b"",
        "test_isolation.py::test_faculty_access",
    ),
    (
        "app/core/repository.py",
        b"self.model.tenant_id == self.tenant_id, self.model.id == row_id",
        b"self.model.id == row_id",
        "test_isolation.py::test_tenant_repository_rejects_real_cross_tenant_and_cross_student_ids",
    ),
    (
        "app/grades/repository.py",
        b"                Enrollment.student_id == student_id,",
        b"",
        "test_isolation.py::test_reusable_protected_route_suite_prevents_cross_tenant_and_cross_student",
    ),
)


def main() -> None:
    for file, original, replacement, test in CASES:
        path = BACKEND / file
        existing = path.read_bytes()
        if original not in existing:
            raise SystemExit(f"Update the isolation mutation for {file}")
        try:
            path.write_bytes(existing.replace(original, replacement, 1))
            result = subprocess.run(
                [sys.executable, "-B", "-m", "pytest", f"tests/{test}", "-q"],
                cwd=BACKEND,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                check=False,
            )
        finally:
            path.write_bytes(existing)
        if result.returncode != 1 or "AssertionError" not in result.stdout:
            raise SystemExit(f"The isolation check did not detect the change in {file}")
        print(f"{test}: failed as expected without {original.decode().strip()} in {file}")
    subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "pytest",
            "tests/test_isolation.py",
            "tests/test_roll_call.py::test_attendance_isolation",
            "-q",
        ],
        cwd=BACKEND,
        check=True,
    )


if __name__ == "__main__":
    main()
