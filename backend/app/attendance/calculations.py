from dataclasses import dataclass


@dataclass(frozen=True)
class AttendanceSummary:
    total_classes: int
    percent: float | None
    at_risk: bool


def calculate_attendance(
    *,
    present: int,
    late: int,
    absent: int,
    leave: int,
    minimum_percent: int,
) -> AttendanceSummary:
    del leave
    total_classes = present + late + absent
    if total_classes == 0:
        return AttendanceSummary(total_classes=0, percent=None, at_risk=False)

    percent = round((present + late) * 100 / total_classes, 1)
    return AttendanceSummary(
        total_classes=total_classes,
        percent=percent,
        at_risk=percent < minimum_percent,
    )
