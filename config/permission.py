from accounts.models import User
ALL_USERS = (User.Role.values)
MANAGEMENT = (User.Role.MASTER,)
ADMIN = (User.Role.MASTER,)  # nanti tambah User.Role.ADMIN
CASHIER = (User.Role.MASTER, User.Role.KASIR)
