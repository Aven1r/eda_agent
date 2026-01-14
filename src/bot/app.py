from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ConversationHandler,
    MessageHandler,
    filters,
)

from src.bot.api import EdaApiClient
from src.bot.services import (
    cancel,
    handle_back,
    handle_generate_description,
    handle_query,
    handle_table_action,
    handle_table_selection,
    handle_upload,
    prompt_upload,
    show_tables,
    start,
)
from src.configurations.settings import settings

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


def build_application() -> Application:
    if not settings.TELEGRAM_BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is required to start the bot.")

    application = Application.builder().token(settings.TELEGRAM_BOT_TOKEN).build()
    application.bot_data["api_client"] = EdaApiClient(settings.EDA_API_BASE_URL)

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            STATE_MAIN: [
                MessageHandler(filters.Regex(f"^{BUTTON_MY_TABLES}$"), show_tables),
                MessageHandler(filters.Regex(f"^{BUTTON_UPLOAD}$"), prompt_upload),
            ],
            STATE_TABLES: [
                CallbackQueryHandler(handle_table_selection, pattern=r"^table:"),
                MessageHandler(filters.Regex(f"^{BUTTON_BACK}$"), handle_back),
                MessageHandler(filters.Regex(f"^{BUTTON_UPLOAD}$"), prompt_upload),
            ],
            STATE_TABLE_ACTION: [
                MessageHandler(
                    filters.Regex(
                        f"^({BUTTON_TABLE_DESC}|{BUTTON_PLOT_DATA}|{BUTTON_BACK})$"
                    ),
                    handle_table_action,
                )
            ],
            STATE_DESCRIPTION: [
                MessageHandler(
                    filters.Regex(f"^({BUTTON_GENERATE_DESC}|{BUTTON_BACK})$"),
                    handle_generate_description,
                )
            ],
            STATE_QUERY: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_query)
            ],
            STATE_UPLOAD: [
                MessageHandler(filters.Document.ALL, handle_upload),
                MessageHandler(filters.Regex(f"^{BUTTON_BACK}$"), handle_upload),
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        allow_reentry=True,
    )

    application.add_handler(conv_handler)
    return application
