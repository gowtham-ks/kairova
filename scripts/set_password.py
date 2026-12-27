from getpass import getpass

from app.services import auth

first = getpass("New KAIROVA password: ")
if first != getpass("Repeat it: "):
    raise SystemExit("Passwords do not match")
try:
    auth.set_password(first)
except ValueError as error:
    raise SystemExit(str(error))
print("Password saved")
