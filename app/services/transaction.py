from functools import wraps


def transaction(action):
    @wraps(action)
    def execute(db, *args, **kwargs):
        try:
            result = action(db, *args, **kwargs)
            db.commit()
            return result
        except Exception:
            db.rollback()
            raise
    return execute
