from flask import Blueprint, request, jsonify
from typing import Any

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import joinedload

from src.dtos.questions import PollCreateRequest, PollResponse
from src.models import Poll, PollOption, Category
from src.core.db import db

from src.dtos.questions import (
    PollCreateRequest,
    PollResponse,
)
from src.dtos.questions import PollOptionCreateRequest
from src.models import(
    Poll,
    PollOption,
    Category,
)
from src.core.db import db

questions_bp = Blueprint("questions", __name__, url_prefix='/questions')


# CRUD (Questions)

# R
@questions_bp.route('', methods=["GET"])
def list_of_questions() -> list[dict[str, Any]]:
    polls = (
        Poll.query
        .options(joinedload(Poll.category), joinedload(Poll.options))
        .all()
    )

    result = [PollResponse.model_validate(poll).model_dump() for poll in polls]
    return result, 200


# C
@questions_bp.route('/create', methods=["POST"])
def create_new_question():
    try:
        raw_data: dict[str, Any] = request.get_json()

        if not raw_data:
            return jsonify(
                {
                    "error": "Validation Error",
                    "message": "Сырых даных не обнаружено"
                }
            ), 400  # BAD REQUEST

        poll_data = PollCreateRequest.model_validate(raw_data)

        options_data = poll_data.options
        poll_dict: dict[str, Any] = poll_data.model_dump(exclude={'options'})

        poll: Poll = Poll(**poll_dict)

        db.session.add(poll)
        db.session.flush()

        for opt in options_data:  # type: PollOptionCreateRequest
            option: PollOption = PollOption(
                poll_id=poll.id,
                text=opt.text
            )

            poll.options.append(option)

        db.session.commit()

        db.session.refresh(poll)

        poll_response: dict[str, Any] = (
            PollResponse
            .model_validate(poll)
            .model_dump()
        )

        return jsonify(
            poll_response
        ), 201

    except ValidationError as exc:
        return jsonify(
            {
                "error": "Validation Error",
                "message": exc.errors()
            }
        ), 400  # BAD REQUEST
    except SQLAlchemyError as exc:
        db.session.rollback()
        return jsonify(
            {
                "error": "DATABASE Error",
                "message": str(exc)
            }
        ), 400  # BAD REQUEST
    except Exception as exc:
        return jsonify(
            {
                "error": "Unexpected Error",
                "message": str(exc)
            }
        ), 500  # BAD REQUEST


# R
@questions_bp.route('/<int:question_id>', methods=["GET"])
def get_question_by_id(question_id: int) -> tuple[dict[str, Any], int]:

    poll = (
        Poll.query
        .options(joinedload(Poll.category), joinedload(Poll.options))
        .filter_by(id=question_id)
        .first()
    )

    if not poll:
        return {"detail": "Question not found"}, 404

    data = PollResponse.model_validate(poll).model_dump()
    return data, 200


# U
@questions_bp.route('/<int:question_id>/update', methods=["PUT", "PATCH"])
def update_question(question_id: int) -> str:
    return f"Question with ID {question_id} was updated. Congrats!"


# D
@questions_bp.route('/<int:question_id>/delete', methods=["DELETE"])
def delete_question(question_id: int) -> str:
    return f"Question with ID {question_id} was deleted successfully. Congrats!"

# CRUD (Questions)
@questions_bp.route('', methods=["POST"])
def create_question() -> tuple[dict[str, Any], int]:
    """
    Создание нового вопроса (опроса) с привязкой к категории
    """
    try:
        data = PollCreateRequest.model_validate(request.get_json())
    except ValidationError as e:
        return {"detail": e.errors()}, 422

    # Проверяем категорию
    category = Category.query.get(data.category_id)
    if not category:
        return {"detail": "Category not found"}, 404

    try:
        poll = Poll(
            title=data.title,
            description=data.description,
            start_date=data.start_date,
            end_date=data.end_date,
            is_active=data.is_active,
            is_anonymous=data.is_anonymous,
            category_id=data.category_id,
        )
        db.session.add(poll)
        db.session.flush()  # poll.id уже доступен

        for opt in data.options:
            db.session.add(PollOption(poll_id=poll.id, text=opt.text))

        db.session.commit()
        db.session.refresh(poll)
        return PollResponse.model_validate(poll).model_dump(), 201

    except SQLAlchemyError as e:
        db.session.rollback()
        return {"detail": str(e)}, 500