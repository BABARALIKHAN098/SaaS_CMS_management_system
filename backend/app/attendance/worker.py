"""Reconcile the timetable with completed roll calls using tenant-local dates."""

import logging
from zoneinfo import ZoneInfo

from sqlalchemy import insert, select, update

from app.attendance.models import AttendanceAudit
from app.attendance.models import AttendanceSession as Roll
from app.auth import models as auth_models  # noqa: F401 - register user audit FK in the worker
from app.faculty.roll_repository import RollRepository
from app.faculty.roll_service import now_utc, save, utc
from app.tenants.models import Tenant

log = logging.getLogger(__name__)


class WorkerRepository(RollRepository):
    @staticmethod
    def active_tenants(db):
        return db.scalars(select(Tenant.id).where(Tenant.status == "active")).all()

    def expire(self, now):
        ids = self.session.scalars(
            update(Roll)
            .where(
                Roll.tenant_id == self.tenant_id,
                Roll.status.in_(("submitted", "auto_absent")),
                Roll.edit_until <= now,
            )
            .values(status="locked", locked_at=now)
            .returning(Roll.id)
        ).all()
        if ids:
            self.session.execute(
                insert(AttendanceAudit),
                [
                    dict(
                        tenant_id=self.tenant_id,
                        attendance_session_id=rid,
                        action="lock",
                        changed_at=now,
                    )
                    for rid in ids
                ],
            )
        return len(ids)

    def candidates(self, now):
        tenant = self.tenant()
        timezone = ZoneInfo(tenant.timezone)
        first = utc(tenant.attendance_enabled_at).astimezone(timezone).date()
        last = now.astimezone(timezone).date()
        pending = []
        for meeting in self.meetings(first, last):
            if meeting.state(tenant, now) == "open" and meeting.due(tenant) <= now:
                pending.append((meeting.offering.id, meeting.day, meeting.key))
        return pending

    def process(self, oid, day, key, now):
        if not self.lock_offering(oid):
            return False
        tenant = self.tenant()
        if tenant.status != "active":
            return False
        # Reload after waiting for any in-flight teacher submission or worker.
        for m in self.meetings(day, day, offering_id=oid):
            if (
                m.key == key
                and m.state(tenant, now) == "open"
                and m.due(tenant) <= now
                and m.start(tenant) >= utc(tenant.attendance_enabled_at)
            ):
                rows = self.roster_at(m, m.start(tenant))
                save(self, m, tenant, now, rows)
                return True
        return False


def run_once(db, clock=now_utc):
    """Use a dedicated session. A failed transaction never rolls back prior classes."""
    totals = {"automatic": 0, "locked": 0, "failed": 0}
    for tid in WorkerRepository.active_tenants(db):
        repo = WorkerRepository(db, tid)
        try:
            now = clock()
            locked = repo.expire(now)
            pending = repo.candidates(now)
            db.commit()
            totals["locked"] += locked
        except Exception as exc:
            db.rollback()
            log.error("attendance_scan_failed type=%s", type(exc).__name__)
            totals["failed"] += 1
            continue
        for candidate in pending:
            try:
                changed = repo.process(*candidate, clock())
                db.commit()
                totals["automatic"] += int(changed)
            except Exception as exc:
                db.rollback()
                log.error("attendance_session_failed type=%s", type(exc).__name__)
                totals["failed"] += 1
    return totals
