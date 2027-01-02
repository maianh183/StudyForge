"""Single-process generation. Reserve each external attempt before releasing the DB connection."""

import hashlib
import re
import json
import time
from datetime import datetime, timezone
from threading import Lock
from typing import Literal, Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select, func, inspect, update
from sqlalchemy.orm import Session

from app.ai.contracts import ProviderError, ProviderErrorCategory as E, TaskCategory as Task
from app.ai.providers import MockAIProvider, OpenAIProvider, GeminiProvider, failure
from app.ai.router import AIProviderRouter, ProviderRoute
from app.core.config import get_settings
from app.db import get_db
from app.models import GenerationJob as Job, AIPolicy, Usage

Provider = Literal["openai", "gemini", "mock"]
External = Literal["openai", "gemini"]
Name = Annotated[str, Field(pattern=r"^([a-zA-Z0-9][a-zA-Z0-9_.-]{0,99})?$")]
router = APIRouter(prefix="/api/ai")
slot = Lock()
cooldowns = {}


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, strict=True)


class Policy(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    primary_provider: Provider = "mock"
    fallback_providers: list[Provider] = Field(default_factory=list, max_length=3)
    task_routes: dict[Task, Provider] = {}
    enabled: list[External] = []
    models: dict[External, Name] = {"openai": "", "gemini": ""}
    allow_paid_fallback: bool = False
    max_retries: int = Field(default=1, ge=0, le=3)
    request_timeout_seconds: int = Field(default=30, ge=2, le=120)
    context_limit: int = Field(default=32000, ge=2048, le=250000)
    output_limit: int = Field(default=4096, ge=128, le=32000)
    request_limit: int = Field(default=0, ge=0, le=100000)
    usd_limit: float = Field(default=0, ge=0, le=100000)
    rates: dict[External, Annotated[float, Field(gt=0, le=100000)]] = {}

    @model_validator(mode="after")
    def valid(self):
        if set(self.models) != {"openai", "gemini"} or self.context_limit <= self.output_limit or any(v.startswith(("sk-", "AIza")) for v in self.models.values()):
            raise ValueError("Check model identifiers and context limit")
        return self


class Consent(Strict):
    provider: Provider | None = None
    authorize: list[External] = []
    regenerate: bool = False


def policy(db):
    cfg = get_settings()
    if inspect(db.get_bind()).has_table("ai_policy") and (row := db.get(AIPolicy, 1)):
        return Policy.model_validate(row.data)
    return Policy(
        primary_provider=cfg.ai_primary_provider,
        fallback_providers=cfg.fallback_providers,
        allow_paid_fallback=cfg.ai_allow_paid_fallback,
        max_retries=cfg.ai_max_retries,
        request_timeout_seconds=cfg.ai_request_timeout_seconds,
        models={"openai": cfg.openai_model, "gemini": cfg.gemini_model},
    )


def routing(p):
    env = get_settings()
    providers = {"mock": MockAIProvider()}
    for cls, key in ((OpenAIProvider, env.openai_api_key), (GeminiProvider, env.gemini_api_key)):
        providers[cls.name] = cls(key, p.models[cls.name], cls.name in p.enabled, p.request_timeout_seconds, p.output_limit)
    r = AIProviderRouter(providers, primary=p.primary_provider, fallbacks=p.fallback_providers, allow_paid_fallback=p.allow_paid_fallback, max_retries=p.max_retries)
    for task, name in p.task_routes.items():
        r.configure_task(task, ProviderRoute(name))
    r.cooldowns = cooldowns
    return r


def totals(db):
    return db.execute(select(func.count(Usage.id), func.coalesce(func.sum(Usage.reserved), 0)).where(Usage.external)).one()


@router.get("/providers")
def statuses(db: Session = Depends(get_db)):
    items = []
    for provider in routing(policy(db)).providers.values():
        s = provider.status()
        if cooldowns.get(provider.name, 0) > time.monotonic():
            s.operational = s.available = False
            s.temporarily_unavailable = True
            s.detail = "Cooling down"
        items.append(s)
    return items


@router.get("/settings")
def settings(db: Session = Depends(get_db)):
    count, amount = totals(db)
    return dict(**policy(db).model_dump(), providers=statuses(db), requests=count, reserved=amount, tasks=list(Task))


@router.put("/settings")
def save(body: Policy, db: Session = Depends(get_db)):
    db.merge(AIPolicy(id=1, data=body.model_dump(mode="json")))
    db.commit()
    return settings(db)


@router.get("/usage")
def usage(db: Session = Depends(get_db)):
    return [dict(**u.data, job_id=u.job_id, created_at=u.created_at, reserved=u.reserved) for u in db.scalars(select(Usage).order_by(Usage.id.desc()).limit(100))]


ACTIVE = ("PENDING", "RUNNING")
DONE = ("COMPLETED", "COMPLETED_WITH_WARNINGS")


def now():
    return datetime.now(timezone.utc)


def recover(db):
    inspector = inspect(db.get_bind())
    if inspector.has_table("generation_usage"):
        db.execute(update(Job).where(Job.status.in_(ACTIVE), Job.fingerprint.is_not(None)).values(status="INTERRUPTED", stage="Retry from original action", completed_at=now()))
        for row in db.scalars(select(Usage).where(Usage.data["status"].as_string() == "RUNNING")):
            row.data = {**row.data, "status": "INTERRUPTED"}
        db.commit()


@router.get("/jobs")
def jobs(db: Session = Depends(get_db)):
    return [
        {k: v for k, v in vars(j).items() if not k.startswith("_") and k not in ("output", "input_summary")}
        for j in db.scalars(select(Job).order_by(Job.created_at.desc()).limit(30))
    ]


@router.post("/jobs/{jid}/cancel")
def cancel(jid: str, db: Session = Depends(get_db)):
    if not db.execute(update(Job).where(Job.id == jid, Job.status.in_(ACTIVE)).values(status="CANCELLED", stage="Cancelled", completed_at=now())).rowcount:
        raise HTTPException(409, "Job is no longer active")
    db.commit()
    return {"status": "CANCELLED"}


def check_active(db, job):
    db.refresh(job)
    if job.status == "CANCELLED":
        raise HTTPException(409, "Cancelled. In-flight usage may still be billed.")


def generate(db, task, data, schema, options, related, validate=lambda x: None, probe=False):
    if not slot.acquire(blocking=False):
        raise HTTPException(409, "Generation busy. Retry when the current job finishes.")
    try:
        return execute(db, task, data, schema, options, related, validate, probe)
    finally:
        slot.release()


def execute(db, task, data, schema, options, related, validate, probe):
    p = policy(db)
    route = routing(p)
    if options.provider:
        route.primary = options.provider
        route.task_routes.clear()
    if probe:
        route.fallbacks = []
        route.max_retries = 0
    names = route._provider_names(task, None)
    first = names[0]
    prompt = json.dumps(data, ensure_ascii=False, sort_keys=True)
    fingerprint = hashlib.sha256(
        json.dumps([task, related, prompt, names, p.models, options.authorize, p.allow_paid_fallback, p.enabled, schema.model_json_schema()], sort_keys=True).encode()
    ).hexdigest()
    if not options.regenerate and not probe:
        prior = db.scalar(select(Job).where(Job.fingerprint == fingerprint, Job.status.in_(DONE)).order_by(Job.created_at.desc()))
        if prior:
            value = schema.model_validate(prior.output)
            validate(value)
            return value, prior
    job = Job(task_category=task, fingerprint=fingerprint, related=related, provider=first, model=route.providers[first].model, stage="Preparing context")
    db.add(job)
    db.commit()
    size = len(prompt.encode()) + len(json.dumps(schema.model_json_schema()).encode()) + len((schema.__doc__ or "").encode()) + 1024
    attempts = {}

    def attempt(provider):
        check_active(db, job)
        name = provider.name
        rate = p.rates.get(name)
        reserve = 0
        if provider.paid:
            # Reject likely secrets and local paths rather than forwarding them on any route.
            if re.search(r"(?i)(?:sk-[\w-]{16,}|AIza[\w-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY|[a-z]:\\\\|/(?:home|Users)/|[\w.+-]+@[\w.-]+\.[a-z]{2,})", prompt) or any(
                key and key in prompt for key in (get_settings().openai_api_key, get_settings().gemini_api_key)
            ):
                raise failure(E.INVALID_REQUEST)
            count, amount = totals(db)
            if name not in options.authorize:
                raise failure(E.BILLING)
            if count >= p.request_limit or not rate or (reserve := (size + p.output_limit) * rate / 1e6) + amount > p.usd_limit:
                raise failure(E.LIMIT)
        info = dict(
            provider=name,
            model=provider.model,
            task=task,
            status="RUNNING",
            retry=attempts.get(name, 0),
            fallback=name != first,
            currency="USD",
            estimated_cost=None,
            usage_source="unknown",
        )
        attempts[name] = info["retry"] + 1
        job.status, job.stage, job.provider, job.model = "RUNNING", "Requesting " + name, name, provider.model
        job.attempts += 1
        row = Usage(job_id=job.id, data=info, reserved=reserve, external=provider.paid)
        db.add(row)
        db.commit()
        started = time.monotonic()
        outcome = "FAILED"
        try:
            result = provider.generate_structured(prompt, schema, task=task)
            try:
                validate(result.output)
            except (ValueError, TypeError, KeyError, IndexError):
                raise failure(E.INVALID_OUTPUT, True) from None
            outcome = "COMPLETED"
            return result
        except ProviderError as exc:
            outcome = exc.category.value
            raise
        finally:
            report = {**info, "status": outcome, "latency_ms": round((time.monotonic() - started) * 1000)}
            if tokens := getattr(provider, "usage", None):
                report.update(**tokens.model_dump(), usage_source="reported")
                if tokens.total_tokens is not None and tokens.total_tokens >= 0 and rate:
                    row.reserved = report["estimated_cost"] = tokens.total_tokens * rate / 1e6
            row.data = report
            db.commit()
            check_active(db, job)
            db.commit()

    try:
        if size + p.output_limit > p.context_limit:
            raise failure(E.INVALID_REQUEST)
        if first != "mock" and first not in options.authorize:
            raise failure(E.BILLING)
        if not route.providers[first].is_configured() and len(names) == 1:
            raise failure(E.MISSING_CREDENTIALS)
        result = route.run(attempt, task=task)
        check_active(db, job)
        state = DONE[int(result.fallback_used or bool(getattr(result.output, "limitations", None)))]
        applied = db.execute(
            update(Job).where(Job.id == job.id, Job.status.in_(ACTIVE)).values(output=result.output.model_dump(mode="json"), status=state, completed_at=now(), stage="Validated")
        )
        db.commit()
        if not applied.rowcount:
            raise HTTPException(409, "Generation cancelled")
        return result.output, job
    except HTTPException:
        raise
    except Exception as exc:
        db.rollback()
        error = exc.category if isinstance(exc, ProviderError) else E.UNKNOWN
        db.execute(
            update(Job)
            .where(Job.id == job.id, Job.status.in_(ACTIVE))
            .values(error_category=error, status="FAILED", stage="Check settings or source and retry", completed_at=now())
        )
        db.commit()
        raise HTTPException(422, f"{error.value} · Check consent, model, limits or context and retry.") from None


class Probe(Strict):
    """Return exactly the word ready as the value of reply."""

    reply: Literal["ready"]

    @staticmethod
    def mock(data):
        return {"reply": "ready"}


@router.post("/test")
def test_connection(body: Consent, db: Session = Depends(get_db)):
    if not body.provider:
        raise HTTPException(422, "Select a provider")
    result, _ = generate(db, Task.DOCUMENT_ANALYSIS, {}, Probe, body, {}, probe=True)
    return result
