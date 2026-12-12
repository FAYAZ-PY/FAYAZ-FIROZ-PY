from app.models.project import ProjectMember


def test_project_member_uses_composite_key_and_parent_foreign_keys():
    table = ProjectMember.__table__

    assert {column.name for column in table.primary_key.columns} == {
        "project_id",
        "user_id",
    }
    assert {
        foreign_key.target_fullname
        for column in table.columns
        for foreign_key in column.foreign_keys
    } == {"projects.id", "users.id"}
