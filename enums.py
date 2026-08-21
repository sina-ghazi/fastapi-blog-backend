from enum import Enum


class Role(str, Enum):
    author = "author"
    admin = "admin"