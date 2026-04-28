from flask import Blueprint

main = Blueprint('main', __name__)
auth = Blueprint('auth', __name__)
patient = Blueprint('patient', __name__)
doctor = Blueprint('doctor', __name__)
appointment = Blueprint('appointment', __name__)
medical = Blueprint('medical', __name__)
pharmacy = Blueprint('pharmacy', __name__)
billing = Blueprint('billing', __name__)
hospitalization = Blueprint('hospitalization', __name__)
admin = Blueprint('admin', __name__)
