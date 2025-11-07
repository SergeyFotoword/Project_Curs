from flask import Blueprint, request, jsonify
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from src.core.db import db
from src.models import Category, Poll
from src.dtos.questions import CategoryCreateRequest, CategoryResponse

categories_bp = Blueprint("categories", __name__, url_prefix="/categories")


@categories_bp.route("/", methods=["GET"])
def list_categories():
    items = Category.query.all()
    data = [CategoryResponse.model_validate(i).model_dump() for i in items]
    return jsonify(data), 200


@categories_bp.route("/", methods=["POST"])
def create_category():
    try:
        payload = CategoryCreateRequest.model_validate(request.get_json())
    except ValidationError as e:
        return jsonify({"detail": e.errors()}), 422

    try:
        item = Category(name=payload.name)
        db.session.add(item)
        db.session.commit()
        return jsonify(CategoryResponse.model_validate(item).model_dump()), 201
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"detail": str(e)}), 500


@categories_bp.route("/<int:category_id>", methods=["PUT"])
def update_category(category_id: int):
    try:
        payload = CategoryCreateRequest.model_validate(request.get_json())
    except ValidationError as e:
        return jsonify({"detail": e.errors()}), 422

    item = Category.query.get(category_id)
    if not item:
        return jsonify({"detail": "Category not found"}), 404

    try:
        item.name = payload.name
        db.session.commit()
        return jsonify(CategoryResponse.model_validate(item).model_dump()), 200
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"detail": str(e)}), 500


@categories_bp.route("/<int:category_id>", methods=["DELETE"])
def delete_category(category_id: int):
    item = Category.query.get(category_id)
    if not item:
        return jsonify({"detail": "Category not found"}), 404

    #Не удалять, если есть связанные опросы!
    has_polls = db.session.query(Poll.id).filter(Poll.category_id == category_id).first()
    if has_polls:
        return jsonify({"detail": "Category has related polls. Reassign or delete polls first."}), 409

    try:
        db.session.delete(item)
        db.session.commit()
        return "", 204
    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({"detail": str(e)}), 500