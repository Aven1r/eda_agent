from enum import Enum


class ColumnType(str, Enum):
    NUMBER = "number"
    CATEGORY = "category"
    DATE = "date"
    TEXT = "text"


class QueryStatus(str, Enum):
    SUCCESS = "success"
    NEED_CLARIFICATION = "need_clarification"
    ERROR = "error"
