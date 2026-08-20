class SameEmailError(Exception):
    def __init__(self, message: str = "New email must be different from current email"):
        self.message = message
        super().__init__(message)

class EmailAlreadyExistsError(Exception):
    def __init__(self, message: str = "This email already exists"):
        self.message = message
        super().__init__(message)

class AuthorNotFoundError(Exception):
    def __init__(self, message: str = "Author not found"):
        self.message = message
        super().__init__(message)

class AuthorHasPostsError(Exception):
    def __init__(self, message: str = "Cannot delete an author with posts"):
        self.message = message
        super().__init__(message)

class PostNotFoundError(Exception):
    def __init__(self, message: str = "Post not found"):
        self.message = message
        super().__init__(message)

class CommentNotFoundError(Exception):
    def __init__(self, message: str = "Comment not found"):
        self.message = message
        super().__init__(message)