import uuid

from sqlalchemy import create_engine, event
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
