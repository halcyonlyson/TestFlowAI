from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Label = Annotated[str, Field(min_length=1, max_length=200)]


class Payload(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", from_attributes=True)
    description: str = Field(default="", max_length=10000)


class ProjectInput(Payload):
    name: Label


class ProjectOutput(ProjectInput):
    id: int


class RequirementInput(Payload):
    project_id: int = Field(strict=True, gt=0, le=2**63 - 1)
    title: Label


class RequirementOutput(RequirementInput):
    id: int


Step = Annotated[str, Field(min_length=1, max_length=500)]


class CaseContent(Payload):
    title: Label
    description: str = Field(max_length=2000)
    preconditions: str = Field(max_length=2000)
    test_steps: list[Step] = Field(min_length=1, max_length=20)
    expected_result: str = Field(min_length=1, max_length=2000)
    priority: Literal["LOW", "MEDIUM", "HIGH"]
    test_type: Label


class CaseInput(CaseContent):
    requirement_id: int = Field(strict=True, gt=0, le=2**63 - 1)


class CaseOutput(CaseInput):
    id: int
    source: Literal["MANUAL", "AI"]
    review_status: Literal["DRAFT", "APPROVED", "REJECTED"]
    reviewed_by_id: int | None = None
    reviewed_by: str | None = None


class GenerateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    count: int = Field(default=1, strict=True, ge=1, le=5)


class GeneratedBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cases: list[CaseContent] = Field(min_length=1, max_length=5)


ParentId = Annotated[int, Field(strict=True, gt=0, le=2**63 - 1)]
ResultText = Annotated[str, Field(min_length=1, max_length=2000)]
BugStatus = Literal["OPEN", "IN_PROGRESS", "RESOLVED", "CLOSED", "REOPENED"]


class ExecutionInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, from_attributes=True)
    test_case_id: ParentId
    result: Literal["PASS", "FAIL", "BLOCKED"]
    actual_result: ResultText
    notes: str = Field(default="", max_length=2000)


class ExecutionOutput(ExecutionInput):
    id: int
    executed_at: datetime
    snapshot: CaseOutput
    requirement_revision: int
    api_result: dict | None = None
    executed_by_id: int | None = None
    executed_by: str | None = None


class BugInput(Payload):
    execution_id: ParentId
    title: Label
    description: ResultText
    steps_to_reproduce: list[Step] = Field(min_length=1, max_length=20)
    expected_result: ResultText
    actual_result: ResultText
    severity: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    priority: Literal["LOW", "MEDIUM", "HIGH"]


class BugOutput(BugInput):
    id: int
    status: BugStatus
    created_at: datetime
    updated_at: datetime
    assigned_to_id: int | None = None
    assigned_to: str | None = None
    assigned_by_id: int | None = None
    assigned_by: str | None = None
    assigned_at: datetime | None = None


class BugCommentInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    content: str = Field(min_length=1, max_length=2000)


class BugCommentOutput(BugCommentInput):
    model_config = ConfigDict(from_attributes=True)
    id: int
    bug_id: int
    author_id: int
    author_username: str | None = None
    created_at: datetime


class BugAssignmentInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    user_id: ParentId | None = None


class StatusChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: BugStatus


class EvidenceOutput(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    bug_id: int
    original_filename: str
    media_type: str
    size_bytes: int
    sha256: str
    uploaded_by_id: int
    uploaded_by: str | None = None
    uploaded_at: datetime


class SuiteInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    project_id: ParentId
    name: Label
    description: str = Field(default="", max_length=2000)


class SuiteOutput(SuiteInput):
    id: int
    created_by_id: int
    created_at: datetime
    updated_at: datetime
    case_ids: list[int] = []


class SuiteCaseInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    test_case_id: ParentId


class RunInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    project_id: ParentId
    name: Label
    suite_id: ParentId | None = None
    environment_id: ParentId | None = None
    test_case_ids: list[ParentId] = Field(default_factory=list, max_length=500)


class RunCaseOutput(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    test_case_id: int
    snapshot: CaseOutput
    result: Literal["NOT_RUN", "PASS", "FAIL", "BLOCKED"]
    execution_id: int | None = None
    recorded_by_id: int | None = None
    recorded_at: datetime | None = None
    assigned_to_id: int | None = None
    assigned_to: str | None = None
    assigned_by_id: int | None = None
    assigned_at: datetime | None = None


class RunOutput(BaseModel):
    id: int
    project_id: int
    suite_id: int | None = None
    environment_id: int | None = None
    environment_snapshot: dict | None = None
    name: str
    status: Literal["PLANNED", "RUNNING", "COMPLETED", "CANCELLED"]
    created_by_id: int
    created_at: datetime
    updated_at: datetime
    cases: list[RunCaseOutput] = []


class RunStatusChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["PLANNED", "RUNNING", "COMPLETED", "CANCELLED"]


class RunResultInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    result: Literal["PASS", "FAIL", "BLOCKED"]
    actual_result: ResultText
    notes: str = Field(default="", max_length=2000)


class EnvironmentInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    project_id: ParentId
    name: Label
    kind: Literal["DEV", "TEST", "STAGING", "PROD"]
    base_url: str = Field(min_length=8, max_length=255)
    version: Label
    active: bool = True
    description: str = Field(default="", max_length=2000)


class EnvironmentOutput(EnvironmentInput):
    id: int
    created_by_id: int
    created_at: datetime
    updated_at: datetime


class EnvironmentActiveChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    active: bool


class AssignmentInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    user_id: ParentId | None = None
