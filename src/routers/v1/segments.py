from fastapi import APIRouter, status

from src.configurations.settings import settings

settings.export_to_env()

# from src.schemas.input import GenerateSegmentRequest
# from src.schemas.logging import LogEntry, MetadataResponse
# from src.schemas.response import GenerateSegmentResponse, generate_responses
from src.services.llm import llm

# from src.services.segments import GenerateSegments
# from src.utils.exceptions import CustomHTTPException
from src.utils.logging import logger

ml_router = APIRouter(tags=["ML"], prefix="/llm")

# segment_generator = GenerateSegments(llm)


@ml_router.post(
    "/generate",
    status_code=status.HTTP_200_OK,
    # responses=generate_responses,
    # response_model=GenerateSegmentResponse,
)
async def generate_segment(request: str):
    """
    Генерация сегментов по пользовательскому запросу и платформе

    Args:
        Запрос содержащий attributeSchema (web, app) и вопрос пользователя

    Returns:
        Массив условий (conditions)
    """
    return True
    # try:
    #     segments = await segment_generator.generate(request)
    #     if segments == [[]]:
    #         segments = []
    #     return GenerateSegmentResponse(segments)
    # except CustomHTTPException as e:
    #     log_entry = LogEntry(
    #         request=request,
    #         response_metadata=MetadataResponse(
    #             status_code=e.status_code, message=str(e.message)
    #         ),
    #     )
    #     logger.error(log_entry.model_dump_json())
    #     raise e
    # except Exception as e:
    #     log_entry = LogEntry(
    #         request=request,
    #         response_metadata=MetadataResponse(status_code=500, message=str(e)),
    #     )
    #     logger.error(log_entry.model_dump_json())
    #     raise CustomHTTPException(
    #         status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
    #         message="/generate endpoint server error",
    #     )
