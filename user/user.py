class User:
    """The logged-in account. id is the user_id of all entries, role is 'member' or 'admin'."""
    def __init__(self, id:int, email:str, role:str, session_id:int):
        self.id = id
        self.email = email
        self.role = role
        self.session_id = session_id
