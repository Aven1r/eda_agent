from typing import List

from telegram import KeyboardButton

BUTTON_MY_TABLES = "My tables"
BUTTON_BACK = "Back"
BUTTON_UPLOAD = "Upload CSV"
BUTTON_TABLE_DESC = "Table description"
BUTTON_PLOT_DATA = "Plot data"
BUTTON_GENERATE_DESC = "Generate description"

(
    STATE_MAIN,
    STATE_TABLES,
    STATE_TABLE_ACTION,
    STATE_DESCRIPTION,
    STATE_QUERY,
    STATE_UPLOAD,
) = range(6)


def main_keyboard() -> List[List[KeyboardButton]]:
    return [[KeyboardButton(BUTTON_MY_TABLES)]]


def tables_keyboard() -> List[List[KeyboardButton]]:
    return [[KeyboardButton(BUTTON_BACK), KeyboardButton(BUTTON_UPLOAD)]]


def table_action_keyboard() -> List[List[KeyboardButton]]:
    return [
        [KeyboardButton(BUTTON_TABLE_DESC), KeyboardButton(BUTTON_PLOT_DATA)],
        [KeyboardButton(BUTTON_BACK)],
    ]


def description_keyboard() -> List[List[KeyboardButton]]:
    return [[KeyboardButton(BUTTON_GENERATE_DESC), KeyboardButton(BUTTON_BACK)]]


def query_keyboard() -> List[List[KeyboardButton]]:
    return [[KeyboardButton(BUTTON_BACK)]]


def chunk_message(text: str, max_length: int = 3500) -> List[str]:
    return [text[i : i + max_length] for i in range(0, len(text), max_length)]
