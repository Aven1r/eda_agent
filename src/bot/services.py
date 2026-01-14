import base64

from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    Update,
)

from src.bot.api import EdaApiClient
from src.bot.keyboard import (
    chunk_message,
    description_keyboard,
    main_keyboard,
    query_keyboard,
    table_action_keyboard,
    tables_keyboard,
)
from src.utils.logging import logger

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


async def start(update: Update, context) -> int:
    await update.message.reply_text(
        "Welcome to the data assistant. Choose an option:",
        reply_markup=ReplyKeyboardMarkup(main_keyboard(), resize_keyboard=True),
    )
    return STATE_MAIN


async def show_tables(update: Update, context) -> int:
    user_id = update.effective_user.id
    api: EdaApiClient = context.application.bot_data["api_client"]
    try:
        datasets = await api.list_datasets(user_id)
    except Exception as exc:
        logger.warning(f"Failed to load datasets: {exc}")
        await update.message.reply_text(
            "Unable to load your tables right now.",
            reply_markup=ReplyKeyboardMarkup(tables_keyboard(), resize_keyboard=True),
        )
        return STATE_TABLES

    if not datasets:
        await update.message.reply_text(
            "No tables found. Upload a CSV to get started.",
            reply_markup=ReplyKeyboardMarkup(tables_keyboard(), resize_keyboard=True),
        )
        return STATE_TABLES

    inline_keyboard = [
        [
            InlineKeyboardButton(
                text=f"{dataset.filename} ({dataset.row_count} rows)",
                callback_data=f"table:{dataset.dataset_id}:{dataset.filename}",
            )
        ]
        for dataset in datasets
    ]
    await update.message.reply_text(
        "Your tables:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard),
    )
    await update.message.reply_text(
        "Use the buttons below to go back or upload another CSV.",
        reply_markup=ReplyKeyboardMarkup(tables_keyboard(), resize_keyboard=True),
    )
    return STATE_TABLES


async def handle_table_selection(update: Update, context) -> int:
    query = update.callback_query
    await query.answer()
    _, dataset_id, filename = query.data.split(":", 2)
    context.user_data["dataset_id"] = int(dataset_id)
    context.user_data["dataset_name"] = filename
    await query.message.reply_text(
        f"Selected table: {filename}",
        reply_markup=ReplyKeyboardMarkup(table_action_keyboard(), resize_keyboard=True),
    )
    return STATE_TABLE_ACTION


async def handle_back(update: Update, context) -> int:
    await update.message.reply_text(
        "Back to main menu.",
        reply_markup=ReplyKeyboardMarkup(main_keyboard(), resize_keyboard=True),
    )
    return STATE_MAIN


async def handle_table_action(update: Update, context) -> int:
    text = update.message.text
    if text == BUTTON_TABLE_DESC:
        dataset_name = context.user_data.get("dataset_name", "")
        await update.message.reply_text(
            f"Table description for {dataset_name}.",
            reply_markup=ReplyKeyboardMarkup(
                description_keyboard(), resize_keyboard=True
            ),
        )
        return STATE_DESCRIPTION
    if text == BUTTON_PLOT_DATA:
        await update.message.reply_text(
            "Send a question about this table (e.g., 'plot sales by month').",
            reply_markup=ReplyKeyboardMarkup(query_keyboard(), resize_keyboard=True),
        )
        return STATE_QUERY
    if text == BUTTON_BACK:
        return await show_tables(update, context)
    return STATE_TABLE_ACTION


async def handle_generate_description(update: Update, context) -> int:
    if update.message.text == BUTTON_BACK:
        await update.message.reply_text(
            "Back to table actions.",
            reply_markup=ReplyKeyboardMarkup(
                table_action_keyboard(), resize_keyboard=True
            ),
        )
        return STATE_TABLE_ACTION

    dataset_id = context.user_data.get("dataset_id")
    if not dataset_id:
        await update.message.reply_text(
            "Please select a table first.",
            reply_markup=ReplyKeyboardMarkup(tables_keyboard(), resize_keyboard=True),
        )
        return STATE_TABLES

    api: EdaApiClient = context.application.bot_data["api_client"]
    try:
        response = await api.describe_dataset(update.effective_user.id, dataset_id)
    except Exception as exc:
        logger.warning(f"Failed to describe dataset: {exc}")
        await update.message.reply_text(
            "Unable to generate the description right now.",
            reply_markup=ReplyKeyboardMarkup(
                description_keyboard(), resize_keyboard=True
            ),
        )
        return STATE_DESCRIPTION

    columns = response.get("columns", [])
    if not columns:
        await update.message.reply_text(
            "No columns found.",
            reply_markup=ReplyKeyboardMarkup(
                description_keyboard(), resize_keyboard=True
            ),
        )
        return STATE_DESCRIPTION

    description_lines = ["Column descriptions:"]
    for column in columns:
        description_lines.append(
            f"• {column['name']} ({column['inferred_type']}): {column['description']}"
        )
    message = "\n".join(description_lines)
    for chunk in chunk_message(message):
        await update.message.reply_text(chunk)

    return STATE_DESCRIPTION


async def handle_query(update: Update, context) -> int:
    if update.message.text == BUTTON_BACK:
        await update.message.reply_text(
            "Back to table actions.",
            reply_markup=ReplyKeyboardMarkup(
                table_action_keyboard(), resize_keyboard=True
            ),
        )
        return STATE_TABLE_ACTION

    dataset_id = context.user_data.get("dataset_id")
    if not dataset_id:
        await update.message.reply_text(
            "Please select a table first.",
            reply_markup=ReplyKeyboardMarkup(tables_keyboard(), resize_keyboard=True),
        )
        return STATE_TABLES

    api: EdaApiClient = context.application.bot_data["api_client"]
    try:
        response = await api.query_dataset(
            update.effective_user.id, dataset_id, update.message.text
        )
    except Exception as exc:
        logger.warning(f"Failed to query dataset: {exc}")
        await update.message.reply_text(
            "Unable to run that query right now.",
            reply_markup=ReplyKeyboardMarkup(query_keyboard(), resize_keyboard=True),
        )
        return STATE_QUERY

    if response.get("status") != "answer":
        reason = response.get("decline_reason", "Question was declined.")
        await update.message.reply_text(reason)
        return STATE_QUERY

    answer = response.get("answer_text", "Analysis complete.")
    await update.message.reply_text(answer)

    plot_base64 = response.get("plot_base64")
    if plot_base64:
        image_bytes = base64.b64decode(plot_base64)
        await update.message.reply_photo(image_bytes)

    return STATE_QUERY


async def prompt_upload(update: Update, context) -> int:
    await update.message.reply_text(
        "Send a CSV file to upload.",
        reply_markup=ReplyKeyboardMarkup(query_keyboard(), resize_keyboard=True),
    )
    return STATE_UPLOAD


async def handle_upload(update: Update, context) -> int:
    if update.message.text == BUTTON_BACK:
        await update.message.reply_text(
            "Back to main menu.",
            reply_markup=ReplyKeyboardMarkup(main_keyboard(), resize_keyboard=True),
        )
        return STATE_MAIN

    document = update.message.document
    if not document:
        await update.message.reply_text(
            "Please send a CSV document.",
            reply_markup=ReplyKeyboardMarkup(query_keyboard(), resize_keyboard=True),
        )
        return STATE_UPLOAD

    api: EdaApiClient = context.application.bot_data["api_client"]
    file = await document.get_file()
    file_bytes = await file.download_as_bytearray()
    try:
        response = await api.upload_dataset(
            update.effective_user.id,
            document.file_name or "dataset.csv",
            bytes(file_bytes),
        )
    except Exception as exc:
        logger.warning(f"Failed to upload dataset: {exc}")
        await update.message.reply_text(
            "Upload failed. Please try again.",
            reply_markup=ReplyKeyboardMarkup(query_keyboard(), resize_keyboard=True),
        )
        return STATE_UPLOAD

    await update.message.reply_text(
        f"Uploaded {response.get('filename')} with {response.get('row_count')} rows.",
        reply_markup=ReplyKeyboardMarkup(main_keyboard(), resize_keyboard=True),
    )
    return STATE_MAIN


async def cancel(update: Update, context) -> int:
    await update.message.reply_text(
        "Cancelled.",
        reply_markup=ReplyKeyboardMarkup(main_keyboard(), resize_keyboard=True),
    )
    return STATE_MAIN
