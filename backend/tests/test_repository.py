from uuid import uuid4

from app.auth.models import User
from app.auth.repository import UserRepository
from app.tenants.models import Tenant


def test_repository_scopes_id_lookup_and_insert_to_tenant(db_session):
    tenant_a, tenant_b = db_session.query(Tenant).order_by(Tenant.slug).all()
    user_b = User(
        id=uuid4(),
        tenant_id=tenant_b.id,
        username="fictional-b",
        password_hash="not-a-real-password",
    )
    db_session.add(user_b)
    db_session.commit()

    repository_a = UserRepository(db_session, tenant_a.id)

    assert repository_a.get_by_id(user_b.id) is None
    assert repository_a.list() == []

    inserted = User(
        id=uuid4(),
        tenant_id=tenant_b.id,
        username="fictional-a",
        password_hash="not-a-real-password",
    )
    repository_a.add(inserted)
    db_session.flush()
    assert inserted.tenant_id == tenant_a.id
    assert repository_a.get_by_id(inserted.id) is inserted
