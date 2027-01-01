from fastapi import HTTPException
from sqlalchemy import select

from .access import project_of, require, scoped
from .audit import log_event
from .models import Bug, BugComment, ProjectMembership, User
from .schemas import BugAssignmentInput, BugCommentInput
from .services import commit, find


def comments(db, bug_key):
    find(db, Bug, bug_key)
    return db.scalars(scoped(db, BugComment).where(BugComment.bug_id == bug_key)
                      .order_by(BugComment.created_at, BugComment.id)).all()


def add_comment(db, bug_key, data: BugCommentInput):
    bug = find(db, Bug, bug_key)
    row = BugComment(bug_id=bug.id, author_id=db.info["actor"].id, content=data.content)
    db.add(row)
    commit(db)
    return row


def assign(db, bug_key, data: BugAssignmentInput):
    require(db, "ADMIN", "QA_LEAD")
    bug = find(db, Bug, bug_key)
    old = bug.assigned_to_id
    if data.user_id is None:
        if old is None:
            raise HTTPException(409, "Bug is not assigned")
        action = "unassign"
        bug.assigned_to_id = None
        bug.assigned_by_id = db.info["actor"].id
        bug.assigned_at = None
    else:
        user = db.get(User, data.user_id)
        if not user or not user.is_active or user.role != "TESTER":
            raise HTTPException(409, "Assignment requires an active project Tester")
        if not db.scalar(select(ProjectMembership.id).where(
                ProjectMembership.project_id == project_of(db, bug),
                ProjectMembership.user_id == user.id)):
            raise HTTPException(409, "Tester is not a member of this project")
        action = "assign" if old is None else "reassign"
        bug.assigned_to_id = user.id
        bug.assigned_by_id = db.info["actor"].id
        from .models import utc_now
        bug.assigned_at = utc_now()
    db.add(bug)
    log_event(db, db.info["actor"].id, action, "bug", bug.id, project_of(db, bug),
              {"from_user_id": old, "to_user_id": bug.assigned_to_id})
    db.commit()
    db.refresh(bug)
    return bug
