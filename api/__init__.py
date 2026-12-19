from flask import Blueprint

api = Blueprint(__name__, "api")

from api.helpers import BadInput, err  # noqa: E402

@api.errorhandler(BadInput)
def bad_input(error):
    return err(str(error), 400)

# Module registrieren ihre Routen am Blueprint
from api import auth, admin, diary, track, food, flags, skills  # noqa: E402,F401
