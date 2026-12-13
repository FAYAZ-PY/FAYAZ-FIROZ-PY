import uuid
from datetime import timezone

from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session

from app.models.interaction import Attachment, Comment
from app.models.project import Project
from app.models.sprint import Sprint, WorkflowState
from app.models.user import User
from app.models.work_item import WorkItem


def test_work_item_exposes_persisted_comments_and_attachments():
    engine = create_engine("sqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Project.__table__.create(engine)
    User.__table__.create(engine)
    Sprint.__table__.create(engine)
    WorkflowState.__table__.create(engine)
    WorkItem.__table__.create(engine)
    Comment.__table__.create(engine)
    Attachment.__table__.create(engine)

    with Session(engine) as session:
        project = Project(name="Example Project", key="EXAMPLE")
        author = User(
            email="author@example.com",
            password_hash="hash",
            full_name="Author",
        )
        session.add_all([project, author])
        session.flush()

        status = WorkflowState(project_id=project.id, name="To Do")
        session.add(status)
        session.flush()

        work_item = WorkItem(
            project_id=project.id,
            ticket_key="EXAMPLE-1",
            title="Example story",
            status_id=status.id,
            reporter_id=author.id,
        )
        session.add(work_item)
        session.flush()

        comment = Comment(
            work_item_id=work_item.id,
            author_id=author.id,
            body="A work-item comment",
        )
        attachment = Attachment(
            work_item_id=work_item.id,
            uploaded_by_id=author.id,
            file_name="design.pdf",
            s3_url="s3://example/design.pdf",
            file_size_bytes=1024,
            mime_type="application/pdf",
        )
        session.add_all([comment, attachment])
        session.commit()

        assert isinstance(comment.id, uuid.UUID)
        assert isinstance(attachment.id, uuid.UUID)

        session.expire(work_item, ["comments", "attachments"])
        assert work_item.comments == [comment]
        assert work_item.attachments == [attachment]

    engine.dispose()


def test_comment_fields_and_work_item_delete_cascade():
    engine = create_engine("sqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Project.__table__.create(engine)
    User.__table__.create(engine)
    Sprint.__table__.create(engine)
    WorkflowState.__table__.create(engine)
    WorkItem.__table__.create(engine)
    Comment.__table__.create(engine)

    with Session(engine) as session:
        project = Project(name="Example Project", key="EXAMPLE")
        author = User(
            email="author@example.com",
            password_hash="hash",
            full_name="Author",
        )
        session.add_all([project, author])
        session.flush()

        status = WorkflowState(project_id=project.id, name="To Do")
        session.add(status)
        session.flush()

        work_item = WorkItem(
            project_id=project.id,
            ticket_key="EXAMPLE-1",
            title="Example story",
            status_id=status.id,
            reporter_id=author.id,
        )
        session.add(work_item)
        session.flush()

        comment = Comment(
            work_item_id=work_item.id,
            author_id=author.id,
            body="A work-item comment",
        )
        session.add(comment)
        session.commit()

        assert isinstance(comment.id, uuid.UUID)
        assert comment.work_item_id == work_item.id
        assert comment.author_id == author.id
        assert comment.body == "A work-item comment"
        assert comment.created_at is not None
        comment_id = comment.id

        session.delete(work_item)
        session.commit()
        assert session.scalar(select(Comment.id).where(Comment.id == comment_id)) is None

    columns = Comment.__table__.c
    for column_name, target in (
        ("work_item_id", "work_items.id"),
        ("author_id", "users.id"),
    ):
        column = columns[column_name]
        assert column.nullable is False
        assert {
            foreign_key.target_fullname for foreign_key in column.foreign_keys
        } == {target}

    assert columns.body.nullable is False
    assert columns.created_at.type.timezone is True
    assert columns.created_at.default.arg(None).tzinfo is timezone.utc
    assert (
        next(iter(columns.work_item_id.foreign_keys)).ondelete == "CASCADE"
    )

    engine.dispose()


def test_comments_have_work_item_lookup_index():
    indexes = {
        index.name: [column.name for column in index.columns]
        for index in Comment.__table__.indexes
    }

    assert indexes["ix_comments_work_item_id"] == ["work_item_id"]
