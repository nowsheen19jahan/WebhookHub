from sqlalchemy import text

def test_database_connection_uses_test_database(db_session):
    result = db_session.execute(
        text("SELECT current_database()")
    )

    database_name = result.scalar_one()

    assert database_name == "webhookhub_test"