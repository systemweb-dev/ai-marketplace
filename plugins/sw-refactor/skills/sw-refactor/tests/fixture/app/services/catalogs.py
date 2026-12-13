from app.errors import DomainError


def get_catalog(item_id):
    if item_id <= 0:
        raise DomainError("invalid id: %s" % item_id)
    return {"id": item_id}


def load_catalog(item_id):
    try:
        return get_catalog(item_id)
    except DomainError:
        raise
