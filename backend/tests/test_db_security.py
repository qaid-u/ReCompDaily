from sqlalchemy import text

from app.db import Database


def test_every_table_has_row_level_security(database: Database) -> None:
    """A new table must enable it in its own migration (docs/adr/0002)."""
    with database.session() as db:
        unprotected = db.scalars(
            text(
                "SELECT relname FROM pg_class WHERE relnamespace = 'public'::regnamespace "
                "AND relkind IN ('r', 'p') AND NOT relrowsecurity ORDER BY relname"
            )
        ).all()
    assert unprotected == []
